"""
WhatsApp Cloud API helpers.

Docs: https://developers.facebook.com/docs/whatsapp/cloud-api/messages
"""

import logging
import httpx
from langchain_core.tools import tool
from config import get_settings

logger = logging.getLogger(__name__)

GRAPH_API_URL = "https://graph.facebook.com/v20.0"


async def send_whatsapp_message(to: str, text: str) -> bool:
    """Send a plain-text WhatsApp message. Returns True on success."""
    settings = get_settings()
    url = f"{GRAPH_API_URL}/{settings.whatsapp_phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    }
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(url, json=payload, headers=headers)
        if resp.status_code == 200:
            logger.info("WhatsApp sent to %s", to)
            return True
        logger.error("WhatsApp send failed %s: %s", resp.status_code, resp.text)
        return False


def make_whatsapp_tool(recipient_phone: str):
    """Return a LangChain tool that sends a WhatsApp message to a fixed recipient."""

    @tool
    def send_message(message: str) -> str:
        """
        Send a WhatsApp message to the team member this agent serves.
        Use this to reply, confirm tasks, or ask for clarification.

        Args:
            message: The text content to send.
        """
        import asyncio
        ok = asyncio.get_event_loop().run_until_complete(
            send_whatsapp_message(recipient_phone, message)
        )
        return "Message sent." if ok else "Failed to send message."

    return send_message


def make_notify_tool(target_name: str, target_phone: str):
    """Return a tool that lets one agent notify another team member by WhatsApp."""

    @tool(description=f"Send a WhatsApp notification to {target_name}. Use this to escalate, delegate, or pass information. Args: message (str) — text to send.")
    def notify_team_member(message: str) -> str:
        import asyncio
        ok = asyncio.get_event_loop().run_until_complete(
            send_whatsapp_message(target_phone, message)
        )
        return f"Notified {target_name}." if ok else f"Failed to notify {target_name}."

    return notify_team_member
