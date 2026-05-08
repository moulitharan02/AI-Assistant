from __future__ import annotations

import re
from urllib.parse import urlparse


def csv_to_list(value: str) -> list[str]:
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def list_to_csv(values: list[str]) -> str:
    clean = []
    for v in values:
        v = (v or "").strip()
        if v and v not in clean:
            clean.append(v)
    return ",".join(clean)


def normalize_domain(url: str) -> str:
    if not url:
        return ""
    try:
        parsed = urlparse(url)
        host = parsed.netloc or ""
        host = host.split("@")[-1]  # strip userinfo
        host = host.split(":")[0]
        return host.lower()
    except Exception:
        return ""


def extract_search_query(url: str) -> str:
    if not url:
        return ""
    # intentionally lightweight; do not parse every possible engine
    m = re.search(r"[?&](q|query|search)=([^&]+)", url, re.IGNORECASE)
    return m.group(2) if m else ""

