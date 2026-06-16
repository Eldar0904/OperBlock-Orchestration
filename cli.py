"""
CLI interface for the Ops Agent System.

Run: python cli.py
Select your role, then chat with your personal agent.
Type 'exit' to quit, 'switch' to change agent, 'clear' to reset history.
"""

import asyncio
import sys
from langchain_core.messages import HumanMessage, AIMessage

from graph.orchestration import build_graph

AGENTS = {
    "1": ("conductor",   "Chief's Assistant  → Conductor Agent"),
    "2": ("sysagent",    "IT Specialist      → SysAgent"),
    "3": ("ai_projects", "AI Specialist      → AI Projects Agent"),
    "4": ("logistics",   "Sys Admin/Logistics→ Logistics Agent"),
    "5": ("frontdesk",   "Reception Manager  → FrontDeskAgent"),
    "6": ("hr",          "HR Specialist      → PeopleAgent"),
}

HISTORY: dict[str, list] = {}
MAX_HISTORY = 20


def print_banner():
    print("\n" + "═" * 55)
    print("   OPS AGENT SYSTEM — Terminal Interface")
    print("═" * 55)


def select_agent() -> tuple[str, str]:
    print("\nWho are you? Select your role:\n")
    for key, (_, label) in AGENTS.items():
        print(f"  [{key}] {label}")
    print()
    while True:
        choice = input("Enter number (1-6): ").strip()
        if choice in AGENTS:
            agent_id, label = AGENTS[choice]
            print(f"\n✓ Logged in as: {label}\n")
            return agent_id, label
        print("Invalid choice — enter a number between 1 and 6.")


async def chat(graph: dict, agent_id: str, label: str):
    print(f"Type your message. Commands: 'switch' | 'clear' | 'exit'\n")
    print("─" * 55)

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            sys.exit(0)

        if not user_input:
            continue
        if user_input.lower() == "exit":
            print("Goodbye.")
            sys.exit(0)
        if user_input.lower() == "switch":
            return  # back to agent selector
        if user_input.lower() == "clear":
            HISTORY[agent_id] = []
            print("✓ Conversation history cleared.")
            continue

        executor = graph.get(agent_id)
        if not executor:
            print(f"[ERROR] No executor for agent '{agent_id}'.")
            continue

        history = HISTORY.get(agent_id, [])
        messages = history + [HumanMessage(content=user_input)]

        print("\nAgent: ", end="", flush=True)
        try:
            result = await executor.ainvoke({"messages": messages})
            ai_msgs = [m for m in result["messages"] if isinstance(m, AIMessage)]
            reply = ai_msgs[-1].content if ai_msgs else "(no response)"

            print(reply)
            print("─" * 55)

            # Save history
            HISTORY.setdefault(agent_id, [])
            HISTORY[agent_id].append(HumanMessage(content=user_input))
            HISTORY[agent_id].append(AIMessage(content=reply))
            if len(HISTORY[agent_id]) > MAX_HISTORY:
                HISTORY[agent_id] = HISTORY[agent_id][-MAX_HISTORY:]

        except Exception as exc:
            print(f"[ERROR] {exc}")


def check_config():
    from config import get_settings
    settings = get_settings()
    key = settings.groq_api_key.strip()
    if not key or key in ("gsk_...", "gsk_your_key_here") or len(key) < 20:
        print("\nGROQ_API_KEY is missing or still a placeholder.")
        print("1. Get a free key at https://console.groq.com/keys")
        print("2. Add it to .env:  GROQ_API_KEY=gsk_your_key_here")
        print("   Or export it:    export GROQ_API_KEY=gsk_your_key_here")
        sys.exit(1)


async def main():
    print_banner()
    check_config()
    print("\nLoading agents...", end="", flush=True)
    graph = build_graph()
    print(" ready.\n")

    while True:
        agent_id, label = select_agent()
        await chat(graph, agent_id, label)


if __name__ == "__main__":
    asyncio.run(main())
