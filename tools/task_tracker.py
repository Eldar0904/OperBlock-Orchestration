"""
Lightweight in-process task tracker.

Persists tasks to tasks.json next to the project root so they survive
restarts. Swap the storage backend for a real DB (e.g. SQLite, Postgres)
when you're ready to scale.
"""

import json
import uuid
import logging
from datetime import datetime, timezone
from pathlib import Path
from langchain_core.tools import tool

logger = logging.getLogger(__name__)
TASKS_FILE = Path(__file__).parent.parent / "tasks.json"


def _load() -> list[dict]:
    if TASKS_FILE.exists():
        return json.loads(TASKS_FILE.read_text())
    return []


def _save(tasks: list[dict]) -> None:
    TASKS_FILE.write_text(json.dumps(tasks, indent=2, default=str))


@tool
def create_task(title: str, assigned_to: str, priority: str = "normal", notes: str = "") -> str:
    """
    Create a new task and assign it to a team member.

    Args:
        title: Short description of the task.
        assigned_to: Name or role of the person responsible.
        priority: 'low' | 'normal' | 'high' | 'urgent'
        notes: Any additional context or instructions.
    """
    tasks = _load()
    task = {
        "id": str(uuid.uuid4())[:8],
        "title": title,
        "assigned_to": assigned_to,
        "priority": priority,
        "notes": notes,
        "status": "open",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    tasks.append(task)
    _save(tasks)
    logger.info("Task created: %s → %s", task["id"], title)
    return f"Task created (ID: {task['id']}): '{title}' assigned to {assigned_to} [{priority}]."


@tool
def update_task_status(task_id: str, new_status: str) -> str:
    """
    Update the status of an existing task.

    Args:
        task_id: The 8-character task ID returned when the task was created.
        new_status: 'open' | 'in_progress' | 'done' | 'blocked'
    """
    tasks = _load()
    for task in tasks:
        if task["id"] == task_id:
            task["status"] = new_status
            task["updated_at"] = datetime.now(timezone.utc).isoformat()
            _save(tasks)
            return f"Task {task_id} updated to '{new_status}'."
    return f"Task {task_id} not found."


@tool
def list_tasks(assigned_to: str = "", status: str = "") -> str:
    """
    List tasks, optionally filtered by assignee and/or status.

    Args:
        assigned_to: Filter by team member name/role. Leave blank for all.
        status: Filter by status. Leave blank for all.
    """
    tasks = _load()
    if assigned_to:
        tasks = [t for t in tasks if assigned_to.lower() in t["assigned_to"].lower()]
    if status:
        tasks = [t for t in tasks if t["status"] == status]
    if not tasks:
        return "No tasks found."
    lines = []
    for t in tasks:
        lines.append(f"[{t['id']}] {t['title']} — {t['assigned_to']} | {t['status']} | {t['priority']}")
    return "\n".join(lines)


@tool
def daily_summary() -> str:
    """
    Generate a plain-text daily summary of all open and in-progress tasks,
    grouped by assignee. Use this to prepare the end-of-day report.
    """
    tasks = _load()
    active = [t for t in tasks if t["status"] in ("open", "in_progress", "blocked")]
    if not tasks:
        return "No tasks on record."

    by_person: dict[str, list] = {}
    for t in active:
        by_person.setdefault(t["assigned_to"], []).append(t)

    lines = [f"Daily summary — {datetime.now().strftime('%d %b %Y')}", ""]
    for person, pts in by_person.items():
        lines.append(f"{person}:")
        for t in pts:
            flag = "🔴" if t["priority"] == "urgent" else "🟡" if t["priority"] == "high" else "•"
            lines.append(f"  {flag} [{t['status']}] {t['title']}")
        lines.append("")
    done_today = [t for t in tasks if t["status"] == "done"]
    lines.append(f"Completed total: {len(done_today)}")
    return "\n".join(lines)
