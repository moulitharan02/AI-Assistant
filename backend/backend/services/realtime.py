from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class BroadcastEvent:
    type: str
    ts: datetime
    payload: dict[str, Any]


class RealtimeHub:
    """
    Very small in-process pubsub for SSE clients.
    For MVP this is enough; can be swapped for Redis later.
    """

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[BroadcastEvent]] = set()

    def subscribe(self) -> asyncio.Queue[BroadcastEvent]:
        q: asyncio.Queue[BroadcastEvent] = asyncio.Queue(maxsize=200)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[BroadcastEvent]) -> None:
        self._subscribers.discard(q)

    def publish(self, event: BroadcastEvent) -> None:
        for q in list(self._subscribers):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                # slow client; drop messages
                pass


hub = RealtimeHub()

