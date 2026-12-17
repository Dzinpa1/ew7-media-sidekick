"""Regression tests for the second booth reliability audit."""

import os
import sqlite3
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import ConfigManager
from app.database import SongsVault
from app.main import create_app
from app.models import AppSettings, SetlistItem
from app.services import media_engine as media


@pytest.fixture
def booth(tmp_path):
    manager = ConfigManager(tmp_path)
    app = create_app(manager)
    with TestClient(app) as client:
        yield manager, app.state, client
    assert not list(manager.temp_dir.iterdir())


def test_lan_secret_stays_out_of_windowless_log(tmp_path, capsys):
    manager = ConfigManager(tmp_path)
    manager.save_settings(AppSettings(lan_bind=True))
    app = create_app(manager)
    with TestClient(app) as client:
        password = client.get("/api/settings/lan-info").json()["password"]
        assert password
        out, err = capsys.readouterr()
        assert password not in out + err
    assert app.state.lan_password is None


def test_sse_repeat_terminal_snapshot(booth):
    _, state, client = booth
    job = media.JobState("finished")
    state.media_engine._jobs[job.job_id] = job
    job.push("Error", error="Check media", done=True)
    replay = client.get("/api/media/progress/finished", headers={"Last-Event-ID": "1"})
    assert replay.text.count("data:") == 1
    assert "Check media" in replay.text and "id: 1" in replay.text


def test_update_restore_failure_reports_recovery_copy(booth, monkeypatch):
    mgr, state, client = booth
    mgr.bin_dir.mkdir()
    exe = mgr.bin_dir / "yt-dlp.exe"
    exe.write_bytes(b"working")

    def interrupted(*a, **kw):
        exe.write_bytes(b"broken")
        raise media.MediaEngineError("Interrupted", 504)

    old_replace = os.replace

    def locked(src, dest):
        if dest == exe:
            raise PermissionError
        old_replace(src, dest)

    monkeypatch.setattr(state.media_engine, "_run_subprocess", interrupted)
    monkeypatch.setattr(mgr, "get_yt_dlp_version", lambda **kw: "old")
    monkeypatch.setattr(os, "replace", locked)
    response = client.post("/api/settings/update-ytdlp")
    backup, = mgr.bin_dir.glob(".recovery-*.bak")
    assert backup.read_bytes() == b"working"
    assert response.status_code == 503 and backup.name in response.json()["detail"]
    assert not state.media_engine._update_lock.locked()


@pytest.mark.parametrize("component", ["vault.db-wal", "vault.db-shm", "NUL.txt", "templates.", " .. ", "config.json"])
def test_reserved_export_folders(component):
    with pytest.raises(ValidationError):
        AppSettings(slides_output_dir=f"data/{component}/Sunday")


@pytest.mark.parametrize("suffix", ["", "-wal", "-shm", "-journal"])
def test_vault_rechecks_files_before_open(tmp_path, suffix):
    path = tmp_path / "vault.db"
    vault = SongsVault(path)
    unrelated = tmp_path / "unrelated"
    unrelated.write_bytes(b"untouched")
    slot = path.with_name(path.name + suffix)
    slot.unlink(missing_ok=True)
    slot.hardlink_to(unrelated)
    with pytest.raises(OSError):
        vault.count_songs()
    assert unrelated.read_bytes() == b"untouched"


def test_missing_vault_not_silently_recreated(booth):
    mgr, _, client = booth
    path = mgr.data_dir / "vault.db"
    path.rename(path.with_suffix(".saved"))
    assert client.get("/api/lyrics/vault/count").status_code == 503
    assert not path.exists()


def test_database_failure_is_actionable(booth, monkeypatch):
    _, state, client = booth

    def broken():
        raise sqlite3.DatabaseError("private detail")

    monkeypatch.setattr(state.vault, "count_songs", broken)
    result = client.get("/api/lyrics/vault/count")
    assert result.status_code == 503
    assert "private detail" not in result.text


