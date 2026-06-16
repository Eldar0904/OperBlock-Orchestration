"""
Telegram Bot API helpers.

Docs: https://core.telegram.org/bots/api#sendmessage
"""

import logging
import httpx
from langchain_core.tools import tool
from config import get_settings

logger = logging.getLogger(__name__)
TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"


async def send_telegram_message(chat_id: str, text: str) -> bool:
    """Send a Telegram message to a chat_id. Returns True on success."""
    settings = get_settings()
    url = TELEGRAM_API.format(token=settings.telegram_bot_token, method="sendMessage")
    # Telegram has a 4096 char limit — truncate gracefully
    if len(text) > 4000:
        text = text[:3997] + "..."
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(url, json=payload)
        if resp.status_code == 200:
            logger.info("Telegram message sent to chat_id=%s", chat_id)
            return True
        # Retry without markdown if parse error
        if resp.status_code == 400:
            payload["parse_mode"] = None
            resp2 = await client.post(url, json=payload)
            return resp2.status_code == 200
        logger.error("Telegram send failed %s: %s", resp.status_code, resp.text)
        return False


async def register_webhook(public_url: str) -> bool:
    """Register the Telegram webhook. Call once on startup."""
    settings = get_settings()
    url = TELEGRAM_API.format(token=settings.telegram_bot_token, method="setWebhook")
    webhook_url = f"{public_url.rstrip('/')}/telegram"
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(url, json={"url": webhook_url, "drop_pending_updates": True})
        data = resp.json()
        if data.get("ok"):
            logger.info("Telegram webhook registered: %s", webhook_url)
            return True
        logger.error("Webhook registration failed: %s", data)
        return False


def make_telegram_reply_tool(chat_id: str):
    """Return a LangChain tool that replies to a specific Telegram chat."""

    @tool(description="Send a reply message to the team member this agent serves. Use this to respond, confirm tasks, or ask for clarification. Args: message (str) — text to send.")
    def send_reply(message: str) -> str:
        import asyncio
        ok = asyncio.get_event_loop().run_until_complete(
            send_telegram_message(chat_id, message)
        )
        return "Message sent." if ok else "Failed to send message."

    return send_reply


def make_telegram_notify_tool(target_name: str, target_chat_id: str):
    """Return a tool that notifies another team member via Telegram."""

    @tool(description=f"Send a Telegram notification to {target_name}. Use this to escalate or coordinate. Args: message (str) — text to send.")
    def notify_team_member(message: str) -> str:
        import asyncio
        ok = asyncio.get_event_loop().run_until_complete(
            send_telegram_message(target_chat_id, message)
        )
        return f"Notified {target_name}." if ok else f"Failed to notify {target_name}."

    return notify_team_member
