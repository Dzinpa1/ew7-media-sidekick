"""Unit tests for MediaEngine: sanitization, timestamps, commands, atomic move, and cleanup."""

from __future__ import annotations

import errno
import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from app.config import ConfigManager
from app.models import MediaDownloadRequest
from app.services.media_engine import (
    MediaEngine,
    MediaEngineError,
    atomic_deliver,
    build_ffmpeg_command,
    build_ytdlp_download_command,
    extract_thumbnail,
    parse_timestamp,
    resolve_unique_destination,
    sanitize_filename,
    validate_media_url,
    validate_trim_range,
)


def _setup_manager_with_bins(tmp_path: Path) -> ConfigManager:
    mgr = ConfigManager(base_dir=tmp_path)
    mgr.bin_dir.mkdir(parents=True, exist_ok=True)
    for name in ("yt-dlp.exe", "ffmpeg.exe", "ffprobe.exe", "deno.exe"):
        (mgr.bin_dir / name).write_bytes(b"stub")
    return mgr


# --- Filename Sanitization ---


def test_sanitize_filename_strips_all_windows_illegal_chars() -> None:
    raw = 'Worship: "Way Maker" \\ Live / 2026 * Part 1? <HD> | Official...'
    clean = sanitize_filename(raw)
    for illegal in r'\/:*?"<>|':
        assert illegal not in clean
    assert not clean.endswith(".")
    assert not clean.endswith(" ")
    assert clean == "Worship Way Maker Live 2026 Part 1 HD Official"


def test_sanitize_filename_preserves_ghanaian_utf8_and_caps_120() -> None:
    twi = "Yɛda W'ase Ɔhene Ŋkɔmɔ " + ("A" * 150) + " . ."
    clean = sanitize_filename(twi)
    assert "Yɛda W'ase Ɔhene Ŋkɔmɔ" in clean
    assert len(clean) <= 120
    assert not clean.endswith(".")
    assert not clean.endswith(" ")


def test_sanitize_filename_guards_reserved_windows_names_and_empty() -> None:
    assert sanitize_filename("CON") == "CON_media"
    assert sanitize_filename("nul.") == "nul_media"
    assert sanitize_filename("   ... /:*?\"<>|   ") == "media_download"


# --- URL & Timestamp Validation ---


def test_validate_media_url_accepts_http_and_rejects_invalid() -> None:
    assert validate_media_url("https://www.youtube.com/watch?v=abc123") == (
        "https://www.youtube.com/watch?v=abc123"
    )
    for bad in ("", "   ", "ftp://example.com/a", "file:///C:/test.mp4", "not a url", "https://bad host/x"):
        with pytest.raises(MediaEngineError) as exc_info:
            validate_media_url(bad)
        assert exc_info.value.status_code == 422


def test_parse_timestamp_and_trim_range() -> None:
    assert parse_timestamp(None) is None
    assert parse_timestamp("  ") is None
    assert parse_timestamp("01:30") == 90.0
    assert parse_timestamp("1:02:05") == 3725.0
    assert parse_timestamp("00:05.5") == 5.5

    start, end = validate_trim_range("00:30", "02:00")
    assert start == 30.0
    assert end == 120.0

    for bad in ("-01:00", "1:65", "01:60:00", "abc", "90"):
        with pytest.raises(MediaEngineError):
            parse_timestamp(bad)

    with pytest.raises(MediaEngineError):
        validate_trim_range("02:00", "01:00")
    with pytest.raises(MediaEngineError):
        validate_trim_range("01:00", "01:00")


# --- Thumbnail Fallback ---


def test_extract_thumbnail_falls_back_to_last_thumbnails_entry() -> None:
    assert extract_thumbnail({"thumbnail": "https://img.test/top.jpg", "thumbnails": []}) == (
        "https://img.test/top.jpg"
    )
    entry = {
        "thumbnail": None,
        "thumbnails": [
            {"url": "https://img.test/low.jpg"},
            {"url": "https://img.test/high.jpg"},
        ],
    }
    assert extract_thumbnail(entry) == "https://img.test/high.jpg"
    assert extract_thumbnail({}) is None


# --- Portable Command Construction ---


