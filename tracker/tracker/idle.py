from __future__ import annotations

import threading
import time

from pynput import keyboard, mouse


class IdleMonitor:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last_input_ts = time.time()
        self._kb_listener: keyboard.Listener | None = None
        self._mouse_listener: mouse.Listener | None = None

    def _touch(self) -> None:
        with self._lock:
            self._last_input_ts = time.time()

    def start(self) -> None:
        def on_key(_):
            self._touch()

        def on_click(*_):
            self._touch()

        def on_move(*_):
            self._touch()

        self._kb_listener = keyboard.Listener(on_press=on_key)
        self._mouse_listener = mouse.Listener(on_click=on_click, on_move=on_move, on_scroll=on_move)
        self._kb_listener.daemon = True
        self._mouse_listener.daemon = True
        self._kb_listener.start()
        self._mouse_listener.start()

    def idle_seconds(self) -> int:
        with self._lock:
            return int(max(0.0, time.time() - self._last_input_ts))

