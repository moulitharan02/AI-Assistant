from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RuleScore:
    score: float  # -1..+1
    rationale: str


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def compute_rule_score(
    *,
    allowed_app: bool,
    allowed_site: bool,
    productive_keyword_hit: bool,
    distraction_keyword_hit: bool,
    idle_seconds: int,
    switch_count_5m: int,
) -> RuleScore:
    """
    Lightweight rule score in [-1, 1].
    This is intentionally conservative; AI score refines it.
    """
    score = 0.0
    parts: list[str] = []

    if allowed_app:
        score += 0.25
        parts.append("allowed app")
    if allowed_site:
        score += 0.25
        parts.append("allowed site")

    if productive_keyword_hit:
        score += 0.25
        parts.append("productive keyword")
    if distraction_keyword_hit:
        score -= 0.45
        parts.append("distraction keyword")

    if idle_seconds >= 300:
        score -= 0.55
        parts.append("long idle")
    elif idle_seconds >= 120:
        score -= 0.25
        parts.append("idle")

    if switch_count_5m >= 12:
        score -= 0.35
        parts.append("rapid switching")
    elif switch_count_5m >= 7:
        score -= 0.2
        parts.append("frequent switching")

    score = clamp(score, -1.0, 1.0)
    return RuleScore(score=score, rationale=", ".join(parts) if parts else "no strong rule signals")


def merge_scores(rule_score: float, ai_score: float) -> float:
    """
    Combine rule and AI scores (both expected ~[-1,1]) into final score [-1,1].
    Weighted towards rules when signals are strong; otherwise AI has room to decide.
    """
    rule_w = clamp(abs(rule_score), 0.25, 0.7)
    ai_w = 1.0 - rule_w
    return clamp(rule_score * rule_w + ai_score * ai_w, -1.0, 1.0)


def score_to_label(score: float) -> str:
    if score >= 0.25:
        return "productive"
    if score <= -0.25:
        return "distracting"
    return "neutral"

