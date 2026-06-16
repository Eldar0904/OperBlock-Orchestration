"""
LangGraph orchestration — routes each incoming WhatsApp message to the
correct agent based on the sender's phone number, then sends the reply
back via WhatsApp.

Flow:
  WhatsApp message
      → identify sender (phone → agent id)
      → run agent with message + recent history
      → extract reply text
      → send WhatsApp reply back to sender
"""

import logging
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import StateGraph, START, END

from agents.conductor import build_conductor_agent
from agents.sysagent import build_sysagent
from agents.ai_projects import build_ai_projects_agent
from agents.logistics import build_logistics_agent
from agents.frontdesk import build_frontdesk_agent
from agents.hr import build_hr_agent
from tools.telegram import send_telegram_message
from config import get_settings

logger = logging.getLogger(__name__)

# In-memory conversation history per sender phone number.
# Keys: phone number strings. Values: list of LangChain messages.
# Replace with Redis or a DB for multi-instance deployments.
_history: dict[str, list] = {}
MAX_HISTORY = 20  # keep last N messages per conversation


def _trim_history(chat_id: str) -> None:
    if chat_id in _history and len(_history[chat_id]) > MAX_HISTORY:
        _history[chat_id] = _history[chat_id][-MAX_HISTORY:]


def build_graph() -> dict[str, Any]:
    """
    Build and return all agent executors keyed by agent id.
    Each executor is a compiled LangGraph ReAct graph.
    """
    return {
        "conductor": build_conductor_agent(),
        "sysagent": build_sysagent(),
        "ai_projects": build_ai_projects_agent(),
        "logistics": build_logistics_agent(),
        "frontdesk": build_frontdesk_agent(),
        "hr": build_hr_agent(),
    }


async def process_message(graph: dict[str, Any], chat_id: str, text: str, username: str = "") -> None:
    """
    Route an incoming Telegram message to the correct agent and reply.

    Args:
        graph: The dict of compiled agent executors from build_graph().
        chat_id: Telegram chat_id of the sender (as string).
        text: The message text.
        username: Telegram username or first name (for logging).
    """
    settings = get_settings()
    agent_id = settings.chat_id_map.get(chat_id)

    if agent_id is None:
        logger.warning("Unknown chat_id=%s (%s) — no agent assigned.", chat_id, username)
        await send_telegram_message(
            chat_id,
            "Your Telegram account is not yet registered in the Ops Agent System.\n"
            f"Please share your chat ID with the AI Specialist: `{chat_id}`"
        )
        return

    executor = graph.get(agent_id)
    if executor is None:
        logger.error("No executor found for agent_id=%s", agent_id)
        return

    history = _history.get(chat_id, [])
    messages = history + [HumanMessage(content=text)]

    logger.info("Routing to %s (chat_id=%s, user=%s): %s", agent_id, chat_id, username, text[:80])

    try:
        result = await executor.ainvoke({"messages": messages})
        ai_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
        reply = ai_messages[-1].content if ai_messages else "Done — no reply generated."

        # Update history
        _history.setdefault(chat_id, [])
        _history[chat_id].append(HumanMessage(content=text))
        _history[chat_id].append(AIMessage(content=reply))
        _trim_history(chat_id)

        await send_telegram_message(chat_id, reply)
        logger.info("Reply sent to chat_id=%s via agent=%s", chat_id, agent_id)

    except Exception as exc:
        logger.exception("Agent %s failed: %s", agent_id, exc)
        await send_telegram_message(chat_id, "Sorry, I ran into an issue. Please try again.")
