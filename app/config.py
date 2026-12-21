"""Configuration loader, atomic persistence, Dev-Mode fallback, and runtime health checks."""

from __future__ import annotations

import json
import logging
import os
import shutil
import stat
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from app.models import AppSettings, HealthResponse, SettingsResponse

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@dataclass(frozen=True)
class ResolvedMediaDirs:
    """Resolved output folders after evaluating EasyWorship paths and Dev-Mode fallback."""

    videos_dir: Path
    audio_dir: Path
    dev_mode: bool
    ew7_videos_ok: bool
    ew7_audio_ok: bool


def require_local_storage(*paths: Path) -> None:
    """Reject redirected files and folders, including Windows junctions."""
    for path in paths:
        if path.is_symlink() or path.is_junction():
            raise OSError(f"Redirected Sidekick storage: {path.name}")
        try:
            info = path.stat()
        except FileNotFoundError:
            continue
        if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
            raise OSError(f"Shared Sidekick storage file: {path.name}")


class ConfigManager:
    """Manages /data/config.json, Dev-Mode auto-fallback, /temp hygiene, and /bin checks."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = (base_dir or PROJECT_ROOT).resolve()
        self.data_dir = self.base_dir / "data"
        self.bin_dir = self.base_dir / "bin"
        self.temp_dir = self.base_dir / "temp"
        self.exports_dir = self.data_dir / "exports"
        self.config_path = self.data_dir / "config.json"
        self.dev_videos_dir = self.data_dir / "dev_ew7" / "Videos"
        self.dev_audio_dir = self.data_dir / "dev_ew7" / "Audio"
        self._lock = threading.RLock()
        for path in (self.data_dir, self.temp_dir, self.exports_dir, self.data_dir / "templates",
                     self.data_dir / "dev_ew7", self.dev_videos_dir, self.dev_audio_dir,
                     self.config_path, self.data_dir / "slide_config.json", self.data_dir / "corrections.txt",
                     self.data_dir / "bible_cache.json", self.data_dir / "kjv_bible.json",
                     *(self.data_dir / f"vault.db{suffix}" for suffix in ("", "-wal", "-shm", "-journal"))):
            if path.is_symlink() or path.is_junction():
                raise ValueError(f"Sidekick storage must not be redirected: {path.name}")
        self._yt_dlp_version_cache: tuple[tuple[int, int], str | None] | None = None

    def ensure_runtime_dirs(self) -> None:
        """Create required persistent and staging directories if missing."""
        require_local_storage(self.data_dir, self.config_path)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        require_local_storage(self.temp_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def cleanup_stale_temp(self, max_age_seconds: int = 3600) -> int:
        """Remove orphaned files/folders inside /temp older than max_age_seconds."""
        require_local_storage(self.temp_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        cutoff = time.time() - max_age_seconds
        removed = 0

        for entry in self.temp_dir.iterdir():
            try:
                if entry.stat().st_mtime >= cutoff:
                    continue
                if entry.is_dir():
                    shutil.rmtree(entry, ignore_errors=False)
                else:
                    entry.unlink()
                removed += 1
            except OSError as exc:
                logger.warning("Could not remove stale temp item %s: %s", entry, exc)

        return removed

    def export_folder(self) -> Path:
        folder = self.base_dir / self.load_settings().slides_output_dir
        check = folder
        while True:
            if check.is_symlink() or check.is_junction():
                raise OSError("Exports must stay in the local data folder.")
            if check == self.base_dir or check == check.parent:
                break
            check = check.parent
        resolved = folder.resolve()
        if not resolved.is_relative_to(self.data_dir.resolve()):
            raise OSError("Exports must stay in the local data folder.")
        resolved.mkdir(parents=True, exist_ok=True)
        return resolved

    def clear_staging(self, folder: Path) -> None:
        """Retry transient file locks left by helpers and on-access scanners."""
        for delay in (0, 0.05, 0.2, 0.5):
            if delay:
                time.sleep(delay)
            try:
                shutil.rmtree(folder)
                return
            except FileNotFoundError:
                return
            except OSError:
                continue
        logger.error("Could not remove staging folder %s. Close file handles and restart.", folder)

    def load_settings(self) -> AppSettings:
        with self._lock:
            return self._load_settings()

    def _load_settings(self) -> AppSettings:
        """Load settings from /data/config.json, auto-creating defaults when missing or corrupt."""
        require_local_storage(self.data_dir, self.config_path)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if not self.config_path.exists():
            defaults = AppSettings()
            self.save_settings(defaults)
            return defaults

        try:
            raw_text = self.config_path.read_text(encoding="utf-8-sig")
            raw_data = json.loads(raw_text)
            if isinstance(raw_data, dict):
                # Old installs may have saved an absolute path on another drive.
                try:
                    AppSettings(slides_output_dir=raw_data.get("slides_output_dir", "./data/exports"))
                except ValidationError:
                    raw_data.pop("slides_output_dir", None)
                    logger.warning("Ignoring unsafe legacy export directory. Using data/exports.")
            return AppSettings.model_validate(raw_data)
        except (UnicodeError, json.JSONDecodeError, ValidationError) as exc:
            logger.warning(
                "Invalid or unreadable config at %s (%s); resetting to defaults.",
                self.config_path,
                exc,
            )
            backup_path = self.data_dir / "config.json.corrupt.bak"
            if backup_path.exists() or backup_path.is_symlink():
                backup_path = self.data_dir / f"config.{uuid.uuid4().hex}.corrupt.bak"
            shutil.copy2(self.config_path, backup_path)
            defaults = AppSettings()
            self.save_settings(defaults)
            return defaults

    def save_settings(self, settings: AppSettings) -> AppSettings:
        with self._lock:
            return self._save_settings(settings)

    def _save_settings(self, settings: AppSettings) -> AppSettings:
        """Atomically persist settings to /data/config.json."""
        require_local_storage(self.data_dir, self.config_path)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        tmp_path = self.data_dir / f".config.{uuid.uuid4().hex}.tmp"
        payload = json.dumps(settings.model_dump(), indent=2) + "\n"
        try:
            tmp_path.write_text(payload, encoding="utf-8")
            os.replace(tmp_path, self.config_path)
        finally:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
        return settings

    @staticmethod
    def _is_dir_writable(path: Path) -> bool:
        """Verify a directory exists and accepts writes (reliable on Windows NTFS)."""
        if not path.exists() or not path.is_dir():
            return False
        probe = path / f".ew7_write_probe_{os.getpid()}_{uuid.uuid4().hex}.tmp"
        try:
            probe.write_bytes(b"")
            probe.unlink()
            return True
        except OSError:
            if probe.exists():
                try:
                    probe.unlink()
                except OSError:
                    pass
            return False

    def _resolve_single_dir(self, configured: str, fallback_dir: Path) -> tuple[Path, bool]:
        """Resolve one configured EW7 folder, falling back to ./data/dev_ew7/* if missing."""
        target = Path(configured)
        if not target.is_absolute():
            target = self.base_dir / target

        if (target.name.casefold() == fallback_dir.name.casefold()
                and target.parent.name.casefold() == "resources"):
            try:
                # Never run a write probe through a redirected media path.
                require_local_storage(*reversed(target.parents), target)
                if target.is_dir() and not target.resolve().is_relative_to(self.base_dir / "reference_v1_1"):
                    return target, False
            except OSError:
                logger.warning("Media folder unavailable or redirected. Using the local copy.")

        require_local_storage(self.data_dir, fallback_dir.parent, fallback_dir)
        try:
            fallback_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            logger.warning("Failed to create Dev-Mode fallback directory %s: %s", fallback_dir, exc)
        return fallback_dir, True

    def is_fallback_media(self, path: Path) -> bool:
        """Report the actual delivery path even if the other media folder is missing."""
        return path.parent in (self.dev_audio_dir, self.dev_videos_dir)

    def resolve_media_dirs(self, settings: AppSettings | None = None) -> ResolvedMediaDirs:
        """Resolve Videos and Audio directories with automatic Dev-Mode fallback."""
        current = settings or self.load_settings()
        videos_dir, videos_fallback = self._resolve_single_dir(
            current.ew7_videos_dir, self.dev_videos_dir
        )
        audio_dir, audio_fallback = self._resolve_single_dir(
            current.ew7_audio_dir, self.dev_audio_dir
        )

        return ResolvedMediaDirs(
            videos_dir=videos_dir,
            audio_dir=audio_dir,
            dev_mode=videos_fallback or audio_fallback,
            ew7_videos_ok=self._is_dir_writable(videos_dir),
            ew7_audio_ok=self._is_dir_writable(audio_dir),
        )

    def check_binaries(self) -> dict[str, bool]:
        """Check presence of portable executables in /bin."""
        return {
            "yt_dlp_ok": (self.bin_dir / "yt-dlp.exe").is_file(),
            "ffmpeg_ok": (self.bin_dir / "ffmpeg.exe").is_file(),
            "deno_ok": (self.bin_dir / "deno.exe").is_file(),
        }

    def invalidate_yt_dlp_version_cache(self) -> None:
        """Clear cached yt-dlp version so the next check probes the binary."""
        self._yt_dlp_version_cache = None

    def get_yt_dlp_version(self, *, force_refresh: bool = False) -> str | None:
        """Return cached version string of portable ./bin/yt-dlp.exe (None if unavailable)."""
        yt_dlp = self.bin_dir / "yt-dlp.exe"
        if not yt_dlp.is_file():
            self._yt_dlp_version_cache = None
            return None

        try:
            st = yt_dlp.stat()
        except OSError:
            return None

        sig = (st.st_mtime_ns, st.st_size)
        if not force_refresh and self._yt_dlp_version_cache is not None:
            cached_sig, cached_ver = self._yt_dlp_version_cache
            if cached_sig == sig:
                return cached_ver

        # Skip launching tiny test stub files that cannot be valid PE executables
        if st.st_size < 1024 and not force_refresh:
            self._yt_dlp_version_cache = (sig, None)
            return None

        try:
            res = subprocess.run(
                [str(yt_dlp), "--version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=20,
                creationflags=CREATE_NO_WINDOW,
                check=False,
            )
            version = res.stdout.strip().splitlines()[0].strip() if res.returncode == 0 and res.stdout.strip() else None
        except (OSError, subprocess.SubprocessError):
            version = None

        self._yt_dlp_version_cache = (sig, version)
        return version

    def get_settings_response(self) -> SettingsResponse:
        """Return saved settings paired with active resolved directories."""
        settings = self.load_settings()
        resolved = self.resolve_media_dirs(settings)
        return SettingsResponse(
            **settings.model_dump(),
            dev_mode=resolved.dev_mode,
            active_videos_dir=str(resolved.videos_dir),
            active_audio_dir=str(resolved.audio_dir),
        )

    def get_health(self) -> HealthResponse:
        """Compute live health report across folders and /bin binaries."""
        resolved = self.resolve_media_dirs()
        binaries = self.check_binaries()
        all_ok = (
            resolved.ew7_videos_ok
            and resolved.ew7_audio_ok
            and binaries["yt_dlp_ok"]
            and binaries["ffmpeg_ok"]
            and binaries["deno_ok"]
        )
        return HealthResponse(
            status="ok" if all_ok else "degraded",
            dev_mode=resolved.dev_mode,
            ew7_videos_ok=resolved.ew7_videos_ok,
            ew7_audio_ok=resolved.ew7_audio_ok,
            yt_dlp_ok=binaries["yt_dlp_ok"],
            ffmpeg_ok=binaries["ffmpeg_ok"],
            deno_ok=binaries["deno_ok"],
            ffprobe_ok=(self.bin_dir / "ffprobe.exe").is_file(),
            yt_dlp_version=self.get_yt_dlp_version() if binaries["yt_dlp_ok"] else None,
            active_videos_dir=str(resolved.videos_dir),
            active_audio_dir=str(resolved.audio_dir),
        )