def test_oversized_stream_has_consistent_status(booth, monkeypatch):
    _, _, client = booth
    monkeypatch.setattr("app.boundary.MAX_BODY", 16)
    response = client.post("/api/lyrics/format", content=iter([b'{"raw_lyrics":"', b'example"}']),
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 413
    assert response.json()["detail"]


def test_cancel_stalled_media_and_reap(booth, monkeypatch):
    mgr, state, client = booth
    engine = state.media_engine
    monkeypatch.setattr(engine, "_require_binaries", lambda **kw: None)
    ready = threading.Event()
    real_popen = subprocess.Popen
    processes = []

    def launch(cmd, **options):
        if "-o" not in cmd:
            return real_popen(cmd, **options)
        Path(cmd[cmd.index("-o") + 1]).with_name("source.mp4.part").touch()
        processes.append(real_popen([sys.executable, "-c", "import time; time.sleep(5)"], **options))
        ready.set()
        return processes[0]

    monkeypatch.setattr(subprocess, "Popen", launch)
    result = client.post("/api/media/download", json={"url": "https://example.org/test", "title_override": "Ɛ"})
    job_id = result.json()["job_id"]
    assert ready.wait(2)
    cancel = f"/api/media/cancel/{job_id}"
    assert client.post(cancel).status_code == 202
    stream = client.get(f"/api/media/progress/{job_id}").text
    assert '"status":"Cancelled"' in stream
    assert processes[0].poll() is not None
    assert client.post(cancel).status_code == 409
    assert client.post("/api/media/cancel/unknown").status_code == 404
    assert not list(mgr.dev_videos_dir.iterdir())
    assert not engine.has_active_jobs()


def test_batch_stop_keeps_completed_song(booth, monkeypatch):
    _, state, client = booth
    started = threading.Event()
    release = threading.Event()

    def song(item, result, vault_only):
        started.set()
        assert release.wait(3)
        result.status = "done"

    engine = state.setlist_engine
    monkeypatch.setattr(engine, "_process_song_item", song)
    batch = engine.start_batch([SetlistItem(id=str(i), kind="song", title="Twi") for i in range(3)])
    try:
        assert started.wait(2)
        assert client.post(f"/api/setlist/cancel/{batch.job_id}").status_code == 202
    finally:
        release.set()
    events = client.get(f"/api/setlist/progress/{batch.job_id}").text
    assert '"status":"cancelled"' in events
    assert batch.completed == 1
    assert [i.status for i in batch.items] == ["done", "cancelled", "cancelled"]


def test_no_overwrite_when_file_appears_during_publish(tmp_path, monkeypatch):
    src = tmp_path / "source"
    src.write_bytes(b"new")
    real_select = media.resolve_unique_destination
    existing = tmp_path / "Mɛkra.mp4"

    def race(*args):
        dest = real_select(*args)
        if dest == existing:
            dest.write_bytes(b"original")
        return dest

    monkeypatch.setattr(media, "resolve_unique_destination", race)
    delivered = media.atomic_deliver(src, tmp_path, "Mɛkra", ".mp4")
    assert existing.read_bytes() == b"original"
    assert delivered.name == "Mɛkra (2).mp4" and delivered.read_bytes() == b"new"


def test_timeout_capture_helper(booth):
    _, state, _ = booth
    with pytest.raises(media.MediaEngineError) as err:
        state.media_engine._run_subprocess([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.1)
    assert err.value.status_code == 504


def test_stale_pid_does_not_trigger_process_kill(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from app import desktop

    pid = tmp_path / "sidekick.pid"
    pid.write_text("4242", encoding="utf-8")
    dll = Mock()
    dll.user32.FindWindowW.return_value = None
    monkeypatch.setattr(desktop.ctypes, "windll", dll, raising=False)
    monkeypatch.setattr(desktop, "os", SimpleNamespace(name="nt"))
    run = Mock()
    monkeypatch.setattr(desktop.subprocess, "run", run)
    assert not desktop.request_graceful_stop(tmp_path)
    run.assert_not_called()
    assert pid.read_text(encoding="utf-8") == "4242"


def test_busy_stop_returns_failure(tmp_path, monkeypatch):
    from app import desktop

    monkeypatch.setattr(desktop, "request_graceful_stop", lambda *a, **kw: False)
    assert desktop.main(["--stop", "--base-dir", str(tmp_path)]) == 1


def test_desktop_rejects_linked_pid_and_log(tmp_path):
    from app import desktop

    original = tmp_path / "original"
    original.write_bytes(b"keep")
    (tmp_path / "sidekick.pid").hardlink_to(original)
    (tmp_path / "sidekick.log").hardlink_to(original)
    with pytest.raises(OSError):
        desktop.write_pid_file(tmp_path)
    with pytest.raises(OSError):
        desktop.configure_desktop_logging(tmp_path)
    assert original.read_bytes() == b"keep"


def test_pdf_stops_reading_at_limit(booth, monkeypatch):
    from types import SimpleNamespace
    from app.services import slide_generator as slides

    _, state, _ = booth
    pages = [SimpleNamespace(extract_text=lambda: "a" * 100001),
             SimpleNamespace(extract_text=lambda: pytest.fail("should stop at limit"))]
    monkeypatch.setattr(slides.pypdf, "PdfReader", lambda stream: SimpleNamespace(pages=pages))
    with pytest.raises(slides.SlideGeneratorError, match="shorter"):
        state.slide_service.extract_pdf_text(b"test")


def test_unreadable_corrections_preserved(booth):
    mgr, _, client = booth
    file = mgr.data_dir / "corrections.txt"
    file.write_bytes(b"\xff")
    assert client.get("/api/slides/corrections").status_code == 422
    assert file.read_bytes() == b"\xff"


def test_vault_wal_unicode_and_snapshot(tmp_path):
    database = tmp_path / "Mɛkra # % ŋ ɔ" / "vault.db"
    vault = SongsVault(database)
    conn = sqlite3.connect(database)
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        conn.execute("BEGIN")
        assert conn.execute("SELECT count(*) FROM songs").fetchone()[0] == 0
        vault.upsert_song(title="Ɛyɛ", raw_lyrics="Mɛkra\n\nƆhene ŋ")
        assert conn.execute("SELECT count(*) FROM songs").fetchone()[0] == 0
        conn.rollback()
        assert conn.execute("SELECT raw_lyrics FROM songs").fetchone()[0] == "Mɛkra\n\nƆhene ŋ"
    finally:
        conn.close()


def test_setlist_long_media_label(booth):
    _, _, client = booth
    result = client.post("/api/setlist/parse", json={"raw_text": "x" * 301 + " https://example.org/song"})
    assert result.status_code == 422 and "300" in result.json()["detail"]


def test_media_result_reports_actual_destination():
    job = media.JobState("file")
    job.push("Ready in EasyWorship!", done=True, destination="Resources/Audio", filename="Mɛkra.mp3")
    assert job.history[-1].destination == "Resources/Audio"


def test_oversized_format_request(booth):
    _, _, client = booth
    assert client.post("/api/lyrics/format", json={"raw_lyrics": "a" * 60001}).status_code == 422


def test_paired_clients_receive_read_only_settings(tmp_path, monkeypatch):
    import base64

    manager = ConfigManager(tmp_path)
    manager.save_settings(AppSettings(lan_bind=True))
    app = create_app(manager)
    monkeypatch.setattr("app.routers.settings.get_lan_ipv4_addresses", lambda: ["192.168.1.5"])
    with TestClient(app, base_url="http://localhost:8050", client=("127.0.0.1", 4000)) as local:
        assert local.get("/api/settings").json()["can_manage"]
        info = local.get("/api/settings/lan-info").json()
        assert info["lan_urls"] == ["http://192.168.1.5:8050"]
        token = base64.b64encode(f"booth:{info['password']}".encode()).decode()
        paired = TestClient(app, base_url=info["lan_urls"][0], client=("192.168.1.8", 5555))
        try:
            paired.headers["Authorization"] = f"Basic {token}"
            assert not paired.get("/api/settings").json()["can_manage"]
            assert paired.post("/api/settings", json={}).status_code == 403
            assert paired.get("/api/settings/lan-info").status_code == 403
        finally:
            paired.close()
