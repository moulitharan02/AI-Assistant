from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class ActiveWindow:
    app_name: str
    window_title: str


def _run(cmd: list[str], timeout: float = 0.4) -> str:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        return (p.stdout or "").strip()
    except Exception:
        return ""


def get_active_window(fallback_app_name: str) -> ActiveWindow:
    """
    Linux/X11 implementation using xdotool + xprop.
    Wayland environments may restrict these calls; in that case we fall back to title only.
    """
    win_id = _run(["xdotool", "getactivewindow"])
    title = _run(["xdotool", "getactivewindow", "getwindowname"]) if win_id else ""

    app_name = ""
    if win_id:
        # WM_CLASS(STRING) = "Navigator", "firefox"
        raw = _run(["xprop", "-id", win_id, "WM_CLASS"])
        m = re.search(r'=\s*(.+)$', raw)
        if m:
            vals = m.group(1)
            # pick the last component as app identifier
            parts = [p.strip().strip('"') for p in vals.split(",") if p.strip()]
            if parts:
                app_name = parts[-1].lower()

    if not app_name:
        app_name = (fallback_app_name or "linux").lower()
    return ActiveWindow(app_name=app_name, window_title=title)

