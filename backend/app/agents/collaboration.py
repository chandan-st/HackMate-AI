"""Agent 6: Collaboration assistant for the group chat (answers @ai mentions, summarises discussions)."""
import logging

from .. import llm
from ..rag.store import retrieve
from . import heuristics
from .schemas import DiscussionSummary

log = logging.getLogger("hackmate.collab")


def _project_context(workspace, members, tasks) -> str:
    bp = workspace.blueprint or {}
    team = "\n".join(f"- {m.user.name}: {m.role or 'unassigned'}" for m in members)
    status = {}
    for t in tasks:
        status[t.status] = status.get(t.status, 0) + 1
    blocked = [f"{t.title} ({t.assignee.name if t.assignee else '?'}): {t.blocker_note}" for t in tasks if t.status == "blocked"]
    arch = bp.get("architecture", {})
    return (f"Project: {bp.get('analysis', {}).get('title', workspace.name)}\n"
            f"Summary: {bp.get('analysis', {}).get('summary', workspace.problem_statement[:400])}\n"
            f"Architecture: {arch.get('overview', 'n/a')}\n"
            f"API endpoints: {arch.get('api_endpoints', [])}\n"
            f"Team:\n{team}\nTask status counts: {status}\nBlocked: {blocked or 'none'}")


def reply(*, workspace, members, tasks, recent: list[dict], question: str, asker: str) -> str:
    hits = retrieve(workspace.id, question, None, k=3)
    refs = "\n\n".join(f"(source: {h['source']})\n{h['text'][:600]}" for h in hits)
    convo = "\n".join(f"{m['sender']}: {m['content']}" for m in recent[-20:])
    system = f"""You are HackMate, the shared AI teammate in a hackathon team's group chat.
You help with technical questions, collaborative debugging, integration between frontend/backend/AI/cloud,
and coordination (who should do what). Be concise, friendly and concrete; use Markdown and short code snippets.
Address people by name. If the question concerns another member's area, say who should handle it.

{_project_context(workspace, members, tasks)}

Reference material:
{refs or '(none)'}"""
    user = f"Recent conversation:\n{convo}\n\n{asker} asks you: {question}"
    try:
        return llm.chat(system, [("human", user)])
    except Exception as exc:
        if not isinstance(exc, llm.LLMUnavailable):
            log.exception("Collaboration LLM call failed")
        lines = ["_(offline mode: set `LLM_API_KEY` for full answers)_\n"]
        owners = [m for m in members if m.role]
        if owners:
            lines.append("**Who owns what:** " + "; ".join(f"{m.user.name} -> {m.role}" for m in owners))
        if hits:
            lines.append(f"\n**Possibly relevant ({hits[0]['source']}):**\n{hits[0]['text'][:500]}")
        return "\n".join(lines)


def summarize(recent: list[dict]) -> DiscussionSummary:
    convo = "\n".join(f"{m['sender']}: {m['content']}" for m in recent)
    system = ("You summarise a hackathon team's chat. Extract the key points, decisions made, action items "
              "(with owner names) and open questions. Be faithful to the conversation; do not invent anything.")
    try:
        return llm.structured(DiscussionSummary, system, convo)
    except Exception as exc:
        if not isinstance(exc, llm.LLMUnavailable):
            log.exception("Summary LLM call failed")
        return heuristics.summarize_discussion(recent)


def format_summary(s: DiscussionSummary) -> str:
    out = [f"### Discussion summary\n{s.summary}"]
    for title, items in [("Decisions", s.decisions), ("Action items", s.action_items), ("Open questions", s.open_questions)]:
        if items:
            out.append(f"**{title}**\n" + "\n".join(f"- {i}" for i in items))
    return "\n\n".join(out)
