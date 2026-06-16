"""
Shared base for all agents.

Each agent is a LangGraph ReAct node: it receives the conversation state,
runs its LLM with its system prompt and bound tools, and returns an updated state.
"""

from typing import Any
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from config import get_settings


LANGUAGE_DIRECTIVE = """
ЯЗЫК / ТІЛ:
- Всегда отвечай на русском языке по умолчанию.
- Если пользователь пишет на казахском — отвечай на казахском.
- Если пользователь пишет на обоих языках — отвечай на обоих.
- Никогда не отвечай на английском, если только пользователь сам не напишет по-английски.
"""


def build_agent(system_prompt: str, tools: list[Any]):
    """
    Compile a ReAct agent with the given system prompt and tools.
    Returns a LangGraph compiled graph (callable).
    """
    settings = get_settings()
    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.2,
        api_key=settings.groq_api_key,
    )
    return create_react_agent(llm, tools=tools, prompt=system_prompt + LANGUAGE_DIRECTIVE)


def make_state(user_text: str, history: list | None = None) -> dict:
    """Package user input + optional history into agent-ready state."""
    messages = list(history or [])
    messages.append(HumanMessage(content=user_text))
    return {"messages": messages}
