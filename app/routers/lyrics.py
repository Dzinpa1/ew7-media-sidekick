"""Lyrics search, SQLite Vault CRUD, projection hygiene formatting, and .txt export routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.database import SongsVault
from app.models import (
    LyricsExportRequest,
    LyricsExportResponse,
    LyricsFormatRequest,
    LyricsFormatResponse,
    LyricsSearchResponse,
    VaultSongResponse,
    VaultSongSaveRequest,
)
from app.services.lyrics_engine import LyricsEngine, format_lyrics

router = APIRouter(prefix="/api/lyrics", tags=["lyrics"])


def get_lyrics_engine(request: Request) -> LyricsEngine:
    """Retrieve the active LyricsEngine instance from FastAPI app state."""
    return request.app.state.lyrics_engine


def get_vault(request: Request) -> SongsVault:
    """Retrieve the active SongsVault instance from FastAPI app state."""
    return request.app.state.vault


@router.get("/search", response_model=LyricsSearchResponse)
def search_lyrics(
    q: str = Query(default="", max_length=240, description="Song title, artist, or chorus line"),
    engine: LyricsEngine = Depends(get_lyrics_engine),
) -> LyricsSearchResponse:
    """Search Local Vault first, then LRCLIB, then DDGS web fallback (threadpool-safe)."""
    return engine.search_lyrics(q)


@router.get("/vault/count")
def vault_count(vault: SongsVault = Depends(get_vault)) -> dict[str, int]:
    return {"count": vault.count_songs()}


@router.get("/vault", response_model=list[VaultSongResponse])
def list_vault_songs(
    q: str = Query(default="", max_length=240, description="Optional offline vault filter"),
    vault: SongsVault = Depends(get_vault),
) -> list[VaultSongResponse]:
    """List saved songs from /data/vault.db, optionally filtered offline."""
    rows = vault.search_songs(q, limit=50) if q.strip() else vault.list_songs(limit=200)
    return [VaultSongResponse(**row) for row in rows]


@router.post("/vault", response_model=VaultSongResponse)
def save_vault_song(
    payload: VaultSongSaveRequest,
    vault: SongsVault = Depends(get_vault),
) -> VaultSongResponse:
    """Upsert a song in /data/vault.db."""
    saved = vault.upsert_song(
        title=payload.title,
        artist=payload.artist,
        language=payload.language,
        raw_lyrics=payload.raw_lyrics,
        source=payload.source,
        expected_revision=payload.expected_revision,
    )
    return VaultSongResponse(**saved)


@router.post("/format", response_model=LyricsFormatResponse)
def format_lyrics_endpoint(payload: LyricsFormatRequest) -> LyricsFormatResponse:
    """Apply EasyWorship projection hygiene controls and return \\n\\n slide blocks."""
    return format_lyrics(payload)


@router.post("/export", response_model=LyricsExportResponse)
def export_lyrics_endpoint(
    payload: LyricsExportRequest,
    engine: LyricsEngine = Depends(get_lyrics_engine),
) -> LyricsExportResponse:
    """Format lyrics, auto-save to vault.db, and atomically write sanitized .txt to /data/exports/."""
    return engine.export_lyrics_txt(payload)
