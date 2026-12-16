"""Tests for 1-click yt-dlp updater (/api/settings/update-ytdlp) and 409 active-job guards."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import ConfigManager
from app.main import create_app
from app.services.media_engine import JobState, MediaEngine
from app.services.setlist_engine import SetlistBatchState


def _make_client(tmp_path: Path, with_ytdlp: bool = True) -> tuple[TestClient, ConfigManager, Any]:
    mgr = ConfigManager(base_dir=tmp_path)
    if with_ytdlp:
        mgr.bin_dir.mkdir(parents=True, exist_ok=True)
        (mgr.bin_dir / "yt-dlp.exe").write_bytes(b"stub")
        (mgr.bin_dir / "ffmpeg.exe").write_bytes(b"stub")
        (mgr.bin_dir / "deno.exe").write_bytes(b"stub")
    app = create_app(config_manager=mgr)
    return TestClient(app), mgr, app


def test_update_ytdlp_updated_and_refreshes_cached_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, mgr, _app = _make_client(tmp_path)
    versions = iter(["2026.11.01", "2026.12.16", "2026.12.16"])

    monkeypatch.setattr(
        ConfigManager,
        "get_yt_dlp_version",
        lambda self, force_refresh=False: next(versions, "2026.12.16"),
    )

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        assert cmd[-1] == "-U"
        return subprocess.CompletedProcess(
            cmd,
            0,
            stdout="Updating to 2026.12.16 ...\nUpdated yt-dlp to 2026.12.16",
            stderr="",
        )

    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    with client:
        resp = client.post("/api/settings/update-ytdlp")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "updated"
    assert body["old_version"] == "2026.11.01"
    assert body["new_version"] == "2026.12.16"
    assert "2026.12.16" in body["message"]
    assert mgr.bin_dir.is_dir()


def test_update_ytdlp_up_to_date(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, _mgr, _app = _make_client(tmp_path)
    monkeypatch.setattr(
        ConfigManager, "get_yt_dlp_version", lambda self, force_refresh=False: "2026.12.12"
    )

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            cmd,
            0,
            stdout="yt-dlp is up to date (stable@2026.12.12)",
            stderr="",
        )

    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    with client:
        resp = client.post("/api/settings/update-ytdlp")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "up_to_date"
    assert body["old_version"] == "2026.12.12"
    assert body["new_version"] == "2026.12.12"


def test_update_ytdlp_offline_cleans_partial_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, mgr, _app = _make_client(tmp_path)
    monkeypatch.setattr(
        ConfigManager, "get_yt_dlp_version", lambda self, force_refresh=False: "2026.12.12"
    )

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        # Simulate yt-dlp leaving behind a partial update file before failing offline
        (mgr.bin_dir / "yt-dlp.exe.new").write_bytes(b"partial")
        (mgr.bin_dir / "yt-dlp.exe.part").write_bytes(b"partial")
        return subprocess.CompletedProcess(
            cmd,
            1,
            stdout="",
            stderr="ERROR: Unable to download latest version: <urlopen error [Errno 11001] getaddrinfo failed>",
        )

    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    with client:
        resp = client.post("/api/settings/update-ytdlp")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "offline"
    assert not (mgr.bin_dir / "yt-dlp.exe.new").exists()
    assert not (mgr.bin_dir / "yt-dlp.exe.part").exists()
    assert (mgr.bin_dir / "yt-dlp.exe").is_file()


def test_update_ytdlp_refuses_409_during_active_download_or_batch(tmp_path: Path) -> None:
    client, _mgr, app = _make_client(tmp_path)

    # 1. Active media download job -> HTTP 409
    active_dl = JobState(job_id="active1", done=False)
    app.state.media_engine._jobs["active1"] = active_dl
    with client:
        resp_dl = client.post("/api/settings/update-ytdlp")
    assert resp_dl.status_code == 409
    assert "running" in resp_dl.json()["detail"].lower()
    active_dl.done = True

    # 2. Active setlist batch -> HTTP 409
    active_batch = SetlistBatchState(job_id="batch1", items=[], done=False)
    app.state.setlist_engine._batches["batch1"] = active_batch
    with client:
        resp_batch = client.post("/api/settings/update-ytdlp")
    assert resp_batch.status_code == 409
    assert "running" in resp_batch.json()["detail"].lower()


def test_update_ytdlp_missing_binary_returns_503(tmp_path: Path) -> None:
    client, _mgr, _app = _make_client(tmp_path, with_ytdlp=False)
    with client:
        resp = client.post("/api/settings/update-ytdlp")
    assert resp.status_code == 503
    assert "yt-dlp.exe" in resp.json()["detail"]
