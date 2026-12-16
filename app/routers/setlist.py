"""WhatsApp setlist parsing, sequential batch execution, and SSE progress routes."""

from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.models import (
    SetlistParseRequest,
    SetlistParseResponse,
    SetlistRunRequest,
    SetlistRunStartResponse,
)
from app.services.setlist_engine import SetlistEngine

router = APIRouter(prefix="/api/setlist", tags=["setlist"])


def get_setlist_engine(request: Request) -> SetlistEngine:
    """Retrieve the active SetlistEngine instance from FastAPI app state."""
    return request.app.state.setlist_engine


@router.post("/parse", response_model=SetlistParseResponse)
def parse_setlist(
    payload: SetlistParseRequest,
    engine: SetlistEngine = Depends(get_setlist_engine),
) -> SetlistParseResponse:
    """Parse raw WhatsApp setlist text into an editable confirmation checklist."""
    return engine.parse(payload.raw_text)


@router.post("/run", response_model=SetlistRunStartResponse)
def run_setlist_batch(
    payload: SetlistRunRequest,
    engine: SetlistEngine = Depends(get_setlist_engine),
) -> SetlistRunStartResponse:
    """Start sequential execution of user-confirmed checklist items."""
    batch = engine.start_batch(payload.items)
    return SetlistRunStartResponse(
        job_id=batch.job_id,
        status=batch.status,
        total=len(batch.items),
    )


@router.get("/progress/{job_id}")
async def stream_setlist_progress(
    job_id: str,
    request: Request,
    engine: SetlistEngine = Depends(get_setlist_engine),
) -> StreamingResponse:
    """Stream Server-Sent Events updates for a sequential setlist prep batch."""
    batch = engine.get_batch(job_id)
    if batch is None:
        raise HTTPException(status_code=404, detail=f"Setlist batch '{job_id}' not found.")

    async def event_generator() -> AsyncIterator[str]:
        sent_idx = 0
        while True:
            with batch.condition:
                pending = list(batch.history[sent_idx:])
                is_done = batch.done

            for evt in pending:
                sent_idx += 1
                yield f"data: {json.dumps(evt.model_dump())}\n\n"

            if is_done:
                break

            if await request.is_disconnected():
                break

            await asyncio.sleep(0.08)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
