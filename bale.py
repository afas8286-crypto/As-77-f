"""Small async adapter for the documented official Bale Bot HTTP API.

Reference: https://docs.bale.ai/ (getMe, sendMessage, Update, setWebhook).
No user-account session, call interception, or private client protocol is used.
"""
from __future__ import annotations
import httpx

BASE_URL = "https://tapi.bale.ai/bot{token}/{method}"

class BaleAPIError(RuntimeError):
    pass

class BaleClient:
    def __init__(self, token: str, timeout: float = 12.0):
        if not token:
            raise ValueError("Bale bot token is not configured")
        self.token = token
        self.timeout = timeout

    async def call(self, method: str, payload: dict | None = None):
        url = BASE_URL.format(token=self.token, method=method)
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json=payload or {})
            response.raise_for_status()
            data = response.json()
        if not isinstance(data, dict) or data.get("ok") is not True:
            description = data.get("description", "Unknown Bale API error") if isinstance(data, dict) else "Invalid API response"
            raise BaleAPIError(str(description)[:200])
        return data.get("result")

    async def get_me(self):
        return await self.call("getMe")

    async def send_message(self, chat_id: int | str, text: str, reply_to_message_id: int | None = None):
        payload = {"chat_id": chat_id, "text": text[:4096]}
        if reply_to_message_id is not None:
            payload["reply_to_message_id"] = reply_to_message_id
        return await self.call("sendMessage", payload)

    async def set_webhook(self, url: str):
        if not url.startswith("https://"):
            raise ValueError("Bale webhook URL must use HTTPS")
        return await self.call("setWebhook", {"url": url})


def normalize_update(payload: dict) -> dict:
    """Extract only the documented Update fields needed by the command bot."""
    if not isinstance(payload, dict):
        raise ValueError("Expected JSON object")
    update_id = payload.get("update_id")
    if not isinstance(update_id, int) or update_id < 0:
        raise ValueError("Missing or invalid update_id")
    message = payload.get("message")
    if not isinstance(message, dict):
        return {"update_id": update_id, "kind": "unsupported"}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    if not isinstance(chat_id, (int, str)) or not str(chat_id).strip():
        raise ValueError("Message has no valid chat id")
    text = message.get("text", "")
    if not isinstance(text, str):
        text = ""
    return {
        "update_id": update_id,
        "kind": "message",
        "chat_id": chat_id,
        "message_id": message.get("message_id") if isinstance(message.get("message_id"), int) else None,
        "text": text[:4096],
    }
