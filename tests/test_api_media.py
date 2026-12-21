"""API tests for /api/media/search, /inspect, /download, and SSE /progress/{job_id}."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import ConfigManager
from app.main import create_app
from app.services.media_engine import MediaEngine


def _make_client(tmp_path: Path, with_bins: bool = True) -> tuple[TestClient, ConfigManager]:
    mgr = ConfigManager(base_dir=tmp_path)
    if with_bins:
        mgr.bin_dir.mkdir(parents=True, exist_ok=True)
        for name in ("yt-dlp.exe", "ffmpeg.exe", "ffprobe.exe", "deno.exe"):
            (mgr.bin_dir / name).write_bytes(b"stub")
    app = create_app(config_manager=mgr)
    return TestClient(app), mgr


def test_media_search_returns_top_results_with_thumbnail_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _mgr = _make_client(tmp_path)

    fake_lines = "\n".join(
        [
            json.dumps(
                {
                    "id": "vid1",
                    "title": "Way Maker - Sinach (Official)",
                    "channel": "Sinach",
                    "duration": 325,
                    "thumbnails": [
                        {"url": "https://img.test/v1_small.jpg"},
                        {"url": "https://img.test/v1_large.jpg"},
                    ],
                }
            ),
            json.dumps(
                {
                    "id": "vid2",
                    "title": "Aseda - Nacee",
                    "uploader": "Nacee Official",
                    "duration": 290,
                    "thumbnail": "https://img.test/v2.jpg",
                    "webpage_url": "https://www.youtube.com/watch?v=vid2",
                }
            ),
        ]
    )

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        assert "--flat-playlist" in cmd
        assert "--js-runtimes" in cmd
        assert any(arg.startswith("ytsearch5:") for arg in cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=fake_lines, stderr="")

    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    with client:
        resp = client.get("/api/media/search", params={"q": "Way Maker"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["query"] == "Way Maker"
    assert len(body["results"]) == 2
    assert body["results"][0]["thumbnail"] == "https://img.test/v1_large.jpg"
    assert body["results"][0]["duration_text"] == "5:25"
    assert body["results"][0]["url"] == "https://www.youtube.com/watch?v=vid1"
    assert body["results"][1]["channel"] == "Nacee Official"


def test_media_search_empty_query_and_missing_binaries(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path, with_bins=True)
    with client:
        resp = client.get("/api/media/search", params={"q": "   "})
    assert resp.status_code == 400
    assert "detail" in resp.json()

    client_no_bins, _ = _make_client(tmp_path / "nobin", with_bins=False)
    with client_no_bins:
        resp2 = client_no_bins.get("/api/media/search", params={"q": "hymns"})
    assert resp2.status_code == 503
    assert "yt-dlp.exe" in resp2.json()["detail"]


def test_media_inspect_valid_and_invalid_urls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _mgr = _make_client(tmp_path)

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        payload = {
            "title": "Awesome God: Live | Accra?",
            "channel": "IPHC Choir",
            "duration": 245,
            "thumbnail": "https://img.test/accra.jpg",
            "webpage_url": "https://www.youtube.com/watch?v=accra1",
        }
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")

    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    with client:
        bad = client.post("/api/media/inspect", json={"url": "not-a-valid-url"})
        assert bad.status_code == 422
        assert "detail" in bad.json()

        good = client.post(
            "/api/media/inspect",
            json={"url": "https://www.youtube.com/watch?v=accra1"},
        )
        assert good.status_code == 200
        data = good.json()
        assert data["title"] == "Awesome God: Live | Accra?"
        assert data["sanitized_filename"] == "Awesome God Live Accra"
        assert data["duration_text"] == "4:05"


def test_media_download_and_sse_progress_stream_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, mgr = _make_client(tmp_path)

    class FakePopen:
        def __init__(self, cmd: list[str], **_kwargs: Any) -> None:
            out_tpl = Path(cmd[cmd.index("-o") + 1])
            (out_tpl.parent / "source.mp4").write_bytes(b"source-bytes")
            self.stdout = io.StringIO(
                "EW7PROG| 50.0%| 2.5MiB/s\nEW7PROG|100.0%| 3.0MiB/s\n"
            )

        def wait(self) -> int:
            return 0

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        exe = Path(cmd[0]).name.lower()
        if exe == "ffprobe.exe":
            payload = {"streams": [{"codec_type": "video", "codec_name": "h264"}, {"codec_type": "audio", "codec_name": "aac"}]}
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")
        if exe == "ffmpeg.exe":
            Path(cmd[-1]).write_bytes(b"final-mp4-bytes")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        raise AssertionError(f"Unexpected tool: {exe}")

    monkeypatch.setattr(subprocess, "Popen", FakePopen)
    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    with client:
        start_resp = client.post(
            "/api/media/download",
            json={
                "url": "https://www.youtube.com/watch?v=abc123",
                "preset": "720p",
                "start_time": "00:10",
                "end_time": "01:10",
                "loudnorm": True,
                "title_override": "Sunday Rescue Song",
            },
        )
        assert start_resp.status_code == 200
        job_id = start_resp.json()["job_id"]

        events: list[dict[str, Any]] = []
        with client.stream("GET", f"/api/media/progress/{job_id}") as stream:
            assert stream.status_code == 200
            for line in stream.iter_lines():
                if line.startswith("data: "):
                    events.append(json.loads(line[len("data: ") :]))

    statuses = [e["status"] for e in events]
    assert "Downloading" in statuses
    assert "Optimizing for EW7" in statuses
    assert statuses[-1] == "Ready in EasyWorship!"
    assert events[-1]["percent"] == 100.0
    assert events[-1]["filename"] == "Sunday Rescue Song.mp4"
    assert events[-1]["local_fallback"] is True
    assert events[-1]["error"] is None
    assert (mgr.dev_videos_dir / "Sunday Rescue Song.mp4").is_file()
    assert list(mgr.temp_dir.iterdir()) == []


def test_media_download_validation_and_unknown_job_404(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path)
    with client:
        bad_ts = client.post(
            "/api/media/download",
            json={
                "url": "https://www.youtube.com/watch?v=abc123",
                "preset": "720p",
                "start_time": "02:00",
                "end_time": "01:00",
            },
        )
        assert bad_ts.status_code == 422
        assert "End timestamp" in bad_ts.json()["detail"]

        missing = client.get("/api/media/progress/nonexistent99")
        assert missing.status_code == 404
        assert "detail" in missing.json()
