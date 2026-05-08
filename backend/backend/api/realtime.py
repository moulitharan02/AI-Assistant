from __future__ import annotations

import asyncio
import json
from datetime import datetime

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from backend.services.realtime import hub


router = APIRouter(prefix="/realtime", tags=["realtime"])


def _sse(event: str, data: dict) -> str:
    payload = json.dumps(
        {
            "event": event,
            "ts": datetime.utcnow().isoformat(),
            "data": data,
        },
        separators=(",", ":"),
    )
    return f"event: {event}\ndata: {payload}\n\n"


@router.get("/events")
async def events(request: Request) -> StreamingResponse:
    q = hub.subscribe()

    async def gen():
        try:
            yield _sse("hello", {"ok": True})
            while True:
                if await request.is_disconnected():
                    break
                try:
                    ev = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield _sse(ev.type, ev.payload)
                except asyncio.TimeoutError:
                    # keepalive
                    yield _sse("keepalive", {"ok": True})
        finally:
            hub.unsubscribe(q)

    return StreamingResponse(gen(), media_type="text/event-stream")

