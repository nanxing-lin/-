from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


ProjectStatus = Literal["draft", "uploaded", "analyzing", "completed", "failed"]
JobStatus = Literal["queued", "running", "completed", "failed"]
BudgetLevel = Literal["low", "medium", "high"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProjectCreate(BaseModel):
    title: str = Field(default="未命名短片", min_length=1, max_length=120)
    genre: str = Field(default="剧情", max_length=40)
    format: str = Field(default="短片", max_length=40)
    target_duration_min: int = Field(default=12, ge=1, le=240)
    budget_level: BudgetLevel = "low"


class Project(ProjectCreate):
    id: str
    status: ProjectStatus = "draft"
    script_filename: str | None = None
    char_count: int = 0
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Scene(BaseModel):
    id: str
    project_id: str
    scene_no: int
    heading: str
    location: str
    interior_exterior: str
    day_night: str
    characters: list[str] = Field(default_factory=list)
    props: list[str] = Field(default_factory=list)
    summary: str
    source_start: int = 0
    source_end: int = 0
    confidence: float = Field(default=0.8, ge=0, le=1)


class SceneUpdate(BaseModel):
    heading: str | None = Field(default=None, max_length=160)
    location: str | None = Field(default=None, max_length=120)
    interior_exterior: str | None = Field(default=None, max_length=20)
    day_night: str | None = Field(default=None, max_length=20)
    characters: list[str] | None = None
    props: list[str] | None = None
    summary: str | None = Field(default=None, max_length=500)


class CharacterProfile(BaseModel):
    id: str
    project_id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    description: str = ""
    scene_nos: list[int] = Field(default_factory=list)
    continuity_notes: list[str] = Field(default_factory=list)


class ContinuityIssue(BaseModel):
    id: str
    project_id: str
    severity: Literal["low", "medium", "high"]
    category: str
    scene_nos: list[int] = Field(default_factory=list)
    description: str
    suggestion: str


class Shot(BaseModel):
    id: str
    project_id: str
    scene_id: str
    scene_no: int
    shot_no: int
    shot_size: str
    camera_angle: str
    description: str
    dialogue: str = ""
    sound: str = ""
    estimated_duration_sec: int = 4
    status: Literal["draft", "approved"] = "draft"


class ScheduleItem(BaseModel):
    day: int
    scene_nos: list[int] = Field(default_factory=list)
    location: str
    estimated_hours: float
    notes: str = ""


class BudgetEstimate(BaseModel):
    currency: str = "CNY"
    min_amount: int
    max_amount: int
    assumptions: list[str] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    confidence: str = "low"


class AnalysisBundle(BaseModel):
    scenes: list[Scene] = Field(default_factory=list)
    characters: list[CharacterProfile] = Field(default_factory=list)
    continuity_issues: list[ContinuityIssue] = Field(default_factory=list)
    shots: list[Shot] = Field(default_factory=list)
    schedule: list[ScheduleItem] = Field(default_factory=list)
    budget: BudgetEstimate | None = None


class ProjectDetail(BaseModel):
    project: Project
    scenes: list[Scene] = Field(default_factory=list)
    characters: list[CharacterProfile] = Field(default_factory=list)
    continuity_issues: list[ContinuityIssue] = Field(default_factory=list)
    shots: list[Shot] = Field(default_factory=list)
    schedule: list[ScheduleItem] = Field(default_factory=list)
    budget: BudgetEstimate | None = None


class Job(BaseModel):
    id: str
    project_id: str
    status: JobStatus = "queued"
    current_node: str = "queued"
    progress: float = Field(default=0, ge=0, le=1)
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ErrorDetail(BaseModel):
    code: str
    message: str
