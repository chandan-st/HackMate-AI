"""LangGraph pipeline: Problem Analyzer -> Technical Architect -> Team Allocation -> Task Planning.

Every node writes its output into shared state, so downstream agents see everything upstream
agents decided (the "shared project context").
"""
import json
import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .. import llm
from . import heuristics
from .schemas import Architecture, ProblemAnalysis, ProjectPlan, TeamAllocation

log = logging.getLogger("hackmate.planning")


class PlanState(TypedDict, total=False):
    problem: str
    days: int
    members: list[dict]  # {member_id, name, skills, experience, interests}
    analysis: dict
    architecture: dict
    allocation: dict
    plan: dict
    modes: dict  # node -> "llm" | "offline"


def _run(state: PlanState, node: str, llm_call, fallback) -> tuple[dict, dict]:
    modes = dict(state.get("modes", {}))
    try:
        result = llm_call()
        modes[node] = "llm"
    except Exception as exc:
        if not isinstance(exc, llm.LLMUnavailable):
            log.exception("%s agent failed, using offline fallback", node)
        result = fallback()
        modes[node] = "offline"
    return result.model_dump(), modes


def _j(obj) -> str:
    return json.dumps(obj, indent=1)


# ---------- Agent 1: Problem Analyzer ----------
ANALYZER_SYS = """You are the Problem Analyzer agent of HackMate AI, an expert hackathon mentor.
Read the hackathon problem statement and turn it into precise technical requirements.
Be concrete and realistic for a student team working for a few days. The MVP must be achievable:
3-6 'must' features, everything else 'should'/'could' or stretch."""


def analyze_node(state: PlanState) -> PlanState:
    user = f"Hackathon duration: {state['days']} day(s). Team size: {len(state['members'])}.\n\nProblem statement:\n{state['problem']}"
    out, modes = _run(state, "analyzer",
                      lambda: llm.structured(ProblemAnalysis, ANALYZER_SYS, user),
                      lambda: heuristics.analyze(state["problem"]))
    return {"analysis": out, "modes": modes}


# ---------- Agent 2: Technical Architect ----------
ARCHITECT_SYS = """You are the Technical Architect agent of HackMate AI.
Given the analysed requirements and the team's skills, recommend a pragmatic technology stack and
system architecture a student team can ship during a hackathon. Prefer technologies the team already knows;
default to React + Vite + Tailwind, FastAPI, PostgreSQL, hosted Llama 3 / LangChain and Render/AWS when sensible.
List the key REST API endpoints and the data flow."""


def architect_node(state: PlanState) -> PlanState:
    skills = [{"name": m["name"], "skills": m["skills"]} for m in state["members"]]
    user = f"Requirements:\n{_j(state['analysis'])}\n\nTeam skills:\n{_j(skills)}"
    out, modes = _run(state, "architect",
                      lambda: llm.structured(Architecture, ARCHITECT_SYS, user),
                      lambda: heuristics.architect(state["analysis"]))
    return {"architecture": out, "modes": modes}


# ---------- Agent 3: Team Allocation ----------
ALLOCATOR_SYS = """You are the Team Allocation agent of HackMate AI.
Assign every team member exactly one role (use member_id exactly as given). Roles cover four tracks:
frontend (Frontend Developer), backend (Backend Developer), ai (AI/ML Engineer), cloud (Cloud & DevOps Engineer).
Match skills, experience and interests, but make sure all four tracks are covered: with fewer than four members,
combine tracks in one role (e.g. "Backend Developer + Cloud & DevOps Engineer", track = primary one);
with more members, split the heaviest tracks. Balance workload and respect dependencies.
For each member list 3-5 concrete responsibilities for THIS project, a short rationale, and learning_focus:
the specific technologies from the chosen stack they still need to learn."""


