"""API request/response models."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=6, max_length=200)


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(ORM):
    id: int
    name: str
    email: str


class TokenOut(BaseModel):
    token: str
    user: UserOut


class WorkspaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    problem_statement: str = ""
    hackathon_days: int = Field(default=3, ge=1, le=14)
    start_date: date | None = None


class WorkspaceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    problem_statement: str | None = None
    hackathon_days: int | None = Field(default=None, ge=1, le=14)
    start_date: date | None = None


class JoinIn(BaseModel):
    invite_code: str


class ProfileIn(BaseModel):
    skills: list[str] = Field(default_factory=list)
    experience: Literal["beginner", "intermediate", "advanced"] = "beginner"
    interests: str = ""


class MemberOut(ORM):
    id: int
    user_id: int
    name: str
    email: str
    skills: list[str]
    experience: str
    interests: str
    role: str | None
    track: str | None
    responsibilities: list[str]
    learning_focus: list[str]
    rationale: str


class WorkspaceSummary(ORM):
    id: int
    name: str
    hackathon_days: int
    start_date: date
    owner_id: int
    has_plan: bool
    member_count: int
    my_role: str | None


class WorkspaceOut(ORM):
    id: int
    name: str
    problem_statement: str
    hackathon_days: int
    start_date: date
    owner_id: int
    invite_code: str
    blueprint: dict | None
    current_day: int
    members: list[MemberOut]
    llm_enabled: bool


class TaskOut(ORM):
    id: int
    workspace_id: int
    assignee_id: int | None
    assignee_name: str | None
    title: str
    description: str
    day: int
    due_date: date
    priority: str
    status: str
    milestone: str
    depends_on: list[int]
    blocker_note: str
    completed_at: datetime | None


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str = ""
    assignee_id: int | None = None
    day: int = Field(default=1, ge=1)
    priority: Literal["high", "medium", "low"] = "medium"
    milestone: str = ""


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = None
    assignee_id: int | None = None
    day: int | None = Field(default=None, ge=1)
    priority: Literal["high", "medium", "low"] | None = None
    status: Literal["todo", "in_progress", "done", "blocked"] | None = None
    blocker_note: str | None = None


class ChatOut(ORM):
    id: int
    user_id: int | None
    sender_name: str
    content: str
    is_ai: bool
    kind: str
    created_at: datetime


class TutorIn(BaseModel):
    content: str = Field(min_length=1, max_length=8000)


class TutorOut(ORM):
    id: int
    role: str
    content: str
    sources: list
    created_at: datetime


class DocumentOut(ORM):
    id: int
    filename: str
    track: str
    chunk_count: int
    created_at: datetime
