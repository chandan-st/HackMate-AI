"""Offline fallbacks for every agent, used when no LLM is configured or a call fails.

They are deliberately simple, deterministic and keyword-driven, so the platform stays usable
(and demoable) without network access.
"""
import re
from collections import Counter

from .schemas import (
    Architecture,
    Component,
    DiscussionSummary,
    Feature,
    Milestone,
    PlannedTask,
    ProblemAnalysis,
    ProgressReport,
    ProjectPlan,
    RoleAssignment,
    TeamAllocation,
    TechChoice,
)

TRACKS = ["frontend", "backend", "ai", "cloud"]
ROLE_NAMES = {
    "frontend": "Frontend Developer",
    "backend": "Backend Developer",
    "ai": "AI/ML Engineer",
    "cloud": "Cloud & DevOps Engineer",
}
TRACK_KEYWORDS = {
    "frontend": ["react", "javascript", "js", "typescript", "html", "css", "ui", "ux", "figma", "tailwind", "vue",
                 "angular", "next", "frontend", "design", "web"],
    "backend": ["python", "fastapi", "django", "flask", "node", "express", "sql", "postgres", "postgresql", "api",
                "java", "spring", "database", "mongodb", "backend", "rest", "go"],
    "ai": ["ml", "machine learning", "ai", "llm", "pytorch", "tensorflow", "nlp", "langchain", "data", "pandas",
           "rag", "deep learning", "numpy", "scikit", "sklearn", "computer vision", "genai"],
    "cloud": ["aws", "docker", "kubernetes", "devops", "ci/cd", "azure", "gcp", "linux", "terraform", "deployment",
              "git", "github actions", "cloud", "render", "nginx"],
}
LEARNING_FOCUS = {
    "frontend": ["React components & hooks", "Tailwind CSS", "Axios API integration", "React Router"],
    "backend": ["FastAPI routing & dependencies", "SQLAlchemy models", "JWT authentication", "WebSockets"],
    "ai": ["Prompt engineering", "LangChain / LangGraph", "Embeddings & FAISS", "Structured LLM outputs"],
    "cloud": ["Git workflows", "Environment configuration", "CI/CD with GitHub Actions", "Deploying to Render/AWS"],
}
DOMAINS = {
    "Healthcare": ["health", "patient", "hospital", "medical", "doctor", "clinic", "disease", "mental"],
    "Education": ["student", "education", "learning", "teacher", "course", "school", "exam", "tutor"],
    "FinTech": ["finance", "payment", "bank", "loan", "fraud", "transaction", "budget", "invest"],
    "Agriculture": ["farm", "crop", "agri", "soil", "irrigation", "harvest", "farmer"],
    "Sustainability": ["climate", "carbon", "energy", "waste", "environment", "pollution", "recycl", "water"],
    "Smart Cities & Mobility": ["traffic", "city", "transport", "parking", "urban", "vehicle", "road"],
    "Social Impact": ["ngo", "volunteer", "community", "donat", "disaster", "accessib", "women", "safety"],
    "Developer Productivity": ["developer", "code", "hackathon", "team", "productivity", "project"],
}
AI_HINTS = ["ai", "predict", "recommend", "chatbot", "llm", "classif", "detect", "analy", "generat", "intelligen",
            "personali", "nlp", "vision", "summar"]


def _norm(text: str) -> str:
    return text.lower()


def _has(text: str, kw: str) -> bool:
    return re.search(rf"(?<![a-z]){re.escape(kw)}", text) is not None


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+|;\s*", text)
    return [p.strip(" -•*\t") for p in parts if len(p.strip()) > 15]

_STOP = {"should", "would", "their", "which", "these", "there", "about", "users", "system", "platform", "build",
         "create", "develop", "design", "helps", "allow", "provide", "support", "being", "where", "while", "using",
         "able", "must", "track", "detect", "solution", "application"}