def _fix_allocation(alloc: dict, members: list[dict]) -> dict:
    ids = {m["member_id"] for m in members}
    seen, kept = set(), []
    for a in alloc.get("assignments", []):
        if a["member_id"] in ids and a["member_id"] not in seen:
            seen.add(a["member_id"])
            kept.append(a)
    missing = [m for m in members if m["member_id"] not in seen]
    if missing:
        fb = heuristics.allocate(members).model_dump()["assignments"]
        kept += [a for a in fb if a["member_id"] in {m["member_id"] for m in missing}]
    alloc["assignments"] = kept
    return alloc


def allocate_node(state: PlanState) -> PlanState:
    user = (f"Project: {state['analysis'].get('title')} - {state['analysis'].get('summary')}\n\n"
            f"Chosen stack:\n{_j({k: state['architecture'].get(k) for k in ['frontend', 'backend', 'database', 'ai_ml', 'cloud_devops']})}\n\n"
            f"Team members:\n{_j(state['members'])}")
    out, modes = _run(state, "allocator",
                      lambda: llm.structured(TeamAllocation, ALLOCATOR_SYS, user),
                      lambda: heuristics.allocate(state["members"]))
    return {"allocation": _fix_allocation(out, state["members"]), "modes": modes}


# ---------- Agent 4: Task Planning ----------
PLANNER_SYS = """You are the Task Planning agent of HackMate AI.
Create a day-by-day plan for every member. Break responsibilities into small, actionable tasks (2-4 per member per day,
each completable in 1-4 hours). Day numbers run from 1 to the hackathon length. Order tasks by dependency:
setup and API contracts first, integration in the middle, testing/deployment/demo prep on the last day.
Use member_id exactly as given. Define 2-4 milestones and tag each task with the milestone it contributes to.
depends_on lists titles of earlier tasks that must finish first."""


def _fix_plan(plan: dict, state: PlanState) -> dict:
    ids = {m["member_id"] for m in state["members"]}
    days = state["days"]
    tasks = []
    for t in plan.get("tasks", []):
        if t["member_id"] in ids:
            t["day"] = min(max(1, int(t["day"])), days)
            tasks.append(t)
    covered = {t["member_id"] for t in tasks}
    if covered != ids:
        fb = heuristics.plan(state["allocation"], state["analysis"], days).model_dump()
        tasks += [t for t in fb["tasks"] if t["member_id"] not in covered]
        plan["milestones"] = plan.get("milestones") or fb["milestones"]
    plan["tasks"] = tasks
    for m in plan.get("milestones", []):
        m["day"] = min(max(1, int(m["day"])), days)
    return plan


def plan_node(state: PlanState) -> PlanState:
    features = [f"{f['name']} ({f['priority']})" for f in state["analysis"].get("mvp_features", [])]
    user = (f"Hackathon length: {state['days']} day(s)\nMVP features: {features}\n\n"
            f"Architecture components: {_j(state['architecture'].get('components', []))}\n\n"
            f"Role assignments:\n{_j(state['allocation']['assignments'])}\n\n"
            f"Members:\n{_j([{'member_id': m['member_id'], 'name': m['name'], 'experience': m['experience']} for m in state['members']])}")
    out, modes = _run(state, "planner",
                      lambda: llm.structured(ProjectPlan, PLANNER_SYS, user),
                      lambda: heuristics.plan(state["allocation"], state["analysis"], state["days"]))
    return {"plan": _fix_plan(out, state), "modes": modes}


def _build_graph():
    g = StateGraph(PlanState)
    g.add_node("problem_analyzer", analyze_node)
    g.add_node("technical_architect", architect_node)
    g.add_node("team_allocator", allocate_node)
    g.add_node("task_planner", plan_node)
    g.add_edge(START, "problem_analyzer")
    g.add_edge("problem_analyzer", "technical_architect")
    g.add_edge("technical_architect", "team_allocator")
    g.add_edge("team_allocator", "task_planner")
    g.add_edge("task_planner", END)
    return g.compile()


planning_graph = _build_graph()


def run_planning_pipeline(problem: str, days: int, members: list[dict]) -> PlanState:
    return planning_graph.invoke({"problem": problem, "days": days, "members": members, "modes": {}})