def test_build_ytdlp_download_command_uses_portable_bin_and_h264_aac(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    out_tpl = tmp_path / "temp" / "job1" / "source.%(ext)s"

    cmd_720 = build_ytdlp_download_command(bin_dir, "https://youtu.be/abc", "720p", out_tpl)
    assert cmd_720[0] == str(bin_dir / "yt-dlp.exe")
    assert "--ffmpeg-location" in cmd_720
    assert cmd_720[cmd_720.index("--ffmpeg-location") + 1] == str(bin_dir)
    assert "--js-runtimes" in cmd_720
    assert cmd_720[cmd_720.index("--js-runtimes") + 1] == f"deno:{bin_dir / 'deno.exe'}"
    assert "--no-playlist" in cmd_720
    fmt = cmd_720[cmd_720.index("-f") + 1]
    assert "height<=720" in fmt and "avc1" in fmt and "mp4a" in fmt
    assert "--merge-output-format" in cmd_720

    cmd_1080 = build_ytdlp_download_command(bin_dir, "https://youtu.be/abc", "1080p", out_tpl)
    assert "height<=1080" in cmd_1080[cmd_1080.index("-f") + 1]

    cmd_mp3 = build_ytdlp_download_command(bin_dir, "https://youtu.be/abc", "mp3", out_tpl)
    assert cmd_mp3[cmd_mp3.index("-f") + 1] == "bestaudio/best"


def test_build_ffmpeg_command_fast_copy_and_reencode_paths(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    src = tmp_path / "in.mp4"
    dst = tmp_path / "out.mp4"

    # Fast live-service path: already h264, no trim, loudnorm ON -> -c:v copy + loudnorm audio
    cmd_fast = build_ffmpeg_command(
        bin_dir, src, dst, "720p", video_codec="h264", audio_codec="aac", loudnorm=True
    )
    assert cmd_fast[0] == str(bin_dir / "ffmpeg.exe")
    assert cmd_fast[cmd_fast.index("-c:v") + 1] == "copy"
    assert "-af" in cmd_fast
    assert "loudnorm" in cmd_fast[cmd_fast.index("-af") + 1]
    assert cmd_fast[cmd_fast.index("-c:a") + 1] == "aac"
    assert "-movflags" in cmd_fast and "+faststart" in cmd_fast

    # Fast stream copy when already h264 + aac, no trim, loudnorm OFF
    cmd_copy_all = build_ffmpeg_command(
        bin_dir, src, dst, "720p", video_codec="h264", audio_codec="aac", loudnorm=False
    )
    assert cmd_copy_all[cmd_copy_all.index("-c:v") + 1] == "copy"
    assert cmd_copy_all[cmd_copy_all.index("-c:a") + 1] == "copy"

    # Non-H.264 (VP9) -> must re-encode to libx264 veryfast crf 23 yuv420p
    cmd_vp9 = build_ffmpeg_command(
        bin_dir, src, dst, "720p", video_codec="vp9", audio_codec="opus", loudnorm=True
    )
    assert cmd_vp9[cmd_vp9.index("-vf") + 1] == "pad=ceil(iw/2)*2:ceil(ih/2)*2"
    assert cmd_vp9[cmd_vp9.index("-c:v") + 1] == "libx264"
    assert cmd_vp9[cmd_vp9.index("-preset") + 1] == "veryfast"
    assert cmd_vp9[cmd_vp9.index("-crf") + 1] == "23"
    assert cmd_vp9[cmd_vp9.index("-pix_fmt") + 1] == "yuv420p"

    # Trimmed H.264 -> re-encode for clean cut + exact -ss and -t duration
    cmd_trim = build_ffmpeg_command(
        bin_dir, src, dst, "1080p", video_codec="h264", audio_codec="aac",
        start_sec=60.0, end_sec=150.0, loudnorm=False
    )
    assert cmd_trim[cmd_trim.index("-ss") + 1] == "00:01:00"
    assert cmd_trim[cmd_trim.index("-t") + 1] == "00:01:30"
    assert cmd_trim[cmd_trim.index("-c:v") + 1] == "libx264"

    # MP3 preset
    cmd_mp3 = build_ffmpeg_command(
        bin_dir, src, tmp_path / "out.mp3", "mp3", start_sec=10.0, end_sec=40.0, loudnorm=True
    )
    assert "-vn" in cmd_mp3
    assert cmd_mp3[cmd_mp3.index("-c:a") + 1] == "libmp3lame"
    assert "-af" in cmd_mp3


# --- Atomic Delivery, Collision Numbering & Cross-Drive Cleanup ---


def test_collision_safe_atomic_deliver_never_overwrites(tmp_path: Path) -> None:
    dest_dir = tmp_path / "Videos"
    dest_dir.mkdir()

    src1 = tmp_path / "s1.mp4"
    src1.write_bytes(b"first")
    p1 = atomic_deliver(src1, dest_dir, "Amazing Grace", ".mp4")
    assert p1.name == "Amazing Grace.mp4"
    assert p1.read_bytes() == b"first"

    src2 = tmp_path / "s2.mp4"
    src2.write_bytes(b"second")
    p2 = atomic_deliver(src2, dest_dir, "Amazing Grace", ".mp4")
    assert p2.name == "Amazing Grace (2).mp4"
    assert p2.read_bytes() == b"second"
    assert p1.read_bytes() == b"first"

    assert resolve_unique_destination(dest_dir, "Amazing Grace", ".mp4").name == (
        "Amazing Grace (3).mp4"
    )


def test_cross_drive_atomic_deliver_and_cleanup_on_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest_dir = tmp_path / "Videos"
    dest_dir.mkdir()
    src = tmp_path / "staged.mp4"
    src.write_bytes(b"video-data")

    from app.services import media_engine
    real_replace = media_engine._publish_new
    calls = {"count": 0}

    def fake_replace_exdev_once(a: Any, b: Any) -> None:
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        real_replace(a, b)

    monkeypatch.setattr(media_engine, "_publish_new", fake_replace_exdev_once)
    delivered = atomic_deliver(src, dest_dir, "Cross Drive Song", ".mp4")
    assert delivered.name == "Cross Drive Song.mp4"
    assert delivered.read_bytes() == b"video-data"
    assert list(dest_dir.glob("*.ew7tmp")) == []

    # Simulate failure during cross-drive replace -> .ew7tmp must be cleaned up
    src2 = tmp_path / "staged2.mp4"
    src2.write_bytes(b"video-data-2")

    def fake_replace_always_fail(a: Any, b: Any) -> None:
        if str(a) == str(src2):
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        raise PermissionError("Target locked")

    monkeypatch.setattr(media_engine, "_publish_new", fake_replace_always_fail)
    with pytest.raises(PermissionError):
        atomic_deliver(src2, dest_dir, "Locked Song", ".mp4")
    assert list(dest_dir.glob("*.ew7tmp")) == []


# --- Full Pipeline Atomic Staging & Temp Cleanup (Success & Failure) ---


def test_pipeline_success_moves_atomically_and_cleans_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = _setup_manager_with_bins(tmp_path)
    engine = MediaEngine(mgr)

    class FakePopen:
        def __init__(self, cmd: list[str], **_kwargs: Any) -> None:
            out_tpl = Path(cmd[cmd.index("-o") + 1])
            source_file = out_tpl.parent / "source.mp4"
            source_file.write_bytes(b"raw-download")
            self.stdout = io.StringIO(
                "EW7PROG| 42.5%| 3.2MiB/s\nEW7PROG|100.0%| 4.1MiB/s\n"
            )

        def wait(self) -> int:
            return 0

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        exe = Path(cmd[0]).name.lower()
        if exe == "ffprobe.exe":
            payload = {"streams": [{"codec_type": "video", "codec_name": "h264"}, {"codec_type": "audio", "codec_name": "aac"}]}
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")
        if exe == "ffmpeg.exe":
            Path(cmd[-1]).write_bytes(b"optimized-mp4")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        raise AssertionError(f"Unexpected executable: {exe}")

    monkeypatch.setattr(subprocess, "Popen", FakePopen)
    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    req = MediaDownloadRequest(
        url="https://www.youtube.com/watch?v=xyz123",
        preset="720p",
        loudnorm=True,
        title_override="Yɛda W'ase: Live | 2026",
    )
    job = engine.start_download_job(req)

    with job.condition:
        job.condition.wait_for(lambda: job.done, timeout=5.0)

    assert job.done is True
    assert job.event.status == "Ready in EasyWorship!"
    assert job.event.percent == 100.0
    assert job.event.error is None
    assert job.event.filename == "Yɛda W'ase Live 2026.mp4"

    delivered = mgr.dev_videos_dir / "Yɛda W'ase Live 2026.mp4"
    assert delivered.is_file()
    assert delivered.read_bytes() == b"optimized-mp4"
    # ./temp/<job_id>/ must be completely cleaned up
    assert list(mgr.temp_dir.iterdir()) == []


def test_pipeline_failure_cleans_temp_and_leaves_ew7_clean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = _setup_manager_with_bins(tmp_path)
    engine = MediaEngine(mgr)

    class FailingPopen:
        def __init__(self, cmd: list[str], **_kwargs: Any) -> None:
            out_tpl = Path(cmd[cmd.index("-o") + 1])
            (out_tpl.parent / "source.mp4.part").write_bytes(b"partial")
            self.stdout = io.StringIO("ERROR: Video unavailable\n")

        def wait(self) -> int:
            return 1

    monkeypatch.setattr(subprocess, "Popen", FailingPopen)

    req = MediaDownloadRequest(
        url="https://www.youtube.com/watch?v=broken99",
        preset="mp3",
        title_override="Broken Song",
    )
    job = engine.start_download_job(req)

    with job.condition:
        job.condition.wait_for(lambda: job.done, timeout=5.0)

    assert job.done is True
    assert job.event.status == "Error"
    assert job.event.error and "Video unavailable" in job.event.error
    assert job.event.filename is None
    assert list(mgr.dev_audio_dir.iterdir()) == []
    assert list(mgr.temp_dir.iterdir()) == []
