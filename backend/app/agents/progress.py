"""Agent 7: Progress Monitoring. Deterministic stats + LLM narrative + rescheduling."""
import json
import logging
from datetime import date

from .. import llm
from . import heuristics
from .schemas import ProgressReport

log = logging.getLogger("hackmate.progress")


def current_day(workspace) -> int:
    return max(1, min(workspace.hackathon_days, (date.today() - workspace.start_date).days + 1))


def compute_stats(workspace, members, tasks) -> dict:
    day = current_day(workspace)
    total = len(tasks)
    done = sum(t.status == "done" for t in tasks)
    overdue = [t for t in tasks if t.status != "done" and t.day < day]
    blocked = [t for t in tasks if t.status == "blocked"]
    expected_total = sum(1 for t in tasks if t.day < day) + 0.5 * sum(1 for t in tasks if t.day == day)
    per_member = []
    for m in members:
        mt = [t for t in tasks if t.assignee_id == m.user_id]
        md = sum(t.status == "done" for t in mt)
        per_member.append({
            "user_id": m.user_id, "name": m.user.name, "role": m.role, "total": len(mt), "done": md,
            "in_progress": sum(t.status == "in_progress" for t in mt),
            "blocked": sum(t.status == "blocked" for t in mt),
            "overdue": sum(t in overdue for t in mt),
            "pct": round(100 * md / len(mt)) if mt else 0,
        })
    per_day = [{"day": d, "total": sum(t.day == d for t in tasks), "done": sum(t.day == d and t.status == "done" for t in tasks)}
               for d in range(1, workspace.hackathon_days + 1)]
    return {
        "current_day": day, "days": workspace.hackathon_days, "total": total, "done": done,
        "completion_pct": round(100 * done / total) if total else 0,
        "expected_pct": round(100 * expected_total / total) if total else 0,
        "overdue_count": len(overdue), "blocked_count": len(blocked),
        "members": per_member, "per_day": per_day,
        "overdue_tasks": [_t(t) for t in overdue], "blocked_tasks": [_t(t) for t in blocked],
    }


def _t(t) -> dict:
    return {"id": t.id, "title": t.title, "day": t.day, "priority": t.priority,
            "assignee": t.assignee.name if t.assignee else "unassigned", "blocker_note": t.blocker_note}


def analyze(workspace, stats: dict) -> tuple[ProgressReport, str]:
    system = """You are the Progress Monitoring agent of HackMate AI. Given task statistics for a hackathon team,
assess project health, highlight wins, list blockers and dependencies at risk, and give specific, actionable
recommendations (reprioritise, cut scope, pair members, reschedule). Name people. Be brief and direct."""
    user = f"Project: {workspace.name}\nStats:\n{json.dumps(stats, indent=1)}"
    try:
        return llm.structured(ProgressReport, system, user), "llm"
    except Exception as exc:
        if not isinstance(exc, llm.LLMUnavailable):
            log.exception("Progress LLM call failed")
        return heuristics.progress_report(stats), "offline"


def reschedule(workspace, tasks) -> list[dict]:
    """Move unfinished overdue tasks to today, high priority first, spilling over to later days
    when a member would exceed 4 open tasks on a day."""
    day = current_day(workspace)
    last = workspace.hackathon_days
    load: dict[tuple[int | None, int], int] = {}
    for t in tasks:
        if t.status != "done" and t.day >= day:
            load[(t.assignee_id, t.day)] = load.get((t.assignee_id, t.day), 0) + 1
    order = {"high": 0, "medium": 1, "low": 2}
    changes = []
    for t in sorted((t for t in tasks if t.status != "done" and t.day < day), key=lambda t: (order.get(t.priority, 1), t.day)):
        target = day
        while target < last and load.get((t.assignee_id, target), 0) >= 4:
            target += 1
        load[(t.assignee_id, target)] = load.get((t.assignee_id, target), 0) + 1
        changes.append({"id": t.id, "title": t.title, "from_day": t.day, "to_day": target})
        t.day = target
        if t.priority == "low" and target == last:
            t.priority = "medium"
    return changes
