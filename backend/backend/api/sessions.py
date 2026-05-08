from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import FocusMode, Session
from backend.schemas import SessionCreate, SessionOut


router = APIRouter(prefix="/sessions", tags=["sessions"])


def _to_out(s: Session) -> SessionOut:
    return SessionOut(
        id=s.id,
        started_at=s.started_at,
        ended_at=s.ended_at,
        focus_mode_id=s.focus_mode_id,
        is_active=s.is_active,
        focus_score=float(s.focus_score),
    )


@router.get("/active", response_model=SessionOut | None)
def get_active_session(db: Session = Depends(get_db)) -> SessionOut | None:
    res = db.execute(select(Session).where(Session.is_active == True).order_by(desc(Session.started_at)))  # noqa: E712
    s = res.scalars().first()
    return _to_out(s) if s else None


@router.get("", response_model=list[SessionOut])
def list_sessions(limit: int = 50, db: Session = Depends(get_db)) -> list[SessionOut]:
    limit = max(1, min(200, int(limit)))
    res = db.execute(select(Session).order_by(desc(Session.started_at)).limit(limit))
    return [_to_out(s) for s in res.scalars().all()]


@router.post("/start", response_model=SessionOut)
def start_session(payload: SessionCreate, db: Session = Depends(get_db)) -> SessionOut:
    mode = db.get(FocusMode, payload.focus_mode_id)
    if not mode:
        raise HTTPException(status_code=404, detail="focus mode not found")

    # end any existing active session
    res = db.execute(select(Session).where(Session.is_active == True))  # noqa: E712
    for s in res.scalars().all():
        s.is_active = False
        s.ended_at = datetime.utcnow()
    db.flush()

    s = Session(focus_mode_id=payload.focus_mode_id, is_active=True, focus_score=100.0)
    db.add(s)
    db.commit()
    db.refresh(s)
    return _to_out(s)


@router.post("/{session_id}/end", response_model=SessionOut)
def end_session(session_id: int, db: Session = Depends(get_db)) -> SessionOut:
    s = db.get(Session, session_id)
    if not s:
        raise HTTPException(status_code=404, detail="session not found")
    if s.is_active:
        s.is_active = False
        s.ended_at = datetime.utcnow()
        db.commit()
        db.refresh(s)
    return _to_out(s)

