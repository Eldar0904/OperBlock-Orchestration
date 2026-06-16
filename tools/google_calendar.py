"""
Google Calendar tools — book meetings, check availability, list events.

Setup:
1. console.cloud.google.com → enable Google Calendar API
2. Use the same Service Account as Google Sheets
3. Share your calendar with the service account email (Make changes to events)
4. Set GOOGLE_CALENDAR_ID in .env
"""

import logging
from datetime import datetime, timedelta
from functools import lru_cache
from langchain_core.tools import tool
from config import get_settings

logger = logging.getLogger(__name__)


@lru_cache
def _get_service():
    """Return an authenticated Google Calendar service (cached)."""
    try:
        from googleapiclient.discovery import build
        from google.oauth2.service_account import Credentials
        scopes = ["https://www.googleapis.com/auth/calendar"]
        creds = Credentials.from_service_account_file(
            get_settings().google_credentials_file, scopes=scopes
        )
        return build("calendar", "v3", credentials=creds)
    except Exception as e:
        logger.warning("Google Calendar service unavailable: %s", e)
        return None


@tool
def create_meeting(title: str, date: str, start_time: str, duration_minutes: int = 60, attendee_emails: str = "", notes: str = "") -> str:
    """
    Create a meeting in Google Calendar.

    Args:
        title: Meeting title.
        date: Date in DD/MM/YYYY format (e.g. '20/06/2026').
        start_time: Start time in HH:MM format (e.g. '10:00').
        duration_minutes: Duration in minutes (default 60).
        attendee_emails: Comma-separated attendee emails (optional).
        notes: Meeting agenda or description (optional).
    """
    service = _get_service()
    if not service:
        return f"Meeting noted: '{title}' on {date} at {start_time} ({duration_minutes} min). Google Calendar not connected — add credentials to activate."

    try:
        day, month, year = date.split("/")
        hour, minute = start_time.split(":")
        start_dt = datetime(int(year), int(month), int(day), int(hour), int(minute))
        end_dt = start_dt + timedelta(minutes=duration_minutes)

        event = {
            "summary": title,
            "description": notes,
            "start": {"dateTime": start_dt.isoformat(), "timeZone": "Asia/Almaty"},
            "end":   {"dateTime": end_dt.isoformat(),   "timeZone": "Asia/Almaty"},
        }
        if attendee_emails:
            event["attendees"] = [{"email": e.strip()} for e in attendee_emails.split(",") if e.strip()]

        result = service.events().insert(
            calendarId=get_settings().google_calendar_id,
            body=event,
            sendUpdates="all",
        ).execute()
        link = result.get("htmlLink", "")
        return f"Meeting created: '{title}' on {date} at {start_time}. Calendar link: {link}"
    except Exception as e:
        logger.error("Calendar event creation failed: %s", e)
        return f"Failed to create meeting: {e}"


@tool
def list_todays_meetings() -> str:
    """
    List all meetings scheduled for today from Google Calendar.
    """
    service = _get_service()
    if not service:
        return "Google Calendar not connected — add credentials to activate."

    try:
        today = datetime.now().date()
        time_min = datetime(today.year, today.month, today.day, 0, 0, 0).isoformat() + "Z"
        time_max = datetime(today.year, today.month, today.day, 23, 59, 59).isoformat() + "Z"

        events_result = service.events().list(
            calendarId=get_settings().google_calendar_id,
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
        ).execute()
        events = events_result.get("items", [])

        if not events:
            return f"No meetings scheduled for today ({today.strftime('%d/%m/%Y')})."

        lines = [f"Meetings for today ({today.strftime('%d/%m/%Y')}):"]
        for e in events:
            start = e["start"].get("dateTime", e["start"].get("date", ""))
            if "T" in start:
                start = datetime.fromisoformat(start.replace("Z", "")).strftime("%H:%M")
            lines.append(f"  {start} — {e.get('summary', 'No title')}")
        return "\n".join(lines)
    except Exception as e:
        logger.error("Calendar list failed: %s", e)
        return f"Failed to fetch meetings: {e}"


@tool
def cancel_meeting(event_title: str, date: str) -> str:
    """
    Cancel a meeting by title and date.

    Args:
        event_title: Title of the meeting to cancel.
        date: Date in DD/MM/YYYY format.
    """
    service = _get_service()
    if not service:
        return "Google Calendar not connected."

    try:
        day, month, year = date.split("/")
        time_min = datetime(int(year), int(month), int(day), 0, 0).isoformat() + "Z"
        time_max = datetime(int(year), int(month), int(day), 23, 59).isoformat() + "Z"

        events_result = service.events().list(
            calendarId=get_settings().google_calendar_id,
            timeMin=time_min, timeMax=time_max,
            singleEvents=True,
        ).execute()

        for event in events_result.get("items", []):
            if event_title.lower() in event.get("summary", "").lower():
                service.events().delete(
                    calendarId=get_settings().google_calendar_id,
                    eventId=event["id"],
                    sendUpdates="all",
                ).execute()
                return f"Meeting '{event['summary']}' on {date} cancelled."
        return f"No meeting found with title '{event_title}' on {date}."
    except Exception as e:
        return f"Failed to cancel meeting: {e}"
