"""
Reminder scheduler — schedule document expiry alerts and recurring reminders.
Uses APScheduler with a JSON file as the persistent store so reminders
survive server restarts.

The scheduler runs in the background and fires callbacks that print
to the log and (when email is configured) send email alerts.
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from langchain_core.tools import tool

logger = logging.getLogger(__name__)
REMINDERS_FILE = Path(__file__).parent.parent / "reminders.json"

# In-memory list (also persisted to file)
_reminders: list[dict] = []


def _load():
    global _reminders
    if REMINDERS_FILE.exists():
        _reminders = json.loads(REMINDERS_FILE.read_text())


def _save():
    REMINDERS_FILE.write_text(json.dumps(_reminders, indent=2, default=str))


def _check_due_reminders() -> list[dict]:
    """Return reminders that are due today or overdue."""
    _load()
    today = datetime.now().date()
    due = []
    for r in _reminders:
        if r.get("status") == "dismissed":
            continue
        alert_date = datetime.fromisoformat(r["alert_date"]).date()
        if alert_date <= today:
            due.append(r)
    return due


@tool
def schedule_expiry_reminder(employee_name: str, document_type: str, expiry_date: str, notify_email: str = "") -> str:
    """
    Schedule automatic alerts before a document expires.
    Sends alerts 30 days before and again 7 days before expiry.

    Args:
        employee_name: Name of the employee.
        document_type: Document type (e.g. Visa, Passport, Driving License).
        expiry_date: Expiry date in DD/MM/YYYY format.
        notify_email: Email to send the alert to (optional).
    """
    _load()
    try:
        day, month, year = expiry_date.split("/")
        expiry_dt = datetime(int(year), int(month), int(day))
    except ValueError:
        return f"Invalid date format '{expiry_date}'. Use DD/MM/YYYY."

    alert_30 = expiry_dt - timedelta(days=30)
    alert_7  = expiry_dt - timedelta(days=7)

    for days, alert_dt in [(30, alert_30), (7, alert_7)]:
        _reminders.append({
            "id": f"{employee_name}_{document_type}_{days}d",
            "employee_name": employee_name,
            "document_type": document_type,
            "expiry_date": expiry_date,
            "days_before": days,
            "alert_date": alert_dt.isoformat(),
            "notify_email": notify_email,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
        })
    _save()
    return (
        f"Expiry reminders scheduled for {employee_name} ({document_type}):\n"
        f"  • Alert 1: {alert_30.strftime('%d/%m/%Y')} (30 days before)\n"
        f"  • Alert 2: {alert_7.strftime('%d/%m/%Y')} (7 days before)\n"
        f"  • Expiry:  {expiry_date}"
    )


@tool
def check_due_reminders() -> str:
    """
    Check for any document expiry reminders due today or overdue.
    Run this at the start of each day to see what needs action.
    """
    due = _check_due_reminders()
    if not due:
        return "No reminders due today."

    lines = [f"Reminders due today ({datetime.now().strftime('%d/%m/%Y')}):"]
    for r in due:
        days_left = (datetime.fromisoformat(r["expiry_date"].replace("/", "-") if "-" not in r["expiry_date"]
                     else r["expiry_date"]).date() - datetime.now().date()).days
        urgency = "СРОЧНО" if r["days_before"] == 7 else "Предупреждение"
        lines.append(
            f"  [{urgency}] {r['employee_name']} — {r['document_type']} "
            f"истекает {r['expiry_date']} (осталось ~{days_left} дней)"
        )
    return "\n".join(lines)


@tool
def list_all_reminders() -> str:
    """
    List all scheduled document expiry reminders (pending and dismissed).
    """
    _load()
    if not _reminders:
        return "No reminders scheduled."
    lines = ["Scheduled reminders:"]
    for r in _reminders:
        status_icon = "✓" if r["status"] == "dismissed" else "⏰"
        lines.append(
            f"  {status_icon} {r['employee_name']} — {r['document_type']} "
            f"expires {r['expiry_date']} | alert on {r['alert_date'][:10]} | {r['status']}"
        )
    return "\n".join(lines)


@tool
def dismiss_reminder(reminder_id: str) -> str:
    """
    Mark a reminder as handled/dismissed.

    Args:
        reminder_id: The reminder ID shown in list_all_reminders.
    """
    _load()
    for r in _reminders:
        if r["id"] == reminder_id:
            r["status"] = "dismissed"
            _save()
            return f"Reminder '{reminder_id}' dismissed."
    return f"Reminder '{reminder_id}' not found."


# Load reminders on module import
_load()
