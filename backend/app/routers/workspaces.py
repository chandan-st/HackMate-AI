from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agents.planning import run_planning_pipeline
from ..agents.progress import current_day
from ..config import settings
from ..database import get_db
from ..models import Membership, Task, User, Workspace
from ..schemas import (
    JoinIn,
    MemberOut,
    ProfileIn,
    WorkspaceIn,
    WorkspaceOut,
    WorkspaceSummary,
    WorkspaceUpdate,
)
from ..security import get_current_user, require_member, require_owner

router = APIRouter(prefix="/api/workspaces", tags=["workspaces"])


def member_out(m: Membership) -> MemberOut:
    return MemberOut(id=m.id, user_id=m.user_id, name=m.user.name, email=m.user.email, skills=m.skills or [],
                     experience=m.experience, interests=m.interests, role=m.role, track=m.track,
                     responsibilities=m.responsibilities or [], learning_focus=m.learning_focus or [],
                     rationale=m.rationale)


def workspace_out(ws: Workspace) -> WorkspaceOut:
    return WorkspaceOut(id=ws.id, name=ws.name, problem_statement=ws.problem_statement,
                        hackathon_days=ws.hackathon_days, start_date=ws.start_date, owner_id=ws.owner_id,
                        invite_code=ws.invite_code, blueprint=ws.blueprint, current_day=current_day(ws),
                        members=[member_out(m) for m in ws.members], llm_enabled=settings.llm_enabled)


@router.get("", response_model=list[WorkspaceSummary])
def list_workspaces(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Membership).filter_by(user_id=user.id).all()
    return [WorkspaceSummary(id=m.workspace.id, name=m.workspace.name, hackathon_days=m.workspace.hackathon_days,
                             start_date=m.workspace.start_date, owner_id=m.workspace.owner_id,
                             has_plan=bool(m.workspace.blueprint), member_count=len(m.workspace.members),
                             my_role=m.role) for m in rows]


@router.post("", response_model=WorkspaceOut)
def create_workspace(body: WorkspaceIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws = Workspace(name=body.name, problem_statement=body.problem_statement, hackathon_days=body.hackathon_days,
                   owner_id=user.id)
    if body.start_date:
        ws.start_date = body.start_date
    ws.members.append(Membership(user_id=user.id))
    db.add(ws)
    db.commit()
    db.refresh(ws)
    return workspace_out(ws)


@router.post("/join", response_model=WorkspaceOut)
def join_workspace(body: JoinIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws = db.query(Workspace).filter_by(invite_code=body.invite_code.strip().upper()).first()
    if not ws:
        raise HTTPException(404, "Invalid invite code")
    if not any(m.user_id == user.id for m in ws.members):
        ws.members.append(Membership(user_id=user.id))
        db.commit()
        db.refresh(ws)
    return workspace_out(ws)


@router.get("/{workspace_id}", response_model=WorkspaceOut)
def get_workspace(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws, _ = require_member(db, workspace_id, user)
    return workspace_out(ws)


@router.patch("/{workspace_id}", response_model=WorkspaceOut)
def update_workspace(workspace_id: int, body: WorkspaceUpdate, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    ws, _ = require_owner(db, workspace_id, user)
    for k, v in body.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(ws, k, v)
    db.commit()
    return workspace_out(ws)


@router.delete("/{workspace_id}")
def delete_workspace(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws, _ = require_owner(db, workspace_id, user)
    db.delete(ws)
    db.commit()
    return {"ok": True}


@router.put("/{workspace_id}/profile", response_model=MemberOut)
def update_profile(workspace_id: int, body: ProfileIn, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    _, m = require_member(db, workspace_id, user)
    m.skills = [s.strip() for s in body.skills if s.strip()]
    m.experience = body.experience
    m.interests = body.interests
    db.commit()
    return member_out(m)


@router.delete("/{workspace_id}/members/{member_user_id}")
def remove_member(workspace_id: int, member_user_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    ws, me = require_member(db, workspace_id, user)
    if member_user_id != user.id and ws.owner_id != user.id:
        raise HTTPException(403, "Only the owner can remove other members")
    if member_user_id == ws.owner_id:
        raise HTTPException(400, "The owner cannot leave; delete the workspace instead")
    m = db.query(Membership).filter_by(workspace_id=workspace_id, user_id=member_user_id).first()
    if not m:
        raise HTTPException(404, "Member not found")
    db.query(Task).filter_by(workspace_id=workspace_id, assignee_id=member_user_id).update({"assignee_id": None})
    db.delete(m)
    db.commit()
    return {"ok": True}


@router.post("/{workspace_id}/generate", response_model=WorkspaceOut)
def generate_plan(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Run the multi-agent planning pipeline and persist blueprint, roles and tasks.
    Replaces any existing AI-generated plan."""
    ws, _ = require_owner(db, workspace_id, user)
    if len(ws.problem_statement.strip()) < 20:
        raise HTTPException(400, "Add a problem statement (at least 20 characters) first")
    members = [{"member_id": m.user_id, "name": m.user.name, "skills": m.skills or [],
                "experience": m.experience, "interests": m.interests} for m in ws.members]

    state = run_planning_pipeline(ws.problem_statement, ws.hackathon_days, members)

    alloc = {a["member_id"]: a for a in state["allocation"]["assignments"]}
    for m in ws.members:
        a = alloc.get(m.user_id)
        if a:
            m.role, m.track = a["role"], a["track"]
            m.responsibilities, m.learning_focus, m.rationale = a["responsibilities"], a["learning_focus"], a["rationale"]

    db.query(Task).filter_by(workspace_id=ws.id).delete()
    created: dict[str, Task] = {}
    planned = state["plan"]["tasks"]
    for t in planned:
        task = Task(workspace_id=ws.id, assignee_id=t["member_id"], title=t["title"][:300],
                    description=t.get("description", ""), day=t["day"], priority=t.get("priority", "medium"),
                    milestone=t.get("milestone", ""))
        db.add(task)
        created.setdefault(t["title"].strip().lower(), task)
    db.flush()
    for t, task in zip(planned, [created.get(p["title"].strip().lower()) for p in planned]):
        if task is None:
            continue
        deps = [created[d.strip().lower()].id for d in t.get("depends_on", []) if d.strip().lower() in created]
        task.depends_on = [d for d in deps if d != task.id]

    ws.blueprint = {
        "analysis": state["analysis"], "architecture": state["architecture"],
        "collaboration_notes": state["allocation"].get("collaboration_notes", []),
        "milestones": state["plan"].get("milestones", []), "modes": state.get("modes", {}),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    ws.progress_report = None
    db.commit()
    db.refresh(ws)
    return workspace_out(ws)
