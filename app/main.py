"""FastAPI entrypoint for EasyWorship 7 Media Sidekick."""

from __future__ import annotations

import logging
import secrets
import sqlite3
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.boundary import BoothBoundary
from app.config import PROJECT_ROOT, ConfigManager
from app.database import SongConflict, SongsVault
from app.routers import lyrics as lyrics_router
from app.routers import media as media_router
from app.routers import setlist as setlist_router
from app.routers import settings as settings_router
from app.routers import slides as slides_router
from app.services.lyrics_engine import LyricsEngine, LyricsEngineError
from app.services.media_engine import MediaEngine, MediaEngineError
from app.services.setlist_engine import SetlistEngine, SetlistEngineError
from app.services.slide_generator import SlideGeneratorError, SlideGeneratorService

logger = logging.getLogger(__name__)


def get_bind_host(manager: ConfigManager | None = None) -> str:
    """Determine uvicorn bind host from /data/config.json (lan_bind flag)."""
    cfg = (manager or ConfigManager()).load_settings()
    return "0.0.0.0" if cfg.lan_bind else "127.0.0.1"


def create_app(
    config_manager: ConfigManager | None = None,
    static_dir: Path | None = None,
) -> FastAPI:
    """Build and configure the FastAPI application instance."""
    manager = config_manager or ConfigManager()
    resolved_static_dir = (static_dir or (PROJECT_ROOT / "static")).resolve()
    resolved_static_dir.mkdir(parents=True, exist_ok=True)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.config_manager.ensure_runtime_dirs()
        application.state.config_manager.cleanup_stale_temp()
        if manager.load_settings().lan_bind:
            application.state.lan_password = secrets.token_urlsafe(9)
        try:
            application.state.config_manager.resolve_media_dirs()
            application.state.vault.init_db()
            application.state.slide_service.ensure_data_files()
            try:
                slide_service.exports.recover()
            except (OSError, SlideGeneratorError):
                # An unavailable presentation folder must not block lyrics or media.
                logger.exception("Check the presentation folder before exporting")
            yield
        finally:
            application.state.lan_password = None

    application = FastAPI(
        title="EasyWorship 7 Media Sidekick",
        version="1.2.0", docs_url=None, redoc_url=None,
        lifespan=lifespan,
    )
    application.add_middleware(BoothBoundary, activity=application.state)
    application.state.lan_password = None
    application.state.active_transfers = 0
    vault = SongsVault(manager.data_dir / "vault.db", initialize=False)
    media_engine = MediaEngine(manager)
    lyrics_engine = LyricsEngine(manager, vault)
    setlist_engine = SetlistEngine(manager, vault, lyrics_engine, media_engine)
    slide_service = SlideGeneratorService(manager)

    application.state.config_manager = manager
    application.state.vault = vault
    application.state.media_engine = media_engine
    application.state.lyrics_engine = lyrics_engine
    application.state.setlist_engine = setlist_engine
    application.state.slide_service = slide_service

    @application.exception_handler(MediaEngineError)
    async def media_engine_exception_handler(
        _request: Request, exc: MediaEngineError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    @application.exception_handler(LyricsEngineError)
    async def lyrics_engine_exception_handler(
        _request: Request, exc: LyricsEngineError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    @application.exception_handler(SetlistEngineError)
    async def setlist_engine_exception_handler(
        _request: Request, exc: SetlistEngineError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    @application.exception_handler(SlideGeneratorError)
    async def slide_generator_exception_handler(
        _request: Request, exc: SlideGeneratorError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    @application.exception_handler(SongConflict)
    async def song_conflict(_request: Request, exc: SongConflict):
        return JSONResponse({"detail": str(exc), "current": exc.current}, status_code=409)

    @application.exception_handler(sqlite3.DatabaseError)
    async def vault_error(_request: Request, exc: sqlite3.DatabaseError):
        logger.error("Vault operation failed: %s", exc)
        return JSONResponse({"detail": "Vault unavailable. Preserve the data folder, check free space and close other instances before retrying."}, status_code=503)

    @application.exception_handler(OSError)
    async def file_error(_request: Request, exc: OSError):
        logger.error("Storage operation failed: %s", exc)
        return JSONResponse({"detail": "Check free space, folder permissions and open files, then retry."}, status_code=503)

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error. Check the booth console."},
        )

    application.include_router(settings_router.router)
    application.include_router(media_router.router)
    application.include_router(lyrics_router.router)
    application.include_router(setlist_router.router)
    application.include_router(slides_router.router)
    application.mount(
        "/static",
        StaticFiles(directory=str(resolved_static_dir)),
        name="static",
    )

    @application.get("/api/ready", include_in_schema=False)
    async def ready() -> Response:
        return Response(status_code=204, headers={"X-Sidekick-Ready": "ew7-v1"})

    @application.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        index_path = resolved_static_dir / "index.html"
        return FileResponse(index_path)

    @application.get("/favicon.ico", include_in_schema=False)
    def serve_favicon() -> FileResponse:
        favicon_path = resolved_static_dir / "favicon.svg"
        return FileResponse(favicon_path, media_type="image/svg+xml")

    return application


app = create_app()


def run_console(*, open_browser: bool = False) -> int:
    from app.desktop import DEFAULT_PORT, SingleInstanceLock, open_sidekick_browser

    class ConsoleServer(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets=sockets)
            if open_browser and self.started and not self.should_exit:
                open_sidekick_browser(DEFAULT_PORT)

    lock = SingleInstanceLock()
    if not lock.acquire():
        logger.error("Sidekick is already running. Exit from the tray or close the other console.")
        return 1
    try:
        server = ConsoleServer(uvicorn.Config(
            app, host=get_bind_host(app.state.config_manager), port=DEFAULT_PORT,
            log_level="info", proxy_headers=False, access_log=False,
        ))
        server.run()
        return 0 if server.started else 1
    finally:
        lock.release()


if __name__ == "__main__":
    raise SystemExit(run_console(open_browser="--open-browser" in sys.argv[1:]))
