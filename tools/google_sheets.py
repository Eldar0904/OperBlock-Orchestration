"""
Google Sheets tools — log tasks, deliveries, visitors, and HR records
to a shared team spreadsheet.

Setup:
1. console.cloud.google.com → enable Google Sheets API
2. Create a Service Account → download JSON → save as google_credentials.json
3. Share your Google Sheet with the service account email (Editor access)
4. Set GOOGLE_SHEET_ID in .env (from the sheet URL)
"""

import logging
from datetime import datetime
from functools import lru_cache
from langchain_core.tools import tool
from config import get_settings

logger = logging.getLogger(__name__)


@lru_cache
def _get_client():
    """Return an authenticated gspread client (cached)."""
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_file(
            get_settings().google_credentials_file, scopes=scopes
        )
        return gspread.authorize(creds)
    except Exception as e:
        logger.warning("Google Sheets client unavailable: %s", e)
        return None


def _append_row(sheet_name: str, row: list) -> bool:
    """Append a row to the named worksheet. Returns True on success."""
    client = _get_client()
    if not client:
        return False
    try:
        settings = get_settings()
        sh = client.open_by_key(settings.google_sheet_id)
        try:
            ws = sh.worksheet(sheet_name)
        except Exception:
            ws = sh.add_worksheet(title=sheet_name, rows=1000, cols=20)
        ws.append_row(row, value_input_option="USER_ENTERED")
        return True
    except Exception as e:
        logger.error("Sheets append failed: %s", e)
        return False


@tool
def log_task_to_sheet(title: str, assigned_to: str, priority: str, status: str = "open") -> str:
    """
    Log a task to the shared Google Sheet (Tasks tab).

    Args:
        title: Task description.
        assigned_to: Team member responsible.
        priority: low | normal | high | urgent
        status: open | in_progress | done | blocked
    """
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    ok = _append_row("Tasks", [ts, title, assigned_to, priority, status])
    return "Task logged to Google Sheet." if ok else "Google Sheets not connected — task saved locally only."


@tool
def log_delivery_to_sheet(direction: str, item_type: str, party: str, description: str) -> str:
    """
    Log a delivery or dispatch to the shared Google Sheet (Deliveries tab).

    Args:
        direction: 'incoming' or 'outgoing'
        item_type: letter | package | document | supply
        party: Sender (incoming) or recipient (outgoing)
        description: Brief description of the item
    """
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    ok = _append_row("Deliveries", [ts, direction.upper(), item_type, party, description, "pending"])
    return "Delivery logged to Google Sheet." if ok else "Google Sheets not connected — logged locally only."


@tool
def log_visitor_to_sheet(visitor_name: str, company: str, meeting_with: str, purpose: str = "") -> str:
    """
    Log a visitor arrival to the shared Google Sheet (Visitors tab).

    Args:
        visitor_name: Full name of the visitor.
        company: Their company or department.
        meeting_with: Staff member they are visiting.
        purpose: Reason for visit (optional).
    """
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    ok = _append_row("Visitors", [ts, visitor_name, company, meeting_with, purpose])
    return "Visitor logged to Google Sheet." if ok else "Google Sheets not connected — logged locally only."


@tool
def log_hr_document_to_sheet(employee_name: str, document_type: str, status: str, notes: str = "") -> str:
    """
    Log an HR document request to the shared Google Sheet (HR Documents tab).

    Args:
        employee_name: Full name of the employee.
        document_type: Type of document requested.
        status: received | processing | ready | delivered
        notes: Any additional notes (optional).
    """
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    ok = _append_row("HR Documents", [ts, employee_name, document_type, status, notes])
    return "HR document logged to Google Sheet." if ok else "Google Sheets not connected — logged locally only."
