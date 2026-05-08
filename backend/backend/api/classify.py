from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.config import settings
from backend.db import get_db
from backend.models import FocusMode
from backend.schemas import ClassifyRequest, ClassifyResponse
from backend.services.memory import add_observation, query_memory
from backend.services.ollama import OllamaClient, OllamaConfig
from backend.services.scoring import clamp
from backend.utils import csv_to_list, normalize_domain


router = APIRouter(prefix="/ai", tags=["ai"])


SYSTEM = """You are FocusAI, an offline productivity assistant.
Classify a single user activity into one of: productive, neutral, distracting.
You must output strict JSON with keys: label, score, rationale.
Score must be a number in [-1, 1] where +1 is highly productive, -1 is highly distracting.
Be conservative: if unclear, choose neutral with score near 0.
"""


def build_prompt(req: ClassifyRequest, mode: FocusMode, memories: list[dict]) -> str:
    allowed_apps = csv_to_list(mode.allowed_apps_csv)
    allowed_sites = csv_to_list(mode.allowed_websites_csv)
    prod_kws = csv_to_list(mode.productive_keywords_csv)
    dist_kws = csv_to_list(mode.distraction_keywords_csv)

    mem_lines = ""
    if memories:
        mem_lines = "\n".join(
            [
                f"- {m.get('text','')[:240]} (dist={m.get('distance')})"
                for m in memories[:5]
                if m.get("text")
            ]
        )

    domain = normalize_domain(req.url)
    return f"""
FOCUS MODE:
- name: {mode.name}
- description: {mode.description}

MODE POLICY:
- allowed apps: {allowed_apps}
- allowed websites/domains: {allowed_sites}
- productive keywords: {prod_kws}
- distraction keywords: {dist_kws}

RECENT USER PATTERNS (vector memory, may be relevant):
{mem_lines or "- (none)"}

ACTIVITY:
- app_name: {req.app_name}
- window_title: {req.window_title}
- url: {req.url}
- domain: {domain}
- tab_title: {req.tab_title}
- search_query: {req.search_query}
- idle_seconds: {req.idle_seconds}
- switch_count_5m: {req.switch_count_5m}

Return JSON only.
""".strip()


@router.post("/classify", response_model=ClassifyResponse)
def classify(req: ClassifyRequest, db: Session = Depends(get_db)) -> ClassifyResponse:
    mode = db.get(FocusMode, req.focus_mode_id)
    if not mode:
        raise HTTPException(status_code=404, detail="focus mode not found")

    ollama = OllamaClient(
        OllamaConfig(
            base_url=settings.focusai_ollama_base_url,
            model=settings.focusai_ollama_model,
            embed_model=settings.focusai_ollama_embed_model,
        )
    )
    try:
        emb = ollama.embed(
            f"{mode.name}\n{req.app_name}\n{req.window_title}\n{req.url}\n{req.tab_title}\n{req.search_query}"
        )
        memories = query_memory(db, embedding=emb, mode_name=mode.name, n=5)

        prompt = build_prompt(req, mode, memories)
        data = ollama.generate_json(prompt, system=SYSTEM)
    finally:
        ollama.close()

    label = (data.get("label") or "neutral").strip().lower()
    score = float(data.get("score") or 0.0)
    score = clamp(score, -1.0, 1.0)
    rationale = (data.get("rationale") or data.get("_raw") or "").strip()

    if label not in {"productive", "neutral", "distracting"}:
        label = "neutral"
        score = 0.0
        rationale = rationale or "invalid model output label; defaulted to neutral"

    # store an observation (lightweight) when strongly distracting/productive
    if abs(score) >= 0.6 and rationale:
        obs_id = str(uuid.uuid4())
        text = f"[{label}] {mode.name}: {req.app_name} | {normalize_domain(req.url)} | {req.window_title} | {req.tab_title} -> {rationale}"
        try:
            add_observation(db, obs_id=obs_id, text=text, embedding=emb, label=label, mode_name=mode.name)
        except Exception:
            # memory should never break classification
            pass

    return ClassifyResponse(label=label, ai_score=score, rationale=rationale or "no rationale")

