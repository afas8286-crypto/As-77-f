import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import main
from app.db import init_db, read_consent

client = TestClient(app)

@pytest.fixture(autouse=True)
def test_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(main.settings, "database_path", str(tmp_path / "test.db"))
    monkeypatch.setattr(main.settings, "admin_api_key", "test-admin-key")
    monkeypatch.setattr(main.settings, "bale_bot_token", "fake-token")
    monkeypatch.setattr(main.settings, "bale_webhook_secret", "test-hook-secret")
    monkeypatch.setattr(main.settings, "bale_webhook_url", "https://example.test")
    init_db()


def test_health_and_security_headers():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["ok"]
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["x-content-type-options"] == "nosniff"


def test_dashboard():
    r = client.get("/")
    assert r.status_code == 200 and "LUNA AI" in r.text
    assert "verifyBot" in r.text


def test_admin_consent_roundtrip_and_revoke():
    headers = {"X-Admin-Key": "test-admin-key"}
    r = client.post("/api/consent", headers=headers, json={
        "user_key": "test-user-02", "audio_processing": True, "avatar_processing": False
    })
    assert r.status_code == 200
    assert r.json()["consent"]["audio_processing"] is True
    assert client.get("/api/consent/test-user-02", headers=headers).json()["avatar_processing"] is False
    deleted = client.delete("/api/consent/test-user-02", headers=headers)
    assert deleted.status_code == 200 and deleted.json()["deleted"] is True
    assert client.get("/api/consent/test-user-02", headers=headers).json()["audio_processing"] is False


def test_admin_routes_locked_without_key(monkeypatch):
    monkeypatch.setattr(main.settings, "admin_api_key", "")
    assert client.get("/api/events").status_code == 503
    assert client.post("/api/consent", json={"user_key": "abc"}).status_code == 503


def test_invalid_user_key_rejected_after_auth():
    r = client.post("/api/consent", headers={"X-Admin-Key": "test-admin-key"}, json={"user_key": "bad key"})
    assert r.status_code == 422


def test_live_call_not_claimed():
    data = client.get("/api/capabilities").json()
    assert data["bale_live_call"] == "unverified_not_connected"


def test_webhook_secret_and_dedupe(monkeypatch):
    sent = []
    async def fake_send(self, chat_id, text, reply_to_message_id=None):
        sent.append((chat_id, text, reply_to_message_id))
        return {"message_id": 77}
    monkeypatch.setattr(main.BaleClient, "send_message", fake_send)
    payload = {"update_id": 101, "message": {"message_id": 8, "chat": {"id": 42}, "text": "/start"}}
    bad = client.post("/api/bale/webhook/wrong", json=payload)
    assert bad.status_code == 404
    first = client.post("/api/bale/webhook/test-hook-secret", json=payload)
    second = client.post("/api/bale/webhook/test-hook-secret", json=payload)
    assert first.status_code == 200 and first.json()["processed"] is True
    assert second.status_code == 200 and second.json()["duplicate"] is True
    assert len(sent) == 1 and sent[0][0] == 42


def test_bot_consent_commands_are_per_chat():
    async def fake_send(self, chat_id, text, reply_to_message_id=None):
        return {"ok": True}
    from app.services.bot import handle_text
    answer = handle_text("9001", "/consent audio on")
    assert "ذخیره شد" in answer
    assert read_consent("9001")["audio_processing"] is True
    assert read_consent("9002")["audio_processing"] is False


def test_bale_update_validation():
    from app.adapters.bale import normalize_update
    assert normalize_update({"update_id": 1, "callback_query": {}})["kind"] == "unsupported"
    with pytest.raises(ValueError):
        normalize_update({"message": {}})


def test_official_webhook_setup_uses_https_and_secret_path(monkeypatch):
    captured = []
    async def fake_set_webhook(self, url):
        captured.append(url)
        return True
    monkeypatch.setattr(main.BaleClient, "set_webhook", fake_set_webhook)
    r = client.post("/api/admin/bale/set-webhook", headers={"X-Admin-Key": "test-admin-key"})
    assert r.status_code == 200 and r.json()["configured"] is True
    assert captured == ["https://example.test/api/bale/webhook/test-hook-secret"]


def test_webhook_retry_releases_update_after_send_error(monkeypatch):
    calls = {"n": 0}
    async def flaky_send(self, chat_id, text, reply_to_message_id=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("temporary")
        return {"ok": True}
    monkeypatch.setattr(main.BaleClient, "send_message", flaky_send)
    payload = {"update_id": 202, "message": {"message_id": 9, "chat": {"id": 42}, "text": "/help"}}
    first = client.post("/api/bale/webhook/test-hook-secret", json=payload)
    second = client.post("/api/bale/webhook/test-hook-secret", json=payload)
    assert first.status_code == 502
    assert second.status_code == 200 and second.json()["processed"] is True


def test_help_guide_about_and_fal_commands():
    from app.services.bot import handle_text
    assert "/guide" in handle_text("chat-1", "/help")
    assert "راهنمای شروع" in handle_text("chat-1", "/guide")
    assert "LUNA AI یک پنل" in handle_text("chat-1", "/about")
    fal_text = handle_text("chat-1", "/fal")
    assert "fal.ai" in fal_text and "FAL_KEY" in fal_text
    assert "فایل ZIP ربات در fal.ai میزبانی" in fal_text


def test_fal_key_is_reported_as_unverified_not_connected(monkeypatch):
    monkeypatch.setattr(main.settings, "fal_key", "example-secret")
    data = client.get("/api/capabilities").json()
    assert data["fal_ai"] == "key_present_model_not_selected_or_verified"


def test_admin_diagnostics_never_exposes_secrets():
    r = client.get("/api/admin/diagnostics", headers={"X-Admin-Key": "test-admin-key"})
    assert r.status_code == 200
    data = r.json()
    assert data["database"] == "ok"
    assert data["bale_token_present"] is True
    assert data["webhook_url_https"] is True
    assert "test-admin-key" not in r.text
    assert "fake-token" not in r.text


def test_diagnostics_requires_admin_key():
    assert client.get("/api/admin/diagnostics").status_code == 401
