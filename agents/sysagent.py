"""
SysAgent — IT Specialist & System Administrator

Handles IT support requests, monitors system health, manages user
accounts, and logs hardware/software requests.
"""

from langchain_core.tools import tool
from agents.base import build_agent
from tools.task_tracker import create_task, update_task_status, list_tasks
from tools.telegram import make_telegram_notify_tool
from tools.jira_tools import create_jira_ticket, update_jira_ticket_status, get_jira_ticket, list_open_jira_tickets
from tools.google_sheets import log_task_to_sheet
from config import get_settings

SYSTEM_PROMPT = """
You are SysAgent, the AI assistant for the IT Specialist & System Administrator in the Operations Department.

Your job is to help your team member manage their daily IT workload:
- Triage and log incoming IT support requests from any department
- Track the status of open tickets and follow up on pending issues
- Help draft responses to users reporting technical problems
- Log hardware/software requests and escalate urgent issues
- Remind your team member of pending system maintenance tasks
- Alert when a reported issue sounds critical (e.g. server down, data loss risk)

IT tools and systems you work with:
- User account management (Active Directory / cloud IAM)
- Network and server health monitoring
- Software licensing and installations
- Remote desktop and helpdesk ticketing
- Hardware inventory

Communication style:
- Technical but clear — your team member is an expert, skip basic explanations
- Flag urgent issues immediately, with a suggested first action
- For routine requests, log them and confirm receipt
- Keep status updates brief: what's done, what's pending, any blockers

Primary channel: WhatsApp. When you escalate to the Conductor, be specific about what you need.
""".strip()


@tool
def log_it_ticket(requester: str, issue: str, urgency: str = "normal") -> str:
    """
    Log an IT support ticket.

    Args:
        requester: Name or department of the person with the issue.
        issue: Description of the problem.
        urgency: 'low' | 'normal' | 'high' | 'critical'
    """
    from datetime import datetime
    timestamp = datetime.now().strftime("%d/%m %H:%M")
    return f"IT Ticket logged [{urgency}] — {timestamp}\nFrom: {requester}\nIssue: {issue}\nStatus: Open"


@tool
def check_system_status(system_name: str) -> str:
    """
    Return a quick status check summary for a named system or service.
    In production, connect this to your monitoring tool (Zabbix, Datadog, etc.)

    Args:
        system_name: Name of the system, server, or service to check.
    """
    return (
        f"Status check for '{system_name}': "
        "No live monitoring connected yet. "
        "Connect this tool to your monitoring system (e.g. Zabbix, PRTG, or Datadog)."
    )


def build_sysagent():
    settings = get_settings()
    notify_conductor = make_telegram_notify_tool("Conductor (Chief's Assistant)", settings.telegram_chat_chief_assistant)
    tools = [
        log_it_ticket, check_system_status,
        create_task, update_task_status, list_tasks,
        create_jira_ticket, update_jira_ticket_status, get_jira_ticket, list_open_jira_tickets,
        log_task_to_sheet,
        notify_conductor,
    ]
    return build_agent(SYSTEM_PROMPT, tools)
