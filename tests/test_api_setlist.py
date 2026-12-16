"""API tests for /api/setlist/parse, /run, and SSE /progress/{job_id}."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import ConfigManager
from app.main import create_app
from app.services.media_engine import MediaEngine


def _make_client(tmp_path: Path) -> tuple[TestClient, ConfigManager]:
    mgr = ConfigManager(base_dir=tmp_path)
    mgr.bin_dir.mkdir(parents=True, exist_ok=True)
    for name in ("yt-dlp.exe", "ffmpeg.exe", "ffprobe.exe", "deno.exe"):
        (mgr.bin_dir / name).write_bytes(b"stub")
    app = create_app(config_manager=mgr)
    return TestClient(app), mgr


def test_setlist_parse_endpoint_and_validation(tmp_path: Path) -> None:
    client, _mgr = _make_client(tmp_path)
    with client:
        blank = client.post("/api/setlist/parse", json={"raw_text": "   "})
        assert blank.status_code == 400
        assert "detail" in blank.json()

        # Save a vault song first to confirm offline vault matching during parse
        client.post(
            "/api/lyrics/vault",
            json={
                "title": "Way Maker",
                "artist": "Sinach",
                "raw_lyrics": "You are here moving in our midst",
            },
        )

        resp = client.post(
            "/api/setlist/parse",
            json={
                "raw_text": (
                    "[12/12/2026, 8:00 PM] Leader: Praise & Worship:\n"
                    "1. Way Maker\n"
                    "2. https://youtu.be/testvid1\n"
                )
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["song_count"] == 1
        assert body["media_count"] == 1
        assert body["items"][0]["in_vault"] is True
        assert body["items"][1]["kind"] == "media"


def test_setlist_run_and_sse_progress_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, mgr = _make_client(tmp_path)

    class FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> list[dict[str, Any]]:
            return [
                {
                    "trackName": "Goodness of God",
                    "artistName": "Bethel Music",
                    "plainLyrics": "[Chorus]\nAll my life You have been faithful\nAll my life You have been so good",
                }
            ]

    class FakeClient:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def __enter__(self) -> "FakeClient":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def get(self, _url: str, **_kwargs: Any) -> FakeResp:
            return FakeResp()

    class FakePopen:
        def __init__(self, cmd: list[str], **_kwargs: Any) -> None:
            out_tpl = Path(cmd[cmd.index("-o") + 1])
            (out_tpl.parent / "source.mp4").write_bytes(b"vid-bytes")
            self.stdout = io.StringIO("EW7PROG|100.0%| 4.0MiB/s\n")

        def wait(self) -> int:
            return 0

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        exe = Path(cmd[0]).name.lower()
        if exe == "ffprobe.exe":
            payload = {"streams": [{"codec_type": "video", "codec_name": "h264"}, {"codec_type": "audio", "codec_name": "aac"}]}
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")
        if exe == "ffmpeg.exe":
            Path(cmd[-1]).write_bytes(b"final-video")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        raise AssertionError(f"Unexpected tool: {exe}")

    monkeypatch.setattr(httpx, "Client", FakeClient)
    monkeypatch.setattr(subprocess, "Popen", FakePopen)
    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    with client:
        # Empty checked list rejected cleanly
        empty_run = client.post(
            "/api/setlist/run",
            json={"items": [{"id": "item-1", "kind": "song", "title": "Skip", "checked": False}]},
        )
        assert empty_run.status_code == 400

        start = client.post(
            "/api/setlist/run",
            json={
                "items": [
                    {"id": "item-1", "kind": "song", "title": "Goodness of God", "checked": True},
                    {
                        "id": "item-2",
                        "kind": "media",
                        "title": "Welcome Bumper",
                        "url": "https://youtu.be/bumper1",
                        "preset": "720p",
                        "loudnorm": True,
                        "checked": True,
                    },
                ]
            },
        )
        assert start.status_code == 200
        job_id = start.json()["job_id"]
        assert start.json()["total"] == 2

        events: list[dict[str, Any]] = []
        with client.stream("GET", f"/api/setlist/progress/{job_id}") as stream:
            assert stream.status_code == 200
            for line in stream.iter_lines():
                if line.startswith("data: "):
                    events.append(json.loads(line[len("data: ") :]))

        missing = client.get("/api/setlist/progress/nonexistent99")
        assert missing.status_code == 404

    final_evt = events[-1]
    assert final_evt["done"] is True
    assert final_evt["completed"] == 2
    assert final_evt["items"][0]["status"] == "done"
    assert final_evt["items"][0]["filename"] == "Goodness of God.txt"
    assert final_evt["items"][1]["status"] == "done"
    assert final_evt["items"][1]["filename"] == "Welcome Bumper.mp4"
    assert (mgr.dev_videos_dir / "Welcome Bumper.mp4").is_file()
    assert (mgr.exports_dir / "Goodness of God.txt").is_file()
    assert list(mgr.temp_dir.iterdir()) == []
