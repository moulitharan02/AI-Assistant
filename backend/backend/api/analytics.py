from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import ActivityEvent, Session


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
def summary(days: int = 7, db: Session = Depends(get_db)):
    days = max(1, min(60, int(days)))
    since = datetime.utcnow() - timedelta(days=days)

    # daily avg session focus score
    res = db.execute(
        select(
            func.date(Session.started_at).label("day"),
            func.avg(Session.focus_score).label("avg_focus"),
            func.count(Session.id).label("sessions"),
        )
        .where(Session.started_at >= since)
        .group_by(func.date(Session.started_at))
        .order_by(desc("day"))
    )
    daily = [
        {"day": str(r.day), "avg_focus": float(r.avg_focus or 0.0), "sessions": int(r.sessions or 0)}
        for r in res.all()
    ]

    # top distracting domains
    res2 = db.execute(
        select(ActivityEvent.domain, func.count(ActivityEvent.id).label("cnt"))
        .where(ActivityEvent.ts >= since, ActivityEvent.label == "distracting")
        .group_by(ActivityEvent.domain)
        .order_by(desc("cnt"))
        .limit(10)
    )
    top_domains = [{"domain": r.domain or "", "count": int(r.cnt or 0)} for r in res2.all()]

    return {"since": since.isoformat(), "daily": daily, "top_distracting_domains": top_domains}

