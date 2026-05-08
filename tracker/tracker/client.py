from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import requests


@dataclass(frozen=True)
class BackendClient:
    base_url: str

    def ingest(self, *, app_name: str, window_title: str, idle_seconds: int, switch_count_5m: int) -> dict:
        payload = {
            "source": "tracker",
            "ts": datetime.now(tz=timezone.utc).isoformat(),
            "app_name": app_name,
            "window_title": window_title,
            "idle_seconds": int(idle_seconds),
            "switch_count_5m": int(switch_count_5m),
        }
        r = requests.post(f"{self.base_url}/activity/ingest", json=payload, timeout=5)
        r.raise_for_status()
        return r.json()

