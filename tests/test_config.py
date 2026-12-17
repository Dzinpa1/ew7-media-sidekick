"""Unit tests for configuration persistence, Dev-Mode fallback, and runtime health checks."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import ConfigManager
from app.models import AppSettings


def test_load_settings_creates_default_config(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    settings = mgr.load_settings()

    assert mgr.config_path.is_file()
    assert settings.default_slide_lines == 2
    assert settings.default_video_preset == "720p"
    assert settings.default_loudnorm is True
    assert settings.default_ascii_fallback is False
    assert settings.lan_bind is False

    stored = json.loads(mgr.config_path.read_text(encoding="utf-8"))
    assert stored["default_slide_lines"] == 2
    assert stored["default_video_preset"] == "720p"


def test_save_and_reload_settings_persists(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    custom = AppSettings(
        ew7_videos_dir=str(tmp_path / "ew7_vid"),
        ew7_audio_dir=str(tmp_path / "ew7_aud"),
        slides_output_dir="./data/custom_exports",
        default_slide_lines=4,
        default_video_preset="1080p",
        default_loudnorm=False,
        default_ascii_fallback=True,
        lan_bind=True,
    )
    mgr.save_settings(custom)

    reloaded = ConfigManager(base_dir=tmp_path).load_settings()
    assert reloaded == custom


def test_dev_mode_fallback_creates_data_dev_ew7_folders(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    missing_settings = AppSettings(
        ew7_videos_dir=str(tmp_path / "does_not_exist" / "Videos"),
        ew7_audio_dir=str(tmp_path / "does_not_exist" / "Audio"),
    )
    mgr.save_settings(missing_settings)

    resolved = mgr.resolve_media_dirs()
    assert resolved.dev_mode is True
    assert resolved.videos_dir == tmp_path / "data" / "dev_ew7" / "Videos"
    assert resolved.audio_dir == tmp_path / "data" / "dev_ew7" / "Audio"
    assert resolved.videos_dir.is_dir()
    assert resolved.audio_dir.is_dir()
    assert resolved.ew7_videos_ok is True
    assert resolved.ew7_audio_ok is True


def test_real_ew7_folders_disable_dev_mode(tmp_path: Path) -> None:
    real_videos = tmp_path / "EW7" / "Resources" / "Videos"
    real_audio = tmp_path / "EW7" / "Resources" / "Audio"
    real_videos.mkdir(parents=True)
    real_audio.mkdir(parents=True)

    mgr = ConfigManager(base_dir=tmp_path)
    mgr.save_settings(
        AppSettings(ew7_videos_dir=str(real_videos), ew7_audio_dir=str(real_audio))
    )

    resolved = mgr.resolve_media_dirs()
    assert resolved.dev_mode is False
    assert resolved.videos_dir == real_videos
    assert resolved.audio_dir == real_audio
    assert resolved.ew7_videos_ok is True
    assert resolved.ew7_audio_ok is True


def test_partial_missing_folder_triggers_dev_mode_for_missing_only(tmp_path: Path) -> None:
    real_videos = tmp_path / "EW7" / "Resources" / "Videos"
    real_videos.mkdir(parents=True)

    mgr = ConfigManager(base_dir=tmp_path)
    mgr.save_settings(
        AppSettings(
            ew7_videos_dir=str(real_videos),
            ew7_audio_dir=str(tmp_path / "missing_audio"),
        )
    )

    resolved = mgr.resolve_media_dirs()
    assert resolved.dev_mode is True
    assert resolved.videos_dir == real_videos
    assert resolved.audio_dir == tmp_path / "data" / "dev_ew7" / "Audio"
    assert resolved.ew7_videos_ok is True
    assert resolved.ew7_audio_ok is True


def test_corrupt_config_recovers_safely(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    mgr.data_dir.mkdir(parents=True, exist_ok=True)
    mgr.config_path.write_text("{corrupt json!!!", encoding="utf-8")

    recovered = mgr.load_settings()
    assert recovered == AppSettings()
    assert (mgr.data_dir / "config.json.corrupt.bak").is_file()
    # Config file is now valid JSON again
    assert json.loads(mgr.config_path.read_text(encoding="utf-8"))["default_slide_lines"] == 2


def test_check_binaries_detects_yt_dlp_ffmpeg_and_deno(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    assert mgr.check_binaries() == {
        "yt_dlp_ok": False,
        "ffmpeg_ok": False,
        "deno_ok": False,
    }

    mgr.bin_dir.mkdir(parents=True)
    (mgr.bin_dir / "yt-dlp.exe").write_bytes(b"stub")
    (mgr.bin_dir / "deno.exe").write_bytes(b"stub")

    assert mgr.check_binaries() == {
        "yt_dlp_ok": True,
        "ffmpeg_ok": False,
        "deno_ok": True,
    }

    (mgr.bin_dir / "ffmpeg.exe").write_bytes(b"stub")
    health = mgr.get_health()
    assert health.yt_dlp_ok is True
    assert health.ffmpeg_ok is True
    assert health.deno_ok is True
    assert health.status == "ok"


def test_unwritable_resolved_folder_reports_folder_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    monkeypatch.setattr(ConfigManager, "_is_dir_writable", staticmethod(lambda _p: False))

    health = mgr.get_health()
    assert health.ew7_videos_ok is False
    assert health.ew7_audio_ok is False
    assert health.status == "degraded"


def test_cleanup_stale_temp_removes_old_and_keeps_recent(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    mgr.temp_dir.mkdir(parents=True, exist_ok=True)

    old_file = mgr.temp_dir / "old_orphan.tmp"
    old_file.write_text("stale", encoding="utf-8")
    old_dir = mgr.temp_dir / "old_job_123"
    old_dir.mkdir()
    (old_dir / "part.mp4").write_bytes(b"123")

    fresh_file = mgr.temp_dir / "active_job.tmp"
    fresh_file.write_text("fresh", encoding="utf-8")

    two_hours_ago = time.time() - 7200
    os.utime(old_file, (two_hours_ago, two_hours_ago))
    os.utime(old_dir, (two_hours_ago, two_hours_ago))

    removed = mgr.cleanup_stale_temp(max_age_seconds=3600)
    assert removed == 2
    assert not old_file.exists()
    assert not old_dir.exists()
    assert fresh_file.exists()


def test_app_settings_rejects_invalid_values() -> None:
    with pytest.raises(ValidationError):
        AppSettings(default_slide_lines=3)  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        AppSettings(default_video_preset="4k")  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        AppSettings(ew7_videos_dir="   ")
