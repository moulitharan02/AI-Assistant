from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SourceType(str, enum.Enum):
    tracker = "tracker"
    browser = "browser"
    manual = "manual"


class ActivityLabel(str, enum.Enum):
    productive = "productive"
    neutral = "neutral"
    distracting = "distracting"


class FocusMode(Base):
    __tablename__ = "focus_modes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(256), default="")

    allowed_apps_csv: Mapped[str] = mapped_column(Text, default="")
    allowed_websites_csv: Mapped[str] = mapped_column(Text, default="")
    productive_keywords_csv: Mapped[str] = mapped_column(Text, default="")
    distraction_keywords_csv: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None, index=True)

    focus_mode_id: Mapped[int] = mapped_column(ForeignKey("focus_modes.id"), index=True)
    focus_mode = relationship("FocusMode")

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    # rolling focus score computed from events (0-100)
    focus_score: Mapped[float] = mapped_column(Float, default=100.0)


class ActivityEvent(Base):
    __tablename__ = "activity_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)

    session_id: Mapped[int | None] = mapped_column(ForeignKey("sessions.id"), index=True, default=None)
    session = relationship("Session")

    source: Mapped[SourceType] = mapped_column(Enum(SourceType), index=True)

    app_name: Mapped[str] = mapped_column(String(128), default="", index=True)
    window_title: Mapped[str] = mapped_column(Text, default="")

    url: Mapped[str] = mapped_column(Text, default="", index=True)
    domain: Mapped[str] = mapped_column(String(256), default="", index=True)
    tab_title: Mapped[str] = mapped_column(Text, default="")

    idle_seconds: Mapped[int] = mapped_column(Integer, default=0)
    switch_count_5m: Mapped[int] = mapped_column(Integer, default=0)

    rule_score: Mapped[float] = mapped_column(Float, default=0.0)
    ai_score: Mapped[float] = mapped_column(Float, default=0.0)
    final_score: Mapped[float] = mapped_column(Float, default=0.0)

    label: Mapped[ActivityLabel] = mapped_column(Enum(ActivityLabel), default=ActivityLabel.neutral, index=True)
    rationale: Mapped[str] = mapped_column(Text, default="")


Index("ix_activity_events_session_ts", ActivityEvent.session_id, ActivityEvent.ts)


class MemoryObservation(Base):
    __tablename__ = "memory_observations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)

    label: Mapped[str] = mapped_column(String(16), default="neutral", index=True)
    mode_name: Mapped[str] = mapped_column(String(64), default="", index=True)

    text: Mapped[str] = mapped_column(Text, default="")
    embedding_json: Mapped[str] = mapped_column(Text, default="")  # JSON array of floats


Index("ix_memory_obs_mode_ts", MemoryObservation.mode_name, MemoryObservation.ts)

