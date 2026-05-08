from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import FocusMode
from backend.schemas import FocusModeCreate, FocusModeOut
from backend.utils import csv_to_list, list_to_csv


router = APIRouter(prefix="/modes", tags=["modes"])


def _to_out(m: FocusMode) -> FocusModeOut:
    return FocusModeOut(
        id=m.id,
        name=m.name,
        description=m.description,
        allowed_apps=csv_to_list(m.allowed_apps_csv),
        allowed_websites=csv_to_list(m.allowed_websites_csv),
        productive_keywords=csv_to_list(m.productive_keywords_csv),
        distraction_keywords=csv_to_list(m.distraction_keywords_csv),
    )


@router.get("", response_model=list[FocusModeOut])
def list_modes(db: Session = Depends(get_db)) -> list[FocusModeOut]:
    res = db.execute(select(FocusMode).order_by(FocusMode.name.asc()))
    return [_to_out(m) for m in res.scalars().all()]


@router.post("", response_model=FocusModeOut)
def create_mode(payload: FocusModeCreate, db: Session = Depends(get_db)) -> FocusModeOut:
    existing = db.execute(select(FocusMode).where(FocusMode.name == payload.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="mode name already exists")

    m = FocusMode(
        name=payload.name,
        description=payload.description,
        allowed_apps_csv=list_to_csv(payload.allowed_apps),
        allowed_websites_csv=list_to_csv(payload.allowed_websites),
        productive_keywords_csv=list_to_csv(payload.productive_keywords),
        distraction_keywords_csv=list_to_csv(payload.distraction_keywords),
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return _to_out(m)


@router.get("/{mode_id}", response_model=FocusModeOut)
def get_mode(mode_id: int, db: Session = Depends(get_db)) -> FocusModeOut:
    m = db.get(FocusMode, mode_id)
    if not m:
        raise HTTPException(status_code=404, detail="mode not found")
    return _to_out(m)

