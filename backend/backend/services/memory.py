from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.models import MemoryObservation


@dataclass(frozen=True)
class MemoryHit:
    id: str
    text: str
    metadata: dict[str, Any]
    distance: float


def _cosine_distance(a: np.ndarray, b: np.ndarray) -> float:
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if float(denom) == 0.0:
        return 1.0
    sim = float(np.dot(a, b) / denom)
    # convert similarity [-1,1] to distance [0,2]
    return float(1.0 - sim)


def add_observation(
    db: Session,
    *,
    obs_id: str,
    text: str,
    embedding: list[float],
    label: str,
    mode_name: str,
) -> None:
    row = MemoryObservation(
        id=obs_id,
        text=text,
        embedding_json=json.dumps([float(x) for x in embedding]),
        label=label,
        mode_name=mode_name,
    )
    db.add(row)
    db.commit()


def query_memory(
    db: Session,
    *,
    embedding: list[float],
    mode_name: str | None = None,
    n: int = 5,
) -> list[dict]:
    """
    Offline vector memory query backed by SQLite.
    This MVP uses a simple cosine distance over the last ~500 observations (bounded).
    """
    if not embedding:
        return []
    n = max(1, min(20, int(n)))

    stmt = select(MemoryObservation).order_by(desc(MemoryObservation.ts)).limit(500)
    if mode_name:
        stmt = stmt.where(MemoryObservation.mode_name == mode_name)

    res = db.execute(stmt)
    rows = res.scalars().all()
    if not rows:
        return []

    q = np.asarray(embedding, dtype=np.float32)
    hits: list[MemoryHit] = []

    for r in rows:
        try:
            emb = json.loads(r.embedding_json or "[]")
            v = np.asarray(emb, dtype=np.float32)
            if v.size != q.size:
                continue
            dist = _cosine_distance(q, v)
            hits.append(
                MemoryHit(
                    id=r.id,
                    text=r.text,
                    metadata={"label": r.label, "mode": r.mode_name, "ts": r.ts.isoformat()},
                    distance=dist,
                )
            )
        except Exception:
            continue

    hits.sort(key=lambda h: h.distance)
    return [{"id": h.id, "text": h.text, "metadata": h.metadata, "distance": h.distance} for h in hits[:n]]

