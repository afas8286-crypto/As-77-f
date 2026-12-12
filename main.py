from contextlib import asynccontextmanager
from pathlib import Path
import hmac
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.config import settings
from app.db import (
    init_db, save_consent, read_consent, delete_consent, log_event,
    recent_events, mark_update_processed, unmark_update_processed, connect,
)
from app.adapters.bale import BaleClient, normalize_update
from app.services.bot import handle_text
from app.services.capabilities import report

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "no-store"
    return response


def require_admin(key: str | None):
    if not settings.admin_api_key:
        raise HTTPException(503, "Admin API is locked: configure ADMIN_API_KEY")
    if not key or not hmac.compare_digest(key, settings.admin_api_key):
        raise HTTPException(401, "Invalid admin key")

class ConsentBody(BaseModel):
    user_key: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9._-]+$")
    audio_processing: bool = False
    avatar_processing: bool = False

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")

@app.get("/health")
def health():
    return {"ok": True, "version": settings.app_version}

@app.get("/api/capabilities")
def capabilities():
    return report(bool(settings.bale_bot_token and settings.bale_webhook_secret and settings.bale_webhook_url), bool(settings.admin_api_key), bool(settings.fal_key))

@app.get("/api/events")
def events(x_admin_key: str | None = Header(default=None)):
    require_admin(x_admin_key)
    return {"items": recent_events()}

@app.get("/api/admin/diagnostics")
def admin_diagnostics(x_admin_key: str | None = Header(default=None)):
    require_admin(x_admin_key)
    try:
        with connect() as db:
            db.execute("SELECT 1").fetchone()
        database = "ok"
    except Exception:
        database = "error"
    return {
        "database": database,
        "bale_token_present": bool(settings.bale_bot_token),
        "webhook_secret_present": bool(settings.bale_webhook_secret),
        "webhook_url_https": bool(settings.bale_webhook_url.startswith("https://")),
        "admin_key_present": bool(settings.admin_api_key),
        "fal_key_present": bool(settings.fal_key),
        "live_call_integration": "not_available_via_current_official_bot_adapter",
    }

@app.get("/api/consent/{user_key}")
def get_consent(user_key: str, x_admin_key: str | None = Header(default=None)):
    require_admin(x_admin_key)
    if not user_key or len(user_key) > 100:
        raise HTTPException(422, "Invalid local user key")
    return read_consent(user_key)

@app.post("/api/consent")
def put_consent(body: ConsentBody, x_admin_key: str | None = Header(default=None)):
    require_admin(x_admin_key)
    save_consent(body.user_key, body.audio_processing, body.avatar_processing)
    log_event("consent_updated", "Local processing preferences changed")
    return {"saved": True, "consent": read_consent(body.user_key)}

@app.delete("/api/consent/{user_key}")
def revoke_consent(user_key: str, x_admin_key: str | None = Header(default=None)):
    require_admin(x_admin_key)
    if not user_key or len(user_key) > 100:
        raise HTTPException(422, "Invalid local user key")
    deleted = delete_consent(user_key)
    log_event("consent_revoked", "Local processing preferences removed")
    return {"deleted": deleted, "consent": read_consent(user_key)}

@app.post("/api/admin/bale/verify")
async def verify_bale(x_admin_key: str | None = Header(default=None)):
    require_admin(x_admin_key)
    if not settings.bale_bot_token:
        raise HTTPException(503, "BALE_BOT_TOKEN is not configured")
    try:
        me = await BaleClient(settings.bale_bot_token).get_me()
    except Exception as exc:
        log_event("bale_verify_failed", type(exc).__name__)
        raise HTTPException(502, "Bale API verification failed; check token and network") from exc
    log_event("bale_verified", "Bot token accepted by official getMe endpoint")
    return {"verified": True, "bot": {"id": me.get("id"), "username": me.get("username"), "first_name": me.get("first_name")}}

@app.post("/api/admin/bale/set-webhook")
async def setup_bale_webhook(x_admin_key: str | None = Header(default=None)):
    require_admin(x_admin_key)
    if not settings.bale_bot_token or not settings.bale_webhook_secret or not settings.bale_webhook_url:
        raise HTTPException(503, "Configure BALE_BOT_TOKEN, BALE_WEBHOOK_SECRET and BALE_WEBHOOK_URL first")
    base = settings.bale_webhook_url.rstrip("/")
    if not base.startswith("https://"):
        raise HTTPException(422, "BALE_WEBHOOK_URL must use HTTPS")
    target = f"{base}/api/bale/webhook/{settings.bale_webhook_secret}"
    try:
        result = await BaleClient(settings.bale_bot_token).set_webhook(target)
    except Exception as exc:
        log_event("bale_webhook_setup_failed", type(exc).__name__)
        raise HTTPException(502, "Bale webhook setup failed; check public HTTPS URL and token") from exc
    log_event("bale_webhook_configured", "Official setWebhook method accepted the URL")
    return {"configured": bool(result), "webhook_path": "/api/bale/webhook/<secret>"}

@app.post("/api/bale/webhook/{hook_secret}")
async def bale_webhook(hook_secret: str, payload: dict):
    if not settings.bale_webhook_secret or not hmac.compare_digest(hook_secret, settings.bale_webhook_secret):
        raise HTTPException(404, "Not found")
    if not settings.bale_bot_token:
        raise HTTPException(503, "Bale bot is not configured")
    try:
        update = normalize_update(payload)
    except ValueError as exc:
        raise HTTPException(400, "Invalid Bale update") from exc
    if not mark_update_processed(update["update_id"]):
        return {"ok": True, "duplicate": True}
    try:
        if update["kind"] == "message" and update["text"].strip():
            answer = handle_text(str(update["chat_id"]), update["text"])
            if answer:
                await BaleClient(settings.bale_bot_token).send_message(
                    update["chat_id"], answer, update["message_id"]
                )
        log_event("bale_update_processed", update["kind"])
    except Exception as exc:
        unmark_update_processed(update["update_id"])
        log_event("bale_update_failed", type(exc).__name__)
        raise HTTPException(502, "Update processing failed; Bale may retry") from exc
    return {"ok": True, "processed": True}
