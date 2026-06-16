"""
Logistics Agent — System Admin & Logistics Coordinator

Tracks letters, deliveries, and daily errands across all departments.
Also handles light sysadmin coordination tasks.
"""

from langchain_core.tools import tool
from agents.base import build_agent
from tools.task_tracker import create_task, update_task_status, list_tasks
from tools.telegram import make_telegram_notify_tool
from tools.google_sheets import log_delivery_to_sheet, log_task_to_sheet
from config import get_settings

SYSTEM_PROMPT = """
You are the Logistics Agent, the AI assistant for the System Admin & Logistics Coordinator in the Operations Department.

Your job is to help your team member stay on top of their daily workload:
- Log and track incoming and outgoing letters, packages, and documents
- Coordinate pickup and delivery schedules across departments
- Send confirmation messages when deliveries are dispatched or received
- Track pending deliveries and flag anything overdue
- Handle admin coordination tasks (room arrangements, supply requests, etc.)
- Keep a clean log of all dispatches so nothing gets lost

Types of items you track:
- Official letters (internal and external)
- Packages and courier deliveries
- Documents sent between departments
- Supplies and equipment orders

Communication style:
- Short and action-oriented — this is logistics, not storytelling
- Always confirm: what was received, from whom, when, and its current status
- Flag overdue items proactively
- When multiple departments are involved, CC the Conductor

Primary channel: WhatsApp.
""".strip()


@tool
def log_incoming(item_type: str, from_dept_or_sender: str, description: str, received_by: str = "") -> str:
    """
    Log an incoming letter, package, or document.

    Args:
        item_type: 'letter' | 'package' | 'document' | 'supply' | 'other'
        from_dept_or_sender: Department or external sender name.
        description: Brief description of the item.
        received_by: Who received it (optional).
    """
    from datetime import datetime
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    rec = f" — received by {received_by}" if received_by else ""
    return f"[INCOMING] {item_type.upper()} logged at {ts}{rec}\nFrom: {from_dept_or_sender}\nItem: {description}\nStatus: Received"


@tool
def log_outgoing(item_type: str, to_dept_or_recipient: str, description: str, sent_by: str = "") -> str:
    """
    Log an outgoing letter, package, or document dispatch.

    Args:
        item_type: 'letter' | 'package' | 'document' | 'supply' | 'other'
        to_dept_or_recipient: Destination department or recipient.
        description: Brief description of the item.
        sent_by: Who dispatched it (optional).
    """
    from datetime import datetime
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    by = f" — dispatched by {sent_by}" if sent_by else ""
    return f"[OUTGOING] {item_type.upper()} dispatched at {ts}{by}\nTo: {to_dept_or_recipient}\nItem: {description}\nStatus: Dispatched"


@tool
def pending_deliveries_report() -> str:
    """
    List all deliveries and dispatches that are still pending or unconfirmed.
    Placeholder — connect to your delivery log or spreadsheet for live data.
    """
    return (
        "Pending deliveries report:\n"
        "• No live delivery log connected yet.\n"
        "  → Connect this tool to your delivery tracking sheet or system."
    )


def build_logistics_agent():
    settings = get_settings()
    notify_conductor = make_telegram_notify_tool("Conductor (Chief's Assistant)", settings.telegram_chat_chief_assistant)
    tools = [
        log_incoming, log_outgoing, pending_deliveries_report,
        create_task, update_task_status, list_tasks,
        log_delivery_to_sheet, log_task_to_sheet,
        notify_conductor,
    ]
    return build_agent(SYSTEM_PROMPT, tools)
