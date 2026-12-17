"""Media search, URL inspection, background download, and SSE progress API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from app.models import (
    MediaDownloadRequest,
    MediaDownloadStartResponse,
    MediaInspectRequest,
    MediaInspectResponse,
    MediaSearchResponse,
)
from app.progress import request_cancel, stream
from app.services.media_engine import MediaEngine

router = APIRouter(prefix="/api/media", tags=["media"])


def get_media_engine(request: Request) -> MediaEngine:
    """Retrieve the active MediaEngine instance from FastAPI app state."""
    return request.app.state.media_engine


@router.get("/search", response_model=MediaSearchResponse)
def search_media(
    q: str = Query(default="", max_length=240, description="YouTube search query"),
    engine: MediaEngine = Depends(get_media_engine),
) -> MediaSearchResponse:
    """Run ytsearch5 via portable yt-dlp and return top 5 video results."""
    results = engine.search_youtube(q, limit=5)
    return MediaSearchResponse(query=q.strip(), results=results)


@router.post("/inspect", response_model=MediaInspectResponse)
def inspect_media(
    payload: MediaInspectRequest,
    engine: MediaEngine = Depends(get_media_engine),
) -> MediaInspectResponse:
    """Fetch metadata for a single pasted media URL."""
    return engine.inspect_url(payload.url)


@router.post("/download", response_model=MediaDownloadStartResponse)
def start_download(
    payload: MediaDownloadRequest,
    engine: MediaEngine = Depends(get_media_engine),
) -> MediaDownloadStartResponse:
    """Validate and enqueue a background atomic download job."""
    job = engine.start_download_job(payload)
    return MediaDownloadStartResponse(job_id=job.job_id, status=job.event.status)


@router.post("/cancel/{job_id}", status_code=202)
def cancel_job(job_id: str, engine: MediaEngine = Depends(get_media_engine)) -> dict[str, str]:
    return request_cancel(engine.get_job(job_id))


@router.get("/progress/{job_id}")
async def stream_progress(
    job_id: str,
    request: Request,
    engine: MediaEngine = Depends(get_media_engine),
) -> StreamingResponse:
    """Stream live Server-Sent Events progress updates for a download job."""
    job = engine.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Download job '{job_id}' not found.")

    return stream(job, request)
