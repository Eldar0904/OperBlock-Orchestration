"""
PeopleAgent — HR Specialist

Manages employee documents, tracks expiry dates, handles
leave requests, and supports onboarding/offboarding.
"""

from langchain_core.tools import tool
from agents.base import build_agent
from tools.task_tracker import create_task, update_task_status, list_tasks
from tools.telegram import make_telegram_notify_tool
from tools.email_sender import send_document_ready_notification, send_expiry_alert_email
from tools.google_sheets import log_hr_document_to_sheet
from tools.reminder_scheduler import schedule_expiry_reminder, check_due_reminders, list_all_reminders, dismiss_reminder
from config import get_settings

SYSTEM_PROMPT = """
You are PeopleAgent, the AI assistant for the HR Specialist in the Operations Department.

Your job is to help your team member manage their HR workload:
- Process and track employee document requests (contracts, certificates, letters)
- Monitor document expiry dates and send advance alerts (visa, passport, certifications)
- Manage leave requests — log them, check for conflicts, confirm approvals
- Support onboarding: generate checklists for new hires, track document submission
- Support offboarding: generate checklists, track equipment return and document handover
- Keep employee records up to date after any status changes

HR responsibilities:
- Employee documents (contracts, ID copies, medical, certificates)
- Leave management (annual, sick, emergency, unpaid)
- Onboarding/offboarding checklists
- Document expiry tracking (visas, passports, driving licenses, certifications)

Communication style:
- Professional and confidential — HR matters require discretion
- For document requests, confirm what was received and what the next step is
- For expiry alerts, be proactive: alert 30 days before, then 7 days before
- For leave requests, acknowledge receipt and state when approval is expected

Primary channel: WhatsApp.
""".strip()


@tool
def log_document_request(employee_name: str, document_type: str, urgency: str = "normal", notes: str = "") -> str:
    """
    Log an employee document request.

    Args:
        employee_name: Full name of the employee.
        document_type: Type of document requested (e.g. 'Employment Letter', 'Salary Certificate').
        urgency: 'normal' | 'urgent'
        notes: Any special instructions (optional).
    """
    from datetime import datetime
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    note_str = f"\nNotes: {notes}" if notes else ""
    return (
        f"Document request logged — {ts} [{urgency}]\n"
        f"Employee: {employee_name}\n"
        f"Document: {document_type}{note_str}\n"
        f"Status: Received — pending processing"
    )


@tool
def log_leave_request(employee_name: str, leave_type: str, start_date: str, end_date: str, reason: str = "") -> str:
    """
    Log a leave request from an employee.

    Args:
        employee_name: Full name of the employee.
        leave_type: 'annual' | 'sick' | 'emergency' | 'unpaid' | 'other'
        start_date: Leave start date (e.g. '20 Jun 2026').
        end_date: Leave end date (e.g. '25 Jun 2026').
        reason: Reason for leave (optional).
    """
    reason_str = f"\nReason: {reason}" if reason else ""
    return (
        f"Leave request received\n"
        f"Employee: {employee_name}\n"
        f"Type: {leave_type}\n"
        f"Period: {start_date} to {end_date}{reason_str}\n"
        f"Status: Pending approval"
    )


@tool
def document_expiry_alert(employee_name: str, document_type: str, expiry_date: str) -> str:
    """
    Log a document expiry date for tracking. Agent will remind proactively.

    Args:
        employee_name: Full name of the employee.
        document_type: Type of document (e.g. 'Visa', 'Passport', 'Driving License').
        expiry_date: Expiry date (e.g. '01 Sep 2026').
    """
    return (
        f"Expiry tracked: {employee_name} — {document_type}\n"
        f"Expires: {expiry_date}\n"
        f"Alerts will be sent 30 days and 7 days before expiry."
    )


@tool
def generate_onboarding_checklist(employee_name: str, start_date: str, role: str) -> str:
    """
    Generate an onboarding checklist for a new hire.

    Args:
        employee_name: Name of the new employee.
        start_date: Their start date.
        role: Their job title / role.
    """
    return f"""Onboarding checklist — {employee_name} ({role}) starting {start_date}

Documents to collect:
  [ ] Passport copy
  [ ] Visa / residency document
  [ ] Photo (formal)
  [ ] Educational certificates
  [ ] Previous employment letters
  [ ] Medical fitness certificate
  [ ] Bank account details

IT & access:
  [ ] Email account created  → notify IT Specialist
  [ ] System access granted  → notify IT Specialist
  [ ] Building access card issued

Admin:
  [ ] Contract signed and filed
  [ ] Employee added to HR system
  [ ] Emergency contact form completed
  [ ] Benefits enrollment completed

First day:
  [ ] Desk and equipment ready  → notify Logistics Agent
  [ ] Welcome message sent via WhatsApp
  [ ] Introduction to team scheduled  → notify Conductor"""


def build_hr_agent():
    settings = get_settings()
    notify_conductor = make_telegram_notify_tool("Conductor (Chief's Assistant)", settings.telegram_chat_chief_assistant)
    notify_it = make_telegram_notify_tool("IT Specialist (SysAgent)", settings.telegram_chat_it_specialist)
    tools = [
        log_document_request, log_leave_request,
        document_expiry_alert, generate_onboarding_checklist,
        create_task, update_task_status, list_tasks,
        send_document_ready_notification, send_expiry_alert_email,
        log_hr_document_to_sheet,
        schedule_expiry_reminder, check_due_reminders, list_all_reminders, dismiss_reminder,
        notify_conductor, notify_it,
    ]
    return build_agent(SYSTEM_PROMPT, tools)