_LEAD = [r"^(build|create|develop|design|make)\s+(a|an|the)?\s*\w*\s*(that|which|to)\s+(helps?|allows?|enables?)\s+\w+\s+(to\s+)?",
         r"^.*?\b(should|must|can|will|need to)\s+(be able to\s+)?",
         r"^(the|a|an)\s+"]


def _feature_name(sentence: str) -> str:
    s = sentence.strip().rstrip(".")
    for pat in _LEAD:
        s2 = re.sub(pat, "", s, count=1, flags=re.I)
        if len(s2) > 8:
            s = s2
    words = re.findall(r"[A-Za-z][A-Za-z\-]*", s)
    cut = next((i for i, w in enumerate(words) if i >= 3 and w.lower() in {"and", "with", "from", "for", "so", "that"}), 6)
    return " ".join(words[:min(cut, 6)]).capitalize()


# ---------- Problem Analyzer ----------
def analyze(problem: str) -> ProblemAnalysis:
    low = _norm(problem)
    domain = max(DOMAINS, key=lambda d: sum(low.count(k) for k in DOMAINS[d]))
    if not any(k in low for k in DOMAINS[domain]):
        domain = "General Software"
    sents = _sentences(problem)
    needs_ai = any(h in low for h in AI_HINTS)

    candidate = [s for s in sents if re.search(r"\b(should|must|allow|enable|provide|track|help|build|create|"
                                                r"develop|users? can|platform|system|detect|predict)\b", s, re.I)]
    candidate = candidate or sents
    features: list[Feature] = [Feature(name="User accounts & onboarding",
                                       description="Sign up, log in and manage a basic profile.", priority="must")]
    for s in candidate[:5]:
        name = _feature_name(s)
        features.append(Feature(name=name, description=s[:220], priority="must" if len(features) < 4 else "should"))
    if needs_ai:
        features.append(Feature(name="AI insights engine",
                                description="LLM/ML component that analyses user data and returns recommendations.",
                                priority="must"))
    features.append(Feature(name="Dashboard", description="Overview screen summarising key data and actions.",
                            priority="should"))

    words = [w for w in re.findall(r"[a-z]{5,}", low) if w not in _STOP]
    top = [w for w, _ in Counter(words).most_common(2)]
    title = ("".join(w.capitalize() for w in top) + " AI") if top else "HackMate Project"

    return ProblemAnalysis(
        title=title,
        domain=domain,
        summary=(sents[0] if sents else problem[:200]) +
        f" The team will build a web-based {domain.lower()} solution with a focused MVP.",
        objectives=[s[:160] for s in sents[:3]] or ["Deliver a working MVP that addresses the problem statement."],
        target_users=["End users affected by the problem", "Administrators / operators"],
        functional_requirements=[f.description for f in features[:6]],
        non_functional_requirements=[
            "Responsive UI usable on mobile and desktop",
            "API responses under 2 seconds for core flows",
            "Secure authentication and protected user data",
            "Deployable to the cloud with a public demo URL",
        ],
        mvp_features=features[:7],
        stretch_features=["Analytics & reporting", "Notifications", "Multi-language support"],
        risks=["Scope creep within the hackathon timeline", "Integration issues between frontend, backend and AI",
               "Third-party API limits or latency"],
    )


