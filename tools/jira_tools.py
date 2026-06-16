"""
Jira tools — create and update tickets for IT support and AI projects.

Setup:
1. Go to yourcompany.atlassian.net
2. Profile → Manage Account → Security → Create API Token
3. Fill in JIRA_SERVER, JIRA_EMAIL, JIRA_API_TOKEN, JIRA_PROJECT_KEY in .env
"""

import logging
from functools import lru_cache
from langchain_core.tools import tool
from config import get_settings

logger = logging.getLogger(__name__)


@lru_cache
def _get_jira():
    """Return an authenticated Jira client (cached)."""
    try:
        from jira import JIRA
        settings = get_settings()
        if not settings.jira_server or not settings.jira_api_token:
            return None
        client = JIRA(
            server=settings.jira_server,
            basic_auth=(settings.jira_email, settings.jira_api_token),
        )
        logger.info("Jira client connected to %s", settings.jira_server)
        return client
    except Exception as e:
        logger.warning("Jira client unavailable: %s", e)
        return None


@tool
def create_jira_ticket(summary: str, description: str, issue_type: str = "Task", priority: str = "Medium", assignee_email: str = "") -> str:
    """
    Create a new Jira ticket in the ops project.

    Args:
        summary: Short title of the ticket.
        description: Full description of the issue or task.
        issue_type: Task | Bug | Story | Epic (default: Task)
        priority: Lowest | Low | Medium | High | Highest (default: Medium)
        assignee_email: Email of the person to assign (optional).
    """
    jira = _get_jira()
    if not jira:
        return f"Jira ticket noted: [{priority}] {summary} — Jira not connected. Add credentials to .env to activate."

    try:
        settings = get_settings()
        fields = {
            "project": {"key": settings.jira_project_key},
            "summary": summary,
            "description": description,
            "issuetype": {"name": issue_type},
            "priority": {"name": priority},
        }
        if assignee_email:
            fields["assignee"] = {"emailAddress": assignee_email}

        issue = jira.create_issue(fields=fields)
        return f"Jira ticket created: {issue.key} — '{summary}'. Link: {settings.jira_server}/browse/{issue.key}"
    except Exception as e:
        logger.error("Jira ticket creation failed: %s", e)
        return f"Failed to create Jira ticket: {e}"


@tool
def update_jira_ticket_status(ticket_key: str, new_status: str) -> str:
    """
    Transition a Jira ticket to a new status.

    Args:
        ticket_key: Jira ticket key (e.g. 'OPS-42').
        new_status: Target status (e.g. 'In Progress', 'Done', 'To Do').
    """
    jira = _get_jira()
    if not jira:
        return "Jira not connected."

    try:
        issue = jira.issue(ticket_key)
        transitions = jira.transitions(issue)
        for t in transitions:
            if new_status.lower() in t["name"].lower():
                jira.transition_issue(issue, t["id"])
                return f"Ticket {ticket_key} moved to '{t['name']}'."
        available = [t["name"] for t in transitions]
        return f"Status '{new_status}' not found. Available: {', '.join(available)}"
    except Exception as e:
        return f"Failed to update {ticket_key}: {e}"


@tool
def get_jira_ticket(ticket_key: str) -> str:
    """
    Fetch details of a Jira ticket by its key.

    Args:
        ticket_key: Jira ticket key (e.g. 'OPS-42').
    """
    jira = _get_jira()
    if not jira:
        return "Jira not connected."

    try:
        issue = jira.issue(ticket_key)
        return (
            f"Ticket: {issue.key}\n"
            f"Title: {issue.fields.summary}\n"
            f"Status: {issue.fields.status.name}\n"
            f"Priority: {issue.fields.priority.name}\n"
            f"Assignee: {getattr(issue.fields.assignee, 'displayName', 'Unassigned')}\n"
            f"Description: {str(issue.fields.description or '')[:300]}"
        )
    except Exception as e:
        return f"Failed to fetch {ticket_key}: {e}"


@tool
def list_open_jira_tickets() -> str:
    """
    List all open tickets in the ops Jira project assigned to the team.
    """
    jira = _get_jira()
    if not jira:
        return "Jira not connected."

    try:
        settings = get_settings()
        issues = jira.search_issues(
            f'project={settings.jira_project_key} AND status != Done ORDER BY priority DESC',
            maxResults=20,
        )
        if not issues:
            return "No open tickets."
        lines = ["Open Jira tickets:"]
        for i in issues:
            assignee = getattr(i.fields.assignee, "displayName", "Unassigned")
            lines.append(f"  [{i.key}] {i.fields.summary} — {i.fields.status.name} | {i.fields.priority.name} | {assignee}")
        return "\n".join(lines)
    except Exception as e:
        return f"Failed to list tickets: {e}"
