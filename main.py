"""
FastAPI entry point — receives Telegram webhook updates and routes
them to the correct agent via the LangGraph orchestration graph.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from config import get_settings
from graph.orchestration import build_graph, process_message
from tools.telegram import register_webhook

logging.basicConfig(level=get_settings().log_level)
logger = logging.getLogger(__name__)

graph = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global graph
    logger.info("Building agent orchestration graph...")
    graph = build_graph()
    logger.info("Graph ready.")

    # Auto-register Telegram webhook if PUBLIC_URL is set in environment
    public_url = os.getenv("PUBLIC_URL", "")
    if public_url:
        await register_webhook(public_url)

    yield


app = FastAPI(title="Ops Agent System", version="2.0.0", lifespan=lifespan)


# ── Telegram webhook ─────────────────────────────────────────────────────────

@app.post("/telegram")
async def telegram_webhook(request: Request):
    body = await request.json()
    logger.debug("Telegram update: %s", body)

    try:
        message = body.get("message") or body.get("edited_message")
        if not message:
            return {"ok": True}

        chat_id = str(message["chat"]["id"])
        text = message.get("text", "")
        user = message.get("from", {})
        username = user.get("username") or user.get("first_name", "Unknown")

        if not text:
            return {"ok": True}

        # Log new users so you can grab their chat_id for .env
        logger.info("Message from %s (chat_id=%s): %s", username, chat_id, text[:80])

        await process_message(graph, chat_id=chat_id, text=text, username=username)

    except Exception as exc:
        logger.exception("Error processing Telegram update: %s", exc)

    return {"ok": True}


# ── Manual webhook registration ───────────────────────────────────────────────

@app.get("/register-webhook")
async def manual_register(url: str):
    """Call this once to register your ngrok URL as the Telegram webhook.
    Example: GET /register-webhook?url=https://your-ngrok-url.ngrok-free.app
    """
    ok = await register_webhook(url)
    return {"registered": ok, "webhook_url": f"{url}/telegram"}


# ── Health check ─────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "channel": "telegram",
            "agents": ["conductor", "sysagent", "ai_projects", "logistics", "frontdesk", "hr"]}