# ---------- Technical Architect ----------
def architect(analysis: dict) -> Architecture:
    needs_ai = any(h in _norm(str(analysis)) for h in AI_HINTS)
    ai_ml = [TechChoice(name="Llama 3 (hosted API)", purpose="Language understanding and generation"),
             TechChoice(name="LangChain", purpose="Prompting, structured outputs and tool calling")]
    if needs_ai:
        ai_ml.append(TechChoice(name="FAISS + Sentence Transformers", purpose="Semantic search / RAG over domain data"))
    features = [f["name"] for f in analysis.get("mvp_features", [])][:5]
    return Architecture(
        overview="A React single-page app talks to a FastAPI REST backend. The backend persists data in PostgreSQL "
                 "and calls an LLM service layer for AI features. Everything is deployed as separate services on "
                 "Render/AWS with CI from GitHub.",
        frontend=[TechChoice(name="React + Vite", purpose="Fast SPA development"),
                  TechChoice(name="Tailwind CSS", purpose="Utility-first styling"),
                  TechChoice(name="Axios + React Router", purpose="API calls and client-side routing")],
        backend=[TechChoice(name="Python FastAPI", purpose="REST APIs with automatic OpenAPI docs"),
                 TechChoice(name="SQLAlchemy", purpose="ORM and data access"),
                 TechChoice(name="JWT", purpose="Stateless authentication")],
        database=[TechChoice(name="PostgreSQL", purpose="Primary relational data store")],
        ai_ml=ai_ml,
        cloud_devops=[TechChoice(name="GitHub + GitHub Actions", purpose="Version control and CI"),
                      TechChoice(name="Render / AWS", purpose="Hosting frontend and backend")],
        components=[
            Component(name="Web Client", responsibility="UI for " + ", ".join(features[:3]),
                      technologies=["React", "Tailwind"]),
            Component(name="API Server", responsibility="Business logic, auth and persistence",
                      technologies=["FastAPI", "SQLAlchemy"]),
            Component(name="AI Service", responsibility="LLM prompts, retrieval and model integration",
                      technologies=["LangChain", "Llama 3"]),
            Component(name="Database", responsibility="Users and domain records", technologies=["PostgreSQL"]),
        ],
        data_flow=["User interacts with the React client", "Client calls FastAPI endpoints with a JWT",
                   "API validates input and reads/writes PostgreSQL",
                   "AI endpoints build a prompt (plus retrieved context) and call the LLM",
                   "Structured results are stored and returned to the client"],
        api_endpoints=["POST /api/auth/register - create account", "POST /api/auth/login - get JWT",
                       *[f"/api/{re.sub(r'[^a-z]+', '-', f.lower()).strip('-')[:30]} - CRUD for {f}" for f in features[1:4]],
                       "POST /api/ai/insights - generate AI recommendations"],
    )


# ---------- Team Allocation ----------
def _track_scores(member: dict) -> dict[str, int]:
    text = _norm(" ".join(member.get("skills", [])) + " " + member.get("interests", ""))
    return {t: sum(1 for k in kws if _has(text, k)) for t, kws in TRACK_KEYWORDS.items()}


def allocate(members: list[dict]) -> TeamAllocation:
    scores = {m["member_id"]: _track_scores(m) for m in members}
    assigned: dict[int, list[str]] = {m["member_id"]: [] for m in members}
    remaining = list(members)
    # Greedy: fill each track with the best remaining member, ordered by how contested the track is.
    for track in sorted(TRACKS, key=lambda t: -max((scores[m["member_id"]][t] for m in members), default=0)):
        if not remaining:
            break
        best = max(remaining, key=lambda m: (scores[m["member_id"]][track], -sum(scores[m["member_id"]].values())))
        assigned[best["member_id"]].append(track)
        remaining.remove(best)
    # Tracks left uncovered (fewer members than tracks) go to the member with the best fit.
    covered = {t for ts in assigned.values() for t in ts}
    for track in TRACKS:
        if track not in covered and members:
            best = max(members, key=lambda m: (scores[m["member_id"]][track], -len(assigned[m["member_id"]])))
            assigned[best["member_id"]].append(track)
    # Extra members double up on their strongest track.
    for m in remaining:
        assigned[m["member_id"]].append(max(TRACKS, key=lambda t: scores[m["member_id"]][t]))

    out = []
    for m in members:
        tracks = assigned[m["member_id"]] or ["backend"]
        primary = tracks[0]
        role = " + ".join(ROLE_NAMES[t] for t in tracks)
        resp = []
        for t in tracks:
            resp += {
                "frontend": ["Build the UI screens and components", "Integrate frontend with backend APIs"],
                "backend": ["Design the database schema", "Implement REST APIs and authentication"],
                "ai": ["Design prompts and AI workflows", "Integrate the LLM / ML pipeline into the API"],
                "cloud": ["Set up the repo, environments and CI", "Deploy the app and keep the demo URL live"],
            }[t]
        matched = [k for k in TRACK_KEYWORDS[primary] if _has(_norm(" ".join(m.get("skills", []))), k)]
        rationale = (f"Skills in {', '.join(matched[:4])} match the {ROLE_NAMES[primary]} role."
                     if matched else f"Assigned {ROLE_NAMES[primary]} to balance team coverage; a great learning opportunity.")
        known = _norm(" ".join(m.get("skills", [])))
        focus = [f for t in tracks for f in LEARNING_FOCUS[t] if f.split()[0].lower() not in known][:5]
        out.append(RoleAssignment(member_id=m["member_id"], role=role, track=primary, responsibilities=resp,
                                  rationale=rationale, learning_focus=focus or LEARNING_FOCUS[primary][:3]))
    return TeamAllocation(assignments=out, collaboration_notes=[
        "Agree on API contracts (request/response JSON) on Day 1 so frontend and backend can work in parallel.",
        "Use feature branches and open small pull requests; the DevOps owner reviews merges.",
        "Hold a 10-minute stand-up at the start of each day in the group chat.",
    ])


