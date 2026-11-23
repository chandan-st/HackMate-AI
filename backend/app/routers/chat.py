import asyncio
import logging
import re
from collections import defaultdict

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from ..agents import collaboration
from ..database import SessionLocal, get_db
from ..models import ChatMessage, Membership, Task, User, Workspace
from ..schemas import ChatOut
from ..security import get_current_user, require_member, user_from_token

log = logging.getLogger("hackmate.chat")
router = APIRouter(prefix="/api/workspaces/{workspace_id}/chat", tags=["chat"])
AI_MENTION = re.compile(r"(^|\s)@(ai|hackmate)\b", re.I)


class ConnectionManager:
    def __init__(self):
        self.rooms: dict[int, set[WebSocket]] = defaultdict(set)
        self.names: dict[WebSocket, str] = {}

    async def connect(self, ws_id: int, sock: WebSocket, name: str):
        self.rooms[ws_id].add(sock)
        self.names[sock] = name
        await self.broadcast(ws_id, {"type": "presence", "online": self.online(ws_id)})

    async def disconnect(self, ws_id: int, sock: WebSocket):
        self.rooms[ws_id].discard(sock)
        self.names.pop(sock, None)
        await self.broadcast(ws_id, {"type": "presence", "online": self.online(ws_id)})

    def online(self, ws_id: int) -> list[str]:
        return sorted({self.names[s] for s in self.rooms[ws_id] if s in self.names})

    async def broadcast(self, ws_id: int, payload: dict):
        for sock in list(self.rooms[ws_id]):
            try:
                await sock.send_json(payload)
            except Exception:
                self.rooms[ws_id].discard(sock)


manager = ConnectionManager()


def _out(m: ChatMessage) -> dict:
    return ChatOut.model_validate(m).model_dump(mode="json")


def _recent(db: Session, ws_id: int, limit: int = 40) -> list[dict]:
    rows = (db.query(ChatMessage).filter_by(workspace_id=ws_id).order_by(ChatMessage.id.desc()).limit(limit).all())[::-1]
    return [{"sender": r.sender_name, "content": r.content} for r in rows if r.kind == "message"]


def _ai_reply(ws_id: int, question: str, asker: str) -> dict:
    db = SessionLocal()
    try:
        ws = db.get(Workspace, ws_id)
        members = db.query(Membership).filter_by(workspace_id=ws_id).all()
        tasks = db.query(Task).filter_by(workspace_id=ws_id).all()
        text = collaboration.reply(workspace=ws, members=members, tasks=tasks, recent=_recent(db, ws_id),
                                   question=question, asker=asker)
        msg = ChatMessage(workspace_id=ws_id, sender_name="HackMate AI", content=text, is_ai=True)
        db.add(msg)
        db.commit()
        return _out(msg)
    finally:
        db.close()


@router.get("/messages", response_model=list[ChatOut])
def history(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_member(db, workspace_id, user)
    return (db.query(ChatMessage).filter_by(workspace_id=workspace_id).order_by(ChatMessage.id.desc())
            .limit(200).all())[::-1]


@router.post("/summarize", response_model=ChatOut)
async def summarize(workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_member(db, workspace_id, user)
    recent = _recent(db, workspace_id, 80)
    summary = await run_in_threadpool(collaboration.summarize, recent) if recent else None
    text = collaboration.format_summary(summary) if summary else "Nothing to summarise yet."
    msg = ChatMessage(workspace_id=workspace_id, sender_name="HackMate AI", content=text, is_ai=True, kind="summary")
    db.add(msg)
    db.commit()
    await manager.broadcast(workspace_id, {"type": "message", "message": _out(msg)})
    return msg


@router.websocket("/ws")
async def chat_socket(websocket: WebSocket, workspace_id: int, token: str = ""):
    db = SessionLocal()
    try:
        user = user_from_token(db, token)
        member = user and db.query(Membership).filter_by(workspace_id=workspace_id, user_id=user.id).first()
        if not member:
            await websocket.close(code=4401)
            return
        user_id, user_name = user.id, user.name
    finally:
        db.close()

    await websocket.accept()
    await manager.connect(workspace_id, websocket, user_name)
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "typing":
                await manager.broadcast(workspace_id, {"type": "typing", "name": user_name})
                continue
            content = str(data.get("content", "")).strip()[:4000]
            if not content:
                continue
            db = SessionLocal()
            try:
                msg = ChatMessage(workspace_id=workspace_id, user_id=user_id, sender_name=user_name, content=content)
                db.add(msg)
                db.commit()
                payload = _out(msg)
            finally:
                db.close()
            await manager.broadcast(workspace_id, {"type": "message", "message": payload})
            if AI_MENTION.search(content):
                asyncio.create_task(_answer(workspace_id, AI_MENTION.sub(" ", content).strip(), user_name))
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("chat socket error")
    finally:
        await manager.disconnect(workspace_id, websocket)


async def _answer(ws_id: int, question: str, asker: str):
    await manager.broadcast(ws_id, {"type": "ai_typing", "value": True})
    try:
        reply = await run_in_threadpool(_ai_reply, ws_id, question or "Any suggestions for the team right now?", asker)
        await manager.broadcast(ws_id, {"type": "message", "message": reply})
    except Exception:
        log.exception("AI reply failed")
    finally:
        await manager.broadcast(ws_id, {"type": "ai_typing", "value": False})
