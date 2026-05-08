from __future__ import annotations

import collections
import time
from dataclasses import dataclass

from rich.console import Console

from tracker.client import BackendClient
from tracker.config import get_config
from tracker.idle import IdleMonitor
from tracker.window_linux import get_active_window


@dataclass
class SwitchTracker:
    # store timestamps of window/app changes
    switch_ts: collections.deque[float]
    last_fingerprint: str = ""

    def __init__(self) -> None:
        self.switch_ts = collections.deque(maxlen=5000)

    def observe(self, fingerprint: str) -> None:
        if fingerprint and fingerprint != self.last_fingerprint:
            now = time.time()
            self.switch_ts.append(now)
            self.last_fingerprint = fingerprint

    def count_last_5m(self) -> int:
        cutoff = time.time() - 5 * 60
        while self.switch_ts and self.switch_ts[0] < cutoff:
            self.switch_ts.popleft()
        return max(0, len(self.switch_ts) - 1)


def run() -> None:
    cfg = get_config()
    console = Console()
    console.print(f"[bold]FocusAI tracker[/bold] -> backend {cfg.backend_url}")

    idle = IdleMonitor()
    idle.start()

    client = BackendClient(base_url=cfg.backend_url)
    switches = SwitchTracker()

    while True:
        aw = get_active_window(cfg.fallback_app_name)
        fingerprint = f"{aw.app_name}|{aw.window_title}"
        switches.observe(fingerprint)

        idle_s = idle.idle_seconds()
        sw = switches.count_last_5m()

        try:
            res = client.ingest(
                app_name=aw.app_name,
                window_title=aw.window_title,
                idle_seconds=idle_s,
                switch_count_5m=sw,
            )
            console.print(
                f"[green]ingested[/green] label={res.get('label')} score={res.get('final_score'):.2f} "
                f"idle={idle_s}s switches5m={sw} app={aw.app_name}"
            )
        except Exception as e:
            console.print(f"[red]error[/red] {type(e).__name__}: {e}")

        time.sleep(cfg.poll_seconds)


if __name__ == "__main__":
    run()