# ---------- Task Planner ----------
_PHASES = {
    "frontend": [
        ("Set up React + Vite + Tailwind project", "Scaffold the app, routing and a shared layout.", "high"),
        ("Build authentication screens", "Login and signup pages wired to the auth API.", "high"),
        ("Build UI for {f}", "Create components and pages for this feature with mock data first.", "high"),
        ("Integrate {f} with the API", "Replace mock data with Axios calls; handle loading and error states.", "medium"),
        ("Build the dashboard view", "Summarise key data with cards and simple charts.", "medium"),
        ("Polish UI and responsiveness", "Fix layout on mobile, consistent spacing and empty states.", "low"),
    ],
    "backend": [
        ("Set up FastAPI project & database", "Create the app skeleton, SQLAlchemy models and DB connection.", "high"),
        ("Implement JWT authentication", "Register/login endpoints and a current-user dependency.", "high"),
        ("Implement API for {f}", "Models, schemas and CRUD endpoints for this feature.", "high"),
        ("Write API contract docs", "Share request/response examples with the frontend via /docs.", "medium"),
        ("Add validation & error handling", "Consistent error responses and input validation.", "medium"),
        ("Seed demo data", "Script that loads realistic data for the final demo.", "low"),
    ],
    "ai": [
        ("Prototype prompts for {f}", "Experiment in a notebook; pick the best prompt and output format.", "high"),
        ("Build the LLM service module", "Wrap the LLM client with structured (JSON) outputs and retries.", "high"),
        ("Build retrieval pipeline (RAG)", "Chunk documents, embed with Sentence Transformers, index in FAISS.", "medium"),
        ("Expose AI endpoint for {f}", "FastAPI endpoint that calls the AI service; coordinate with backend.", "high"),
        ("Evaluate and tune AI outputs", "Test on 10+ examples, tighten prompts, handle edge cases.", "medium"),
    ],
    "cloud": [
        ("Create GitHub repo & branching rules", "Monorepo layout, README, .env.example and branch strategy.", "high"),
        ("Set up CI pipeline", "GitHub Actions to lint/test frontend and backend on every PR.", "medium"),
        ("Provision database & hosting", "Create the Postgres instance and backend/frontend services on Render/AWS.", "high"),
        ("Deploy first end-to-end build", "Get a public URL running with environment variables configured.", "high"),
        ("Monitoring & demo readiness", "Health checks, logs, and a backup demo video/screenshots.", "medium"),
    ],
}


