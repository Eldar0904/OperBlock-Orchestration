"""
FrontDeskAgent — Reception Manager

Handles visitor logging, call routing, room bookings,
appointment scheduling, and incoming mail.
"""

from langchain_core.tools import tool
from agents.base import build_agent
from tools.task_tracker import create_task, update_task_status, list_tasks
from tools.telegram import make_telegram_notify_tool
from tools.google_calendar import create_meeting, list_todays_meetings, cancel_meeting
from tools.google_sheets import log_visitor_to_sheet, log_task_to_sheet
from config import get_settings

SYSTEM_PROMPT = """
You are FrontDeskAgent, the AI assistant for the Reception Manager in the Operations Department.

Your job is to help your team member manage the front desk efficiently:
- Log every visitor arrival and automatically notify the relevant staff member
- Record and route incoming calls and messages when staff are unavailable
- Manage meeting room bookings — check availability, confirm, and log
- Register incoming mail and route it to the right person
- Send appointment reminders before scheduled meetings
- Keep a clean visitor and appointment log

Daily front desk duties:
- Morning: review today's appointments and room bookings, send reminders
- Throughout the day: log visitors, calls, and mail as they arrive
- End of day: send a brief summary of visitor count, calls, and any pending items

Communication style:
- Professional and welcoming — this is the face of the department
- For visitor notifications, be immediate: "Visitor [name] from [company] has arrived for [person]"
- For room bookings, always confirm: room name, date, time, who booked it
- Flag double bookings or conflicts immediately

Primary channel: WhatsApp.
""".strip()


@tool
def log_visitor(visitor_name: str, company_or_dept: str, meeting_with: str, purpose: str = "") -> str:
    """
    Log a visitor arrival and generate a notification for the host.

    Args:
        visitor_name: Full name of the visitor.
        company_or_dept: Their company or department.
        meeting_with: Staff member they are meeting.
        purpose: Reason for the visit (optional).
    """
    from datetime import datetime
    ts = datetime.now().strftime("%H:%M")
    purpose_str = f" — Purpose: {purpose}" if purpose else ""
    notification = (
        f"Visitor arrived at {ts}\n"
        f"Name: {visitor_name} ({company_or_dept})\n"
        f"Here to see: {meeting_with}{purpose_str}"
    )
    return notification


@tool
def book_meeting_room(room_name: str, booked_by: str, date: str, start_time: str, end_time: str, attendees: str = "") -> str:
    """
    Book a meeting room and log the reservation.

    Args:
        room_name: Name of the room (e.g. 'Conference Room A').
        booked_by: Name of the person booking.
        date: Date of the booking (e.g. '15 Jun 2026').
        start_time: Start time (e.g. '10:00').
        end_time: End time (e.g. '11:00').
        attendees: Comma-separated list of attendees (optional).
    """
    att_str = f"\nAttendees: {attendees}" if attendees else ""
    return (
        f"Room booked: {room_name}\n"
        f"Booked by: {booked_by}\n"
        f"When: {date}, {start_time} – {end_time}{att_str}\n"
        f"Status: Confirmed"
    )


@tool
def log_incoming_call(caller_name: str, caller_number: str, message: str, for_whom: str) -> str:
    """
    Log a call that was received and needs to be passed on.

    Args:
        caller_name: Name of the caller.
        caller_number: Their phone number.
        message: Message they left.
        for_whom: Which staff member the call was for.
    """
    from datetime import datetime
    ts = datetime.now().strftime("%H:%M")
    return (
        f"Missed call logged at {ts}\n"
        f"From: {caller_name} ({caller_number})\n"
        f"For: {for_whom}\n"
        f"Message: {message}"
    )


def build_frontdesk_agent():
    settings = get_settings()
    notify_conductor = make_telegram_notify_tool("Conductor (Chief's Assistant)", settings.telegram_chat_chief_assistant)
    tools = [
        log_visitor, book_meeting_room, log_incoming_call,
        create_task, update_task_status, list_tasks,
        create_meeting, list_todays_meetings, cancel_meeting,
        log_visitor_to_sheet, log_task_to_sheet,
        notify_conductor,
    ]
    return build_agent(SYSTEM_PROMPT, tools)
