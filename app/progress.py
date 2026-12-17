"""Bounded replay of independent snapshots. Slow subscribers can skip older frames."""

import asyncio
import time

from fastapi import HTTPException
from fastapi.responses import StreamingResponse


def register_job(registry, job, limit, retained):
    from app.services.media_engine import MediaEngineError

    if sum(not old.done for old in registry.values()) >= limit:
        raise MediaEngineError("Booth busy. Wait for the current job to finish.", 409)
    for key in list(registry):
        if len(registry) < retained:
            break
        if registry[key].done:
            del registry[key]
    registry[job.job_id] = job


def request_cancel(job):
    if job is None:
        raise HTTPException(404, "Job not found.")
    with job.condition:
        if job.done:
            raise HTTPException(409, "Job already finished.")
        job.cancel.set()
    return {"status": "stopping"}


def stream(job, request):
    async def events():
        cursor = request.headers.get("last-event-id", "")
        sent = int(cursor) if cursor.isdecimal() and len(cursor) < 12 else 0
        heartbeat = time.monotonic()
        while True:
            with job.condition:
                end = job.version
                done = job.done
                if sent > end:
                    sent = 0
                # A client can reconnect after receiving the final ID but before
                # rendering it. Always send a terminal snapshot before closing.
                if done and sent == end and end:
                    sent -= 1
                start = max(sent, end - len(job.history))
                pending = job.history[start + len(job.history) - end :]
            for number, evt in enumerate(pending, start + 1):
                yield f"id: {number}\ndata: {evt.model_dump_json()}\n\n"
            sent = end
            if done or await request.is_disconnected():
                break
            if time.monotonic() - heartbeat > 10:
                yield ": heartbeat\n\n"
                heartbeat = time.monotonic()
            await asyncio.sleep(0.1)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
