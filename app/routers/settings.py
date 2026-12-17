"""Health check and persistent settings API routes."""

from __future__ import annotations

import ipaddress
import socket

from fastapi import APIRouter, Depends, HTTPException, Request

from app.boundary import is_local_request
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
def get_settings(request: Request, manager: ConfigManager = Depends(get_config_manager)) -> SettingsResponse:
    """Return current /data/config.json settings and active resolved output folders."""
    return manager.get_settings_response().model_copy(update={"can_manage": is_local_request(request)})


@router.post("/settings", response_model=SettingsResponse)
def update_settings(
    payload: AppSettings,
    manager: ConfigManager = Depends(get_config_manager),
) -> SettingsResponse:
    """Validate and atomically save settings to /data/config.json."""
    manager.save_settings(payload)
    return manager.get_settings_response()


def get_lan_ipv4_addresses() -> list[str]:
    """Return private/non-loopback IPv4 addresses bound to this booth PC."""
    addresses: list[str] = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 80))
            primary = sock.getsockname()[0]
            if primary and not primary.startswith("127."):
                addresses.append(primary)
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            addr = str(info[4][0])
            try:
                parsed = ipaddress.IPv4Address(addr)
            except ValueError:
                continue
            if not parsed.is_loopback and not parsed.is_link_local and addr not in addresses:
                addresses.append(addr)
    except OSError:
        pass
    return addresses


@router.get("/settings/lan-info")
def get_lan_info(
    request: Request,
    manager: ConfigManager = Depends(get_config_manager),
) -> dict[str, object]:
    """Return active LAN URLs and per-run pairing credentials to the local booth PC only."""
    if not is_local_request(request):
        raise HTTPException(status_code=403, detail="Use Settings on the booth PC.")
    cfg = manager.load_settings()
    pin = getattr(request.app.state, "lan_password", None)
    active = bool(pin)
    server = request.scope.get("server")
    port = server[1] if server else 8000
    urls = [f"http://{ip}:{port}" for ip in get_lan_ipv4_addresses()] if active else []
    return {
        "lan_bind": cfg.lan_bind,
        "lan_active": active,
        "lan_urls": urls,
        "username": "booth",
        "password": pin if active else None,
    }


@router.post("/settings/update-ytdlp", response_model=YtDlpUpdateResponse)
def update_ytdlp_engine(
    media_engine: MediaEngine = Depends(get_media_engine),
    setlist_engine: SetlistEngine = Depends(get_setlist_engine),
) -> YtDlpUpdateResponse:
    """Run portable ./bin/yt-dlp.exe -U off the event loop (409 if jobs are running)."""
    return media_engine.update_ytdlp(active_batch_check=setlist_engine.has_active_batches)
