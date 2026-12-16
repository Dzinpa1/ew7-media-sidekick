"""Health check and persistent settings API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.config import ConfigManager
from app.models import AppSettings, HealthResponse, SettingsResponse

router = APIRouter(prefix="/api", tags=["system"])


def get_config_manager(request: Request) -> ConfigManager:
    """Retrieve the active ConfigManager instance from FastAPI app state."""
    return request.app.state.config_manager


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
