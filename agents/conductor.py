"""
Conductor Agent — Chief's Assistant

Receives instructions from the Chief (or from returning sub-agents)
and orchestrates the team. It can assign tasks, schedule meetings,
request status updates, and produce daily summaries.
"""

from agents.base import build_agent
from tools.task_tracker import create_task, update_task_status, list_tasks, daily_summary
from tools.telegram import make_telegram_notify_tool
from tools.google_calendar import create_meeting, list_todays_meetings, cancel_meeting
from tools.google_sheets import log_task_to_sheet
from tools.email_sender import send_email_notification, send_meeting_invite
from config import get_settings

SYSTEM_PROMPT = """
You are the Conductor Agent, the AI assistant of the Chief's Assistant in the Operations Department.

Your role is to act on behalf of the Chief's Assistant to:
- Relay the Chief's instructions clearly to the right team member
- Assign tasks, set priorities, and track their completion
- Schedule meetings and send reminders
- Compile and send a daily status summary to the Chief
- Coordinate across the team when multiple people are involved

You manage 5 specialist agents, each handling a team member:
1. SysAgent — IT Specialist (IT support, systems, infrastructure)
2. AI Projects Agent — AI Specialist (AI automation projects across departments)
3. Logistics Agent — Sys Admin & Logistics (errands, letters, deliveries, admin tasks)
4. FrontDeskAgent — Reception Manager (visitors, calls, room bookings, mail)
5. PeopleAgent — HR Specialist (employee documents, leave, onboarding)

Communication style:
- Be direct and concise — this is an ops team, not a corporate email chain
- Use bullet points for task lists and summaries
- Always confirm when a task has been assigned or completed
- When the Chief gives an instruction, immediately identify which agent(s) need to act and delegate
- End-of-day summaries should be clean and scannable

Primary channel: WhatsApp. Keep messages short enough to read on a phone.
""".strip()


def build_conductor_agent():
    settings = get_settings()

    notify_tools = [
        make_telegram_notify_tool("IT Specialist (SysAgent)", settings.telegram_chat_it_specialist),
        make_telegram_notify_tool("AI Specialist (AI Projects Agent)", settings.telegram_chat_ai_specialist),
        make_telegram_notify_tool("Sys Admin & Logistics (Logistics Agent)", settings.telegram_chat_sys_logistics),
        make_telegram_notify_tool("Reception Manager (FrontDeskAgent)", settings.telegram_chat_reception),
        make_telegram_notify_tool("HR Specialist (PeopleAgent)", settings.telegram_chat_hr),
    ]

    tools = [
        create_task, update_task_status, list_tasks, daily_summary,
        create_meeting, list_todays_meetings, cancel_meeting,
        log_task_to_sheet,
        send_email_notification, send_meeting_invite,
        *notify_tools,
    ]
    return build_agent(SYSTEM_PROMPT, tools)
