from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from ..agents import tutor as tutor_agent
from ..database import get_db
from ..models import Document, Task, TutorMessage, User
from ..rag import store
from ..schemas import DocumentOut, TutorIn, TutorOut
from ..security import get_current_user, require_member

router = APIRouter(prefix="/api/workspaces/{workspace_id}", tags=["tutor"])

TRACKS = {"frontend", "backend", "ai", "cloud", "general"}
MAX_UPLOAD = 15 * 1024 * 1024


@router.get("/tutor/messages", response_model=list[TutorOut])
def tutor_history(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_member(db, workspace_id, user)
    return db.query(TutorMessage).filter_by(workspace_id=workspace_id, user_id=user.id).order_by(TutorMessage.id).all()


@router.post("/tutor/messages", response_model=list[TutorOut])
def ask_tutor(workspace_id: int, body: TutorIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws, m = require_member(db, workspace_id, user)
    history = (db.query(TutorMessage).filter_by(workspace_id=workspace_id, user_id=user.id)
               .order_by(TutorMessage.id.desc()).limit(10).all()[::-1])
    tasks = db.query(Task).filter_by(workspace_id=workspace_id, assignee_id=user.id).order_by(Task.day).all()
    content, sources = tutor_agent.answer(workspace=ws, membership=m, user_name=user.name, tasks=tasks,
                                          history=history, question=body.content)
    q = TutorMessage(workspace_id=workspace_id, user_id=user.id, role="user", content=body.content)
    a = TutorMessage(workspace_id=workspace_id, user_id=user.id, role="assistant", content=content, sources=sources)
    db.add_all([q, a])
    db.commit()
    return [q, a]


@router.delete("/tutor/messages")
def reset_tutor(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_member(db, workspace_id, user)
    db.query(TutorMessage).filter_by(workspace_id=workspace_id, user_id=user.id).delete()
    db.commit()
    return {"ok": True}


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_member(db, workspace_id, user)
    return db.query(Document).filter_by(workspace_id=workspace_id).order_by(Document.id.desc()).all()


@router.post("/documents", response_model=DocumentOut)
async def upload_document(workspace_id: int, file: UploadFile = File(...), track: str = Form("general"),
                          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_member(db, workspace_id, user)
    if track not in TRACKS:
        raise HTTPException(400, f"track must be one of {sorted(TRACKS)}")
    name = file.filename or "document.txt"
    if not name.lower().endswith((".pdf", ".txt", ".md", ".markdown", ".rst")):
        raise HTTPException(400, "Supported formats: PDF, TXT, MD")
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File too large (max 15 MB)")
    doc = Document(workspace_id=workspace_id, uploaded_by=user.id, filename=name, track=track)
    db.add(doc)
    db.flush()
    try:
        doc.chunk_count = await run_in_threadpool(store.ingest_document, workspace_id, doc.id, name, data, track)
    except Exception as exc:
        db.rollback()
        raise HTTPException(400, f"Could not process document: {exc}") from exc
    if doc.chunk_count == 0:
        db.rollback()
        raise HTTPException(400, "No text could be extracted from this document")
    db.commit()
    return doc
