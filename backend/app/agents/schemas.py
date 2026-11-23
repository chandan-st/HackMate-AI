"""Structured outputs produced by the HackMate agents."""
from typing import Literal

from pydantic import BaseModel, Field

Track = Literal["frontend", "backend", "ai", "cloud"]


class Feature(BaseModel):
    name: str
    description: str
    priority: Literal["must", "should", "could"] = "must"


class ProblemAnalysis(BaseModel):
    title: str = Field(description="Short catchy project name")
    domain: str
    summary: str = Field(description="2-3 sentence plain-English summary of what to build")
    objectives: list[str] = Field(default_factory=list)
    target_users: list[str] = Field(default_factory=list)
    functional_requirements: list[str] = Field(default_factory=list)
    non_functional_requirements: list[str] = Field(default_factory=list)
    mvp_features: list[Feature] = Field(default_factory=list)
    stretch_features: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class TechChoice(BaseModel):
    name: str
    purpose: str


class Component(BaseModel):
    name: str
    responsibility: str
    technologies: list[str] = Field(default_factory=list)


class Architecture(BaseModel):
    overview: str
    frontend: list[TechChoice] = Field(default_factory=list)
    backend: list[TechChoice] = Field(default_factory=list)
    database: list[TechChoice] = Field(default_factory=list)
    ai_ml: list[TechChoice] = Field(default_factory=list)
    cloud_devops: list[TechChoice] = Field(default_factory=list)
    components: list[Component] = Field(default_factory=list)
    data_flow: list[str] = Field(default_factory=list, description="Ordered steps of how data moves through the system")
    api_endpoints: list[str] = Field(default_factory=list, description="e.g. 'POST /api/reports - create a report'")


class RoleAssignment(BaseModel):
    member_id: int
    role: str
    track: Track
    responsibilities: list[str] = Field(default_factory=list)
    rationale: str = ""
    learning_focus: list[str] = Field(default_factory=list, description="Technologies this member must learn")


class TeamAllocation(BaseModel):
    assignments: list[RoleAssignment]
    collaboration_notes: list[str] = Field(default_factory=list)


class PlannedTask(BaseModel):
    member_id: int
    title: str
    description: str = ""
    day: int
    priority: Literal["high", "medium", "low"] = "medium"
    milestone: str = ""
    depends_on: list[str] = Field(default_factory=list, description="Titles of tasks this depends on")


class Milestone(BaseModel):
    day: int
    name: str
    description: str = ""


class ProjectPlan(BaseModel):
    milestones: list[Milestone] = Field(default_factory=list)
    tasks: list[PlannedTask] = Field(default_factory=list)


class ProgressReport(BaseModel):
    summary: str
    health: Literal["on_track", "at_risk", "off_track"]
    highlights: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class DiscussionSummary(BaseModel):
    summary: str
    decisions: list[str] = Field(default_factory=list)
    action_items: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
