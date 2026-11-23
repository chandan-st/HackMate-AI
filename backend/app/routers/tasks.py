from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agents import progress as progress_agent
from ..database import get_db
from ..models import Membership, Task, User, Workspace, utcnow
from ..schemas import TaskCreate, TaskOut, TaskUpdate
from ..security import get_current_user, require_member, require_owner

router = APIRouter(prefix="/api", tags=["tasks"])


def task_out(t: Task, ws: Workspace) -> TaskOut:
    return TaskOut(id=t.id, workspace_id=t.workspace_id, assignee_id=t.assignee_id,
                   assignee_name=t.assignee.name if t.assignee else None, title=t.title, description=t.description,
                   day=t.day, due_date=ws.start_date + timedelta(days=t.day - 1), priority=t.priority,
                   status=t.status, milestone=t.milestone, depends_on=t.depends_on or [],
                   blocker_note=t.blocker_note, completed_at=t.completed_at)


def _ws_tasks(db: Session, ws_id: int) -> list[Task]:
    return db.query(Task).filter_by(workspace_id=ws_id).order_by(Task.day, Task.id).all()


@router.get("/workspaces/{workspace_id}/tasks", response_model=list[TaskOut])
def list_tasks(workspace_id: int, mine: bool = False, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    ws, _ = require_member(db, workspace_id, user)
    tasks = _ws_tasks(db, workspace_id)
    if mine:
        tasks = [t for t in tasks if t.assignee_id == user.id]
    return [task_out(t, ws) for t in tasks]


def _check_assignee(db: Session, ws_id: int, assignee_id: int | None):
    if assignee_id is not None and not db.query(Membership).filter_by(workspace_id=ws_id, user_id=assignee_id).first():
        raise HTTPException(400, "Assignee is not a member of this workspace")


@router.post("/workspaces/{workspace_id}/tasks", response_model=TaskOut)
def create_task(workspace_id: int, body: TaskCreate, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    ws, _ = require_member(db, workspace_id, user)
    _check_assignee(db, workspace_id, body.assignee_id)
    t = Task(workspace_id=workspace_id, **body.model_dump())
    t.day = min(t.day, ws.hackathon_days)
    if t.assignee_id is None:
        t.assignee_id = user.id
    db.add(t)
    db.commit()
    db.refresh(t)
    return task_out(t, ws)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: int, body: TaskUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(404, "Task not found")
    ws, _ = require_member(db, t.workspace_id, user)
    data = body.model_dump(exclude_unset=True)
    if "assignee_id" in data:
        _check_assignee(db, ws.id, data["assignee_id"])
    if "day" in data and data["day"] is not None:
        data["day"] = min(data["day"], ws.hackathon_days)
    for k, v in data.items():
        if v is not None or k == "assignee_id":
            setattr(t, k, v)
    if "status" in data:
        t.completed_at = utcnow() if t.status == "done" else None
        if t.status != "blocked" and "blocker_note" not in data:
            t.blocker_note = ""
    db.commit()
    db.refresh(t)
    return task_out(t, ws)


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(404, "Task not found")
    require_member(db, t.workspace_id, user)
    db.delete(t)
    db.commit()
    return {"ok": True}


# ---------- Progress monitoring ----------
@router.get("/workspaces/{workspace_id}/progress")
def get_progress(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws, _ = require_member(db, workspace_id, user)
    stats = progress_agent.compute_stats(ws, ws.members, _ws_tasks(db, workspace_id))
    return {"stats": stats, "report": ws.progress_report}


@router.post("/workspaces/{workspace_id}/progress/analyze")
def analyze_progress(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws, _ = require_member(db, workspace_id, user)
    stats = progress_agent.compute_stats(ws, ws.members, _ws_tasks(db, workspace_id))
    report, mode = progress_agent.analyze(ws, stats)
    ws.progress_report = {**report.model_dump(), "mode": mode, "generated_at": utcnow().isoformat()}
    db.commit()
    return {"stats": stats, "report": ws.progress_report}


@router.post("/workspaces/{workspace_id}/progress/reschedule")
def reschedule(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws, _ = require_owner(db, workspace_id, user)
    changes = progress_agent.reschedule(ws, _ws_tasks(db, workspace_id))
    db.commit()
    return {"changes": changes}
