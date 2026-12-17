"""Health check and persistent settings API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.config import ConfigManager
from app.models import (
    AppSettings,
    HealthResponse,
    SettingsResponse,
    YtDlpUpdateResponse,
)
from app.services.media_engine import MediaEngine
from app.services.setlist_engine import SetlistEngine

router = APIRouter(prefix="/api", tags=["system"])


def get_config_manager(request: Request) -> ConfigManager:
    """Retrieve the active ConfigManager instance from FastAPI app state."""
    return request.app.state.config_manager


def get_media_engine(request: Request) -> MediaEngine:
    """Retrieve the active MediaEngine instance from FastAPI app state."""
    return request.app.state.media_engine


def get_setlist_engine(request: Request) -> SetlistEngine:
    """Retrieve the active SetlistEngine instance from FastAPI app state."""
    return request.app.state.setlist_engine


@router.get("/health", response_model=HealthResponse)
def get_health(manager: ConfigManager = Depends(get_config_manager)) -> HealthResponse:
    """Return live Dev-Mode, EW7 folder writability, and /bin binary health status."""
    return manager.get_health()


@router.get("/settings", response_model=SettingsResponse)
def get_settings(manager: ConfigManager = Depends(get_config_manager)) -> SettingsResponse:
    """Return current /data/config.json settings and active resolved output folders."""
    return manager.get_settings_response()


@router.post("/settings", response_model=SettingsResponse)
def update_settings(
    payload: AppSettings,
    manager: ConfigManager = Depends(get_config_manager),
) -> SettingsResponse:
    """Validate and atomically save settings to /data/config.json."""
    manager.save_settings(payload)
    return manager.get_settings_response()


@router.post("/settings/update-ytdlp", response_model=YtDlpUpdateResponse)
def update_ytdlp_engine(
    media_engine: MediaEngine = Depends(get_media_engine),
    setlist_engine: SetlistEngine = Depends(get_setlist_engine),
) -> YtDlpUpdateResponse:
    """Run portable ./bin/yt-dlp.exe -U off the event loop (409 if jobs are running)."""
    return media_engine.update_ytdlp(active_batch_check=setlist_engine.has_active_batches)
