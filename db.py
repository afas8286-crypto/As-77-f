import sqlite3
from pathlib import Path
from app.config import settings


def connect():
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    with connect() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute('''CREATE TABLE IF NOT EXISTS consent (
            user_key TEXT PRIMARY KEY,
            audio INTEGER NOT NULL DEFAULT 0 CHECK(audio IN (0,1)),
            avatar INTEGER NOT NULL DEFAULT 0 CHECK(avatar IN (0,1)),
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS processed_updates (
            update_id INTEGER PRIMARY KEY,
            processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )''')


def save_consent(user_key: str, audio: bool, avatar: bool):
    with connect() as db:
        db.execute('''INSERT INTO consent(user_key,audio,avatar,updated_at)
            VALUES(?,?,?,CURRENT_TIMESTAMP)
            ON CONFLICT(user_key) DO UPDATE SET audio=excluded.audio,
            avatar=excluded.avatar, updated_at=CURRENT_TIMESTAMP''',
            (user_key, int(audio), int(avatar)))


def read_consent(user_key: str):
    with connect() as db:
        row = db.execute("SELECT audio,avatar,updated_at FROM consent WHERE user_key=?", (user_key,)).fetchone()
    if row is None:
        return {"audio_processing": False, "avatar_processing": False, "updated_at": None}
    return {"audio_processing": bool(row["audio"]), "avatar_processing": bool(row["avatar"]), "updated_at": row["updated_at"]}


def delete_consent(user_key: str):
    with connect() as db:
        cur = db.execute("DELETE FROM consent WHERE user_key=?", (user_key,))
        return cur.rowcount > 0


def mark_update_processed(update_id: int) -> bool:
    """Atomically claim an update; False means it was already handled."""
    with connect() as db:
        cur = db.execute("INSERT OR IGNORE INTO processed_updates(update_id) VALUES(?)", (update_id,))
        return cur.rowcount == 1


def log_event(event_type: str, detail: str = ""):
    with connect() as db:
        db.execute("INSERT INTO events(event_type,detail) VALUES(?,?)", (event_type[:80], detail[:300]))


def recent_events(limit: int = 20):
    limit = max(1, min(int(limit), 50))
    with connect() as db:
        rows = db.execute("SELECT event_type,detail,created_at FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def unmark_update_processed(update_id: int):
    with connect() as db:
        db.execute("DELETE FROM processed_updates WHERE update_id=?", (update_id,))