def plan(allocation: dict, analysis: dict, days: int) -> ProjectPlan:
    days = max(1, days)
    feats = [f["name"] for f in analysis.get("mvp_features", []) if "account" not in f["name"].lower()] or ["core feature"]
    milestones = [Milestone(day=1, name="Foundations ready", description="Repo, scaffolds, API contracts and auth.")]
    if days >= 3:
        milestones.append(Milestone(day=max(2, days // 2 + days % 2), name="Core MVP features working",
                                    description="Main flows work end-to-end on a dev machine."))
    milestones.append(Milestone(day=days, name="Demo-ready deployment",
                                description="Deployed, tested, polished and ready to present."))

    def milestone_for(day: int) -> str:
        return next((m.name for m in milestones if day <= m.day), milestones[-1].name)

    tasks: list[PlannedTask] = []
    for a in allocation["assignments"]:
        tracks = [t for t in TRACKS if ROLE_NAMES[t] in a["role"]] or [a["track"]]
        for t in tracks:  # spread each track over the whole hackathon independently
            templates = []
            for title, desc, prio in _PHASES[t]:
                if "{f}" in title:
                    templates += [(title.format(f=f), desc, prio) for f in feats[:2]]
                else:
                    templates.append((title, desc, prio))
            n = len(templates)
            for i, (title, desc, prio) in enumerate(templates):
                day = min(days, 1 + (i * days) // n)
                tasks.append(PlannedTask(member_id=a["member_id"], title=title, description=desc, day=day,
                                         priority=prio, milestone=milestone_for(day),
                                         depends_on=[templates[i - 1][0]] if i and prio == "high" else []))
    tasks.sort(key=lambda t: (t.member_id, t.day, {"high": 0, "medium": 1, "low": 2}[t.priority]))
    return ProjectPlan(milestones=milestones, tasks=tasks)


# ---------- Progress Monitor ----------
def progress_report(stats: dict) -> ProgressReport:
    pct, overdue, blocked = stats["completion_pct"], stats["overdue_count"], stats["blocked_count"]
    expected = stats["expected_pct"]
    health = "on_track" if pct >= expected - 10 and not blocked else ("at_risk" if pct >= expected - 30 else "off_track")
    highlights = [f"{m['name']} completed {m['done']}/{m['total']} tasks" for m in stats["members"] if m["done"]]
    blockers = [f"{t['title']} ({t['assignee']}): {t['blocker_note'] or 'no details'}" for t in stats["blocked_tasks"]]
    recs = []
    if overdue:
        recs.append(f"{overdue} task(s) are overdue. Use 'Apply reschedule' to move them to today and re-prioritise.")
    if blocked:
        recs.append("Unblock blocked tasks first; ask in the group chat with @ai for help on each blocker.")
    lagging = [m for m in stats["members"] if m["total"] and m["pct"] < expected - 20]
    for m in lagging:
        recs.append(f"{m['name']} is behind ({m['pct']}%). Consider pairing them with a teammate or cutting scope.")
    if not recs:
        recs.append("Keep the current pace. Start integration testing early to avoid last-day surprises.")
    return ProgressReport(
        summary=f"Day {stats['current_day']} of {stats['days']}: the team has completed {pct}% of tasks "
                f"(expected ~{expected}% by now). {overdue} overdue, {blocked} blocked.",
        health=health, highlights=highlights[:5] or ["Work has started on the plan."], blockers=blockers,
        recommendations=recs)


# ---------- Collaboration ----------
def summarize_discussion(messages: list[dict]) -> DiscussionSummary:
    decisions, actions, questions = [], [], []
    for m in messages:
        text = m["content"].strip()
        low = text.lower()
        if re.search(r"\b(decided|let's|lets|we will|we'll|agreed|go with|final)\b", low):
            decisions.append(f"{m['sender']}: {text[:160]}")
        elif re.search(r"\b(i'll|i will|todo|to do|assign|will do|working on)\b", low):
            actions.append(f"{m['sender']}: {text[:160]}")
        elif text.endswith("?"):
            questions.append(f"{m['sender']}: {text[:160]}")
    people = sorted({m["sender"] for m in messages})
    return DiscussionSummary(
        summary=f"{len(messages)} messages from {', '.join(people) or 'the team'}.",
        decisions=decisions[-6:], action_items=actions[-6:], open_questions=questions[-5:])
