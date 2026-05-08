from __future__ import annotations

import hashlib
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.config import settings
from backend.db import get_db
from backend.models import ActivityEvent, ActivityLabel, FocusMode, Session, SourceType
from backend.schemas import ActivityIn, ActivityOut
from backend.services.realtime import BroadcastEvent, hub
from backend.services.scoring import compute_rule_score, merge_scores, score_to_label
from backend.utils import csv_to_list, extract_search_query, normalize_domain


router = APIRouter(prefix="/activity", tags=["activity"])


def _to_out(e: ActivityEvent) -> ActivityOut:
    return ActivityOut(
        id=e.id,
        ts=e.ts,
        session_id=e.session_id,
        source=e.source.value,
        app_name=e.app_name,
        window_title=e.window_title,
        url=e.url,
        domain=e.domain,
        tab_title=e.tab_title,
        idle_seconds=e.idle_seconds,
        switch_count_5m=e.switch_count_5m,
        rule_score=float(e.rule_score),
        ai_score=float(e.ai_score),
        final_score=float(e.final_score),
        label=e.label.value,
        rationale=e.rationale,
    )


def _get_active_session(db: Session) -> Session | None:
    res = db.execute(select(Session).where(Session.is_active == True).order_by(desc(Session.started_at)))  # noqa: E712
    return res.scalars().first()


def _switch_count_last_5m(db: Session, session_id: int, ts: datetime) -> int:
    window = ts - timedelta(minutes=5)
    # approximate switching as count of events in last 5m - 1 (min 0)
    res = db.execute(
        select(func.count(ActivityEvent.id)).where(
            ActivityEvent.session_id == session_id,
            ActivityEvent.ts >= window,
        )
    )
    cnt = int(res.scalar_one() or 0)
    return max(0, cnt - 1)


def _keyword_hit(text: str, keywords: list[str]) -> bool:
    t = (text or "").lower()
    return any(k.lower() in t for k in keywords if k)


@router.post("/ingest", response_model=ActivityOut)
def ingest_activity(payload: ActivityIn, db: Session = Depends(get_db)) -> ActivityOut:
    ts = payload.ts or datetime.utcnow()

    active = _get_active_session(db)
    session_id = active.id if active else None

    # normalize domain if missing
    domain = payload.domain or normalize_domain(payload.url)
    url = payload.url or ""
    title_blob = " ".join([payload.window_title, payload.tab_title, url, payload.app_name]).strip()

    # if switch_count_5m wasn't computed client-side, compute server-side
    switch_count_5m = payload.switch_count_5m
    if session_id and switch_count_5m <= 0:
        switch_count_5m = _switch_count_last_5m(db, session_id=session_id, ts=ts)

    # scoring needs focus mode config; if no active session, mark neutral
    allowed_app = False
    allowed_site = False
    productive_hit = False
    distraction_hit = False
    rule_rationale = "no active session"
    rule_score_val = 0.0

    if active:
        mode = db.get(FocusMode, active.focus_mode_id)
        if not mode:
            raise HTTPException(status_code=500, detail="active session focus mode missing")
        allowed_apps = csv_to_list(mode.allowed_apps_csv)
        allowed_sites = [s.lower() for s in csv_to_list(mode.allowed_websites_csv)]
        prod_kws = csv_to_list(mode.productive_keywords_csv)
        dist_kws = csv_to_list(mode.distraction_keywords_csv)

        allowed_app = payload.app_name in allowed_apps if payload.app_name and allowed_apps else False
        allowed_site = domain.lower().endswith(tuple(allowed_sites)) if domain and allowed_sites else False
        productive_hit = _keyword_hit(title_blob, prod_kws)
        distraction_hit = _keyword_hit(title_blob, dist_kws)

        rule = compute_rule_score(
            allowed_app=allowed_app,
            allowed_site=allowed_site,
            productive_keyword_hit=productive_hit,
            distraction_keyword_hit=distraction_hit,
            idle_seconds=int(payload.idle_seconds or 0),
            switch_count_5m=int(switch_count_5m or 0),
        )
        rule_score_val = float(rule.score)
        rule_rationale = rule.rationale

    # AI score is computed asynchronously by a background worker in this MVP? For stability,
    # we compute lightweight AI inline but keep timeouts tight (and fall back to 0).
    ai_score_val = 0.0
    ai_rationale = ""

    # quick heuristic fallback if no Ollama: map rule score to ai score weakly
    ai_score_val = max(-1.0, min(1.0, rule_score_val * 0.75))
    ai_rationale = "heuristic fallback (AI disabled until /classify is used)"

    final = merge_scores(rule_score_val, ai_score_val)
    label = score_to_label(final)

    e = ActivityEvent(
        ts=ts,
        session_id=session_id,
        source=SourceType(payload.source),
        app_name=payload.app_name,
        window_title=payload.window_title,
        url=url,
        domain=domain,
        tab_title=payload.tab_title,
        idle_seconds=int(payload.idle_seconds or 0),
        switch_count_5m=int(switch_count_5m or 0),
        rule_score=rule_score_val,
        ai_score=ai_score_val,
        final_score=float(final),
        label=ActivityLabel(label),
        rationale=f"rules: {rule_rationale}; ai: {ai_rationale}",
    )
    db.add(e)

    # update rolling session focus score if active
    if active:
        # exponential moving average towards (final mapped to 0-100)
        mapped = float((final + 1.0) * 50.0)
        active.focus_score = float(active.focus_score * 0.92 + mapped * 0.08)

    db.commit()
    db.refresh(e)

    hub.publish(
        BroadcastEvent(
            type="activity_ingested",
            ts=datetime.utcnow(),
            payload={
                "event": _to_out(e).model_dump(),
                "active_session_id": session_id,
            },
        )
    )

    # simple nudge policy: if actively distracting and notify enabled
    if settings.focusai_notify_enabled and active and label == "distracting":
        fingerprint = f"{active.id}|{domain}|{payload.app_name}|{payload.window_title}|{payload.tab_title}"
        nudge_id = hashlib.sha1(fingerprint.encode("utf-8")).hexdigest()[:10]
        hub.publish(
            BroadcastEvent(
                type="nudge",
                ts=datetime.utcnow(),
                payload={
                    "id": nudge_id,
                    "message": "Current activity looks distracting for your focus mode.",
                    "label": label,
                    "domain": domain,
                    "app_name": payload.app_name,
                },
            )
        )

    return _to_out(e)


@router.get("", response_model=list[ActivityOut])
def list_activity(limit: int = 200, db: Session = Depends(get_db)) -> list[ActivityOut]:
    limit = max(1, min(1000, int(limit)))
    res = db.execute(select(ActivityEvent).order_by(desc(ActivityEvent.ts)).limit(limit))
    return [_to_out(e) for e in res.scalars().all()]


@router.get("/session/{session_id}", response_model=list[ActivityOut])
def list_activity_for_session(
    session_id: int, limit: int = 2000, db: Session = Depends(get_db)
) -> list[ActivityOut]:
    limit = max(1, min(5000, int(limit)))
    res = db.execute(
        select(ActivityEvent).where(ActivityEvent.session_id == session_id).order_by(desc(ActivityEvent.ts)).limit(limit)
    )
    return [_to_out(e) for e in res.scalars().all()]

