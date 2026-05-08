from __future__ import annotations

import shutil
import subprocess


def linux_notify(title: str, body: str) -> None:
    if not shutil.which("notify-send"):
        return
    try:
        subprocess.run(["notify-send", title, body], check=False)
    except Exception:
        return

