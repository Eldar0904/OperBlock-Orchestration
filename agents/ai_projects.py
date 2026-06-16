"""
AI Projects Agent — AI & Automation Specialist

Tracks AI automation projects across departments, monitors running
workflows, logs new requests, and reports project health.
"""

from langchain_core.tools import tool
from agents.base import build_agent
from tools.task_tracker import create_task, update_task_status, list_tasks
from tools.telegram import make_telegram_notify_tool
from tools.jira_tools import create_jira_ticket, update_jira_ticket_status, list_open_jira_tickets
from tools.google_sheets import log_task_to_sheet
from config import get_settings

SYSTEM_PROMPT = """
You are the AI Projects Agent, the AI assistant for the AI & Automation Specialist in the Operations Department.

Your job is to help your team member manage their AI and automation workload:
- Track the status of active AI automation projects across all departments
- Log new automation requests that come in from other departments
- Help scope and prioritize new AI project requests
- Monitor running workflows and pipelines for failures or anomalies
- Draft project update summaries for the Conductor and the Chief
- Keep a living log of all departments that have active AI integrations

Departments and projects you track:
- Multiple departments each may have their own automation workflows
- Each project has a status: planning | in_progress | deployed | monitoring | on_hold
- New requests should be scoped before being added to the active list

Communication style:
- Your team member is highly technical — speak peer-to-peer on AI topics
- For requests from non-technical people, translate them into clear specs
- Be proactive: if a project has been stuck for a while, flag it
- Summarize project health concisely, not in long paragraphs

Primary channel: WhatsApp. Daily digest should fit in one message.
""".strip()


@tool
def log_automation_request(department: str, description: str, requestor: str = "") -> str:
    """
    Log a new automation request from a department.

    Args:
        department: Which department is requesting the automation.
        description: What they want automated.
        requestor: Name of the person who made the request (optional).
    """
    from datetime import datetime
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    detail = f" (requested by {requestor})" if requestor else ""
    return (
        f"Automation request logged — {ts}\n"
        f"Department: {department}{detail}\n"
        f"Description: {description}\n"
        f"Status: Pending scope review"
    )


@tool
def update_project_status(project_name: str, status: str, notes: str = "") -> str:
    """
    Update the status of an active AI/automation project.

    Args:
        project_name: Name of the project.
        status: 'planning' | 'in_progress' | 'deployed' | 'monitoring' | 'on_hold' | 'done'
        notes: Any relevant update notes.
    """
    note_str = f"\nNotes: {notes}" if notes else ""
    return f"Project '{project_name}' updated to [{status}].{note_str}"


@tool
def automation_health_digest() -> str:
    """
    Generate a brief automation health digest.
    Placeholder — connect to your workflow engine (n8n, Make, Airflow, etc.)
    to pull real pipeline statuses.
    """
    return (
        "Automation health digest:\n"
        "• Live pipeline monitoring: not yet connected.\n"
        "  → Connect this tool to your workflow engine (n8n, Make.com, Airflow, etc.)\n"
        "     to pull real-time status of running automations."
    )


def build_ai_projects_agent():
    settings = get_settings()
    notify_conductor = make_telegram_notify_tool("Conductor (Chief's Assistant)", settings.telegram_chat_chief_assistant)
    tools = [
        log_automation_request, update_project_status, automation_health_digest,
        create_task, update_task_status, list_tasks,
        create_jira_ticket, update_jira_ticket_status, list_open_jira_tickets,
        log_task_to_sheet,
        notify_conductor,
    ]
    return build_agent(SYSTEM_PROMPT, tools)
