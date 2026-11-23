"""Agent 5: Personalized Tutor. Role-specific persona + member's tasks + RAG context."""
import logging

from .. import llm
from ..rag.store import retrieve

log = logging.getLogger("hackmate.tutor")

PERSONAS = {
    "frontend": ("Frontend Tutor", "React, JavaScript, Vite, Tailwind CSS, UI/UX and API integration with Axios"),
    "backend": ("Backend Tutor", "Python, FastAPI, SQLAlchemy, PostgreSQL, REST API design, JWT auth and WebSockets"),
    "ai": ("AI/ML Tutor", "LLMs, prompt engineering, LangChain/LangGraph, RAG with FAISS, embeddings and model integration"),
    "cloud": ("Cloud Tutor", "Git/GitHub, Docker, CI/CD with GitHub Actions, AWS/Render deployment and environment config"),
}


def persona(track: str | None) -> tuple[str, str]:
    return PERSONAS.get(track or "", ("Project Tutor", "full-stack web development and the project's chosen stack"))


def answer(*, workspace, membership, user_name: str, tasks: list, history: list, question: str) -> tuple[str, list[dict]]:
    track = membership.track
    name, focus = persona(track)
    hits = retrieve(workspace.id, question, track, k=4)
    bp = workspace.blueprint or {}
    stack = bp.get("architecture", {})
    stack_line = "; ".join(
        f"{k}: {', '.join(t['name'] for t in stack.get(k, []))}"
        for k in ["frontend", "backend", "database", "ai_ml", "cloud_devops"] if stack.get(k))
    open_tasks = [t for t in tasks if t.status != "done"][:8]
    task_lines = "\n".join(f"- [Day {t.day}, {t.priority}, {t.status}] {t.title}: {t.description}" for t in open_tasks) or "- (no open tasks)"
    context = "\n\n".join(f"[{i + 1}] (source: {h['source']})\n{h['text']}" for i, h in enumerate(hits)) or "(no documents matched)"
    sources = [{"source": h["source"], "score": h["score"], "excerpt": h["text"][:240]} for h in hits]

    system = f"""You are the {name} inside HackMate AI, a patient, practical mentor for a hackathon team member.
Your specialty: {focus}.

Student: {user_name} - role: {membership.role or 'not yet assigned'} (experience: {membership.experience}).
Known skills: {', '.join(membership.skills or []) or 'not specified'}.
Learning focus: {', '.join(membership.learning_focus or []) or 'n/a'}.

Project: {bp.get('analysis', {}).get('title', workspace.name)} - {bp.get('analysis', {}).get('summary', workspace.problem_statement[:300])}
Stack: {stack_line or 'not decided yet'}

Their open tasks:
{task_lines}

Retrieved reference material (cite as [1], [2] when you use it):
{context}

How to teach:
- Tie explanations to THIS project and their current tasks.
- Explain concepts simply, then give step-by-step implementation guidance with short, runnable code examples.
- For debugging, ask for/inspect the error, explain the root cause, then the fix.
- When asked for practice, give 2-3 small exercises with hints (no full solutions unless asked).
- When asked for a roadmap, produce an ordered, time-boxed learning plan that fits the hackathon.
- Use Markdown. Be concise; prefer doing over theory."""

    msgs = [("human" if m.role == "user" else "ai", m.content) for m in history[-10:]]
    msgs.append(("human", question))
    try:
        return llm.chat(system, msgs), sources
    except Exception as exc:
        if not isinstance(exc, llm.LLMUnavailable):
            log.exception("Tutor LLM call failed")
        return _offline_answer(name, question, open_tasks, hits), sources


def _offline_answer(name, question, open_tasks, hits) -> str:
    parts = [f"**{name} (offline mode)** - no LLM is configured, so here is what I found in your knowledge base "
             f"for: *{question}*\n"]
    if hits:
        for i, h in enumerate(hits[:3], 1):
            parts.append(f"**[{i}] {h['source']}**\n\n{h['text'][:700]}\n")
    else:
        parts.append("No matching material yet. Upload docs or tutorials for your track in the Knowledge tab.\n")
    if open_tasks:
        t = open_tasks[0]
        parts.append(f"**Your next task:** {t.title} - {t.description}\n\n"
                     "Suggested approach: 1) read the relevant section above, 2) build the smallest working version, "
                     "3) test it, 4) share progress in the group chat.")
    parts.append("\n_Set `LLM_API_KEY` in backend/.env to enable full interactive tutoring._")
    return "\n".join(parts)
