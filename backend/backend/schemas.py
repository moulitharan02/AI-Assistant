from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


SourceType = Literal["tracker", "browser", "manual"]
ActivityLabel = Literal["productive", "neutral", "distracting"]


class FocusModeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=64)
    description: str = ""
    allowed_apps: list[str] = []
    allowed_websites: list[str] = []
    productive_keywords: list[str] = []
    distraction_keywords: list[str] = []


class FocusModeOut(BaseModel):
    id: int
    name: str
    description: str
    allowed_apps: list[str]
    allowed_websites: list[str]
    productive_keywords: list[str]
    distraction_keywords: list[str]


class SessionCreate(BaseModel):
    focus_mode_id: int


class SessionOut(BaseModel):
    id: int
    started_at: datetime
    ended_at: datetime | None
    focus_mode_id: int
    is_active: bool
    focus_score: float


class ActivityIn(BaseModel):
    source: SourceType
    ts: datetime | None = None

    app_name: str = ""
    window_title: str = ""

    url: str = ""
    domain: str = ""
    tab_title: str = ""

    idle_seconds: int = 0
    switch_count_5m: int = 0


class ActivityOut(BaseModel):
    id: int
    ts: datetime
    session_id: int | None
    source: SourceType

    app_name: str
    window_title: str
    url: str
    domain: str
    tab_title: str
    idle_seconds: int
    switch_count_5m: int

    rule_score: float
    ai_score: float
    final_score: float
    label: ActivityLabel
    rationale: str


class ClassifyRequest(BaseModel):
    focus_mode_id: int
    app_name: str = ""
    window_title: str = ""
    url: str = ""
    tab_title: str = ""
    search_query: str = ""
    idle_seconds: int = 0
    switch_count_5m: int = 0


class ClassifyResponse(BaseModel):
    label: ActivityLabel
    ai_score: float
    rationale: str


class RealtimeEvent(BaseModel):
    type: Literal["activity_ingested", "nudge"]
    ts: datetime
    payload: dict

