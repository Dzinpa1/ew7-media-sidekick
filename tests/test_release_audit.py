"""Cross-workflow regression tests for the Windows release candidate."""

import asyncio
import ctypes
import json
import shutil
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import desktop, main
from app.boundary import BoothBoundary
from app.config import ConfigManager
from app.database import SongConflict, SongsVault
from app.models import AppSettings, LyricsExportRequest, SetlistItem, SetlistItemResult, VaultSongSaveRequest
from app.services.media_engine import MediaEngine
from app.services.slide_generator import SlideGeneratorError, SlideGeneratorService, validate_template_file


def test_ready_marker_and_no_tool_launch_on_tray_open(tmp_path, monkeypatch):
    runner = desktop.SidekickServerRunner(tmp_path)
    monkeypatch.setattr(runner.manager, "get_yt_dlp_version", lambda: pytest.fail("blocked the tray"))
    with TestClient(runner.app) as client:
        response = client.get("/api/ready")
        assert response.status_code == 204 and response.content == b""
        assert response.headers["x-sidekick-ready"] == "ew7-v1"
        assert response.headers["cache-control"] == "no-store"
        assert "Local Fallback" in runner.status_label()


@pytest.mark.parametrize("status,marker", [(200, None), (200, "ew7-v1"), (204, "other"), (204, None)])
def test_unrelated_listeners_never_count_as_ready(monkeypatch, status, marker):
    conn = Mock()
    resp = Mock(status=status)
    resp.getheader.return_value = marker
    conn.getresponse.return_value = closing(resp)
    monkeypatch.setattr(desktop.http.client, "HTTPConnection", lambda *a, **kw: conn)
    assert not desktop.is_server_healthy()
    resp.read.assert_not_called()
    conn.close.assert_called_once()
    resp.close.assert_called_once()


def test_duplicate_desktop_does_not_open_unready_port(tmp_path, monkeypatch):
    monkeypatch.setattr(desktop, "configure_desktop_logging", Mock())
    monkeypatch.setattr(desktop.SingleInstanceLock, "acquire", lambda self: False)
    monkeypatch.setattr(desktop, "wait_for_server_ready", lambda **kw: False)
    monkeypatch.setattr(desktop, "show_message_box", Mock())
    opener = Mock()
    monkeypatch.setattr(desktop, "open_sidekick_browser", opener)
    assert desktop.run_desktop_app(base_dir=tmp_path) == 1
    opener.assert_not_called()


@pytest.mark.parametrize("started", [True, False])
def test_console_opens_only_after_its_own_bind(monkeypatch, started):
    lock = Mock()
    monkeypatch.setattr(desktop, "SingleInstanceLock", lambda: lock)
    monkeypatch.setattr(main, "get_bind_host", lambda manager: "127.0.0.1")
    opener = Mock()
    monkeypatch.setattr(desktop, "open_sidekick_browser", opener)

    async def bind(server, sockets=None):
        opener.assert_not_called()
        server.started = started

    monkeypatch.setattr(main.uvicorn.Server, "startup", bind)
    monkeypatch.setattr(main.uvicorn.Server, "run", lambda server: asyncio.run(server.startup()))
    assert main.run_console(open_browser=True) == (0 if started else 1)
    assert opener.call_count == int(started)
    lock.release.assert_called_once()


def test_stop_rejects_another_installation(tmp_path, monkeypatch):
    desktop.write_pid_file(tmp_path, 123)
    user = Mock()
    user.FindWindowW.return_value = 1234

    def owner(hwnd, out):
        ctypes.cast(out, ctypes.POINTER(ctypes.c_ulong))[0] = 456

    user.GetWindowThreadProcessId.side_effect = owner
    monkeypatch.setattr(desktop, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(user32=user), raising=False)
    assert not desktop.request_graceful_stop(tmp_path, timeout=0)
    user.PostMessageW.assert_not_called()


def test_shortcut_writes_directly_without_spawning_shell(tmp_path, monkeypatch):
    import os

    run = Mock(side_effect=AssertionError("shortcut writer must not invoke an external shell"))
    monkeypatch.setattr(subprocess, "run", run)
    link = tmp_path / "Choir's Mɛkra ɔ ŋ.lnk"
    if os.name == "nt":
        desktop._write_shortcut(tmp_path, tmp_path / "pythonw.exe", tmp_path / "icon.ico", link)
        assert link.is_file() and link.stat().st_size > 100
    else:
        with pytest.raises(RuntimeError, match="Windows"):
            desktop._write_shortcut(tmp_path, tmp_path / "pythonw.exe", tmp_path / "icon.ico", link)
    run.assert_not_called()


def test_tray_tracks_overlapping_saves_and_downloads_until_disconnect(tmp_path):
    runner = desktop.SidekickServerRunner(tmp_path)
    state = runner.app.state

    async def run():
        pending = asyncio.Event()

        async def slow(scope, receive, send):
            await pending.wait()

        boundary = BoothBoundary(slow, activity=state)

        def request(method, path):
            return asyncio.create_task(boundary(
                {"type": "http", "path": path, "method": method, "headers": [(b"host", b"localhost")],
                 "client": ("127.0.0.1", 1234), "scheme": "http"}, None, None
            ))

        save = request("POST", "/api/slides/generate")
        download = request("GET", "/api/slides/exports/key/download")
        progress = request("GET", "/api/media/progress/id")
        await asyncio.sleep(0)
        assert state.active_transfers == 2 and runner.has_active_work()
        download.cancel()
        with pytest.raises(asyncio.CancelledError):
            await download
        assert state.active_transfers == 1 and runner.has_active_work()
        pending.set()
        await asyncio.gather(save, progress)
        assert not state.active_transfers and not runner.has_active_work()

    asyncio.run(run())


def test_vault_search_preserves_ties_and_cross_verse_text(tmp_path, monkeypatch):
    vault = SongsVault(tmp_path / "vault.db")
    for i in range(12):
        vault.upsert_song(title=f"Choir {i}", raw_lyrics="Ɔhene\n\nKɛseɛ\nAwurade")
    with closing(vault._connect()) as conn, conn:
        conn.execute("UPDATE songs SET updated_at = '2026-12-06 08:00:00'")
    convert = Mock(wraps=vault._row_to_dict)
    monkeypatch.setattr(vault, "_row_to_dict", convert)
    hits = vault.search_songs("Ohene Kesee", limit=2)
    assert [r["title"] for r in hits] == ["Choir 11", "Choir 10"]
    assert convert.call_count == 2
    vault.upsert_song(title="Choir 11", raw_lyrics="Mɛkra")
    assert vault.search_songs("Ohene Kesee", limit=1)[0]["title"] == "Choir 10"


def test_setlist_one_lookup_and_multiple_arrangements(tmp_path, monkeypatch):
    state = main.create_app(ConfigManager(tmp_path)).state
    vault = state.vault
    vault.init_db()
    for artist in ["A", "B", "C"]:
        vault.upsert_song(title="Amazing Grace", artist=artist, raw_lyrics="Ɛ")
    vault.upsert_song(title="Ɔhene Kɛseɛ", raw_lyrics="Wo din")
    spy = Mock(wraps=vault._connect)
    monkeypatch.setattr(vault, "_connect", spy)
    parsed = state.setlist_engine.parse("Amazing Grace\nOhene Kesee\nOhene Kesee\nBe Still")
    assert spy.call_count == 1
    assert [row.in_vault for row in parsed.items] == [False, True, False]
    assert parsed.items[1].vault_title == "Ɔhene Kɛseɛ"


def test_concurrent_revision_check_allows_one_winner(tmp_path):
    vault = SongsVault(tmp_path / "vault.db")
    saved = vault.upsert_song(title="Yɛda W'ase", raw_lyrics="Old")

    def write(i):
        try:
            return vault.upsert_song(title="Yɛda W'ase", raw_lyrics=f"Changed {i}",
                                     expected_revision=saved["revision"])
        except SongConflict:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        winners = [row for row in pool.map(write, range(12)) if row]
    assert len(winners) == 1 and vault.search_songs("Yeda Wase") == winners
    with closing(vault._connect()) as conn:
        assert conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


@pytest.mark.parametrize("model", [VaultSongSaveRequest, LyricsExportRequest])
@pytest.mark.parametrize("field,value", [("artist", "ŋ" * 301), ("language", "ɛ" * 49)])
def test_metadata_limits(model, field, value):
    with pytest.raises(ValidationError):
        model(title="Mɛkra", raw_lyrics="Aseda", **{field: value})


def test_out_of_range_song_id_rejected_before_queueing():
    with pytest.raises(ValidationError):
        SetlistItem(id="a", title="Grace", kind="song", vault_song_id=2**63)


def test_provider_skips_invalid_tracks_instead_of_losing_results(tmp_path, monkeypatch):
    state = main.create_app(ConfigManager(tmp_path)).state
    response = Mock()
    response.json.return_value = [
        {"plainLyrics": 42}, {"plainLyrics": "too long", "artistName": "x" * 301},
        {"plainLyrics": "Ɛyɛ", "trackName": "Mɛkra"},
    ]
    client = Mock()
    client.get.return_value = response
    monkeypatch.setattr("httpx.Client", lambda **kwargs: closing(client))
    assert [r.title for r in state.lyrics_engine._search_lrclib("Choir")] == ["Mɛkra"]


def test_media_probe_skips_art_and_uses_local_protocols(tmp_path, monkeypatch):
    manager = ConfigManager(tmp_path)
    manager.bin_dir.mkdir()
    (manager.bin_dir / "ffprobe.exe").touch()
    media = MediaEngine(manager)
    result = SimpleNamespace(returncode=0, stdout=json.dumps({"streams": [
        {"codec_type": "video", "codec_name": "h264", "disposition": {"attached_pic": 1}},
        {"codec_type": "video", "codec_name": "vp9"}, {"codec_type": "audio", "codec_name": "opus"},
    ]}))
    run = Mock(return_value=result)
    monkeypatch.setattr(media, "_run_subprocess", run)
    assert media.probe_codecs(tmp_path / "song") == ("vp9", "opus")
    cmd = run.call_args.args[0]
    assert cmd[cmd.index("-protocol_whitelist") + 1] == "file,pipe"
    result.stdout = '{"streams": null}'
    assert media.probe_codecs(tmp_path / "song") == (None, None)


@pytest.mark.parametrize("preset,local", [("mp3", True), ("720p", False)])
def test_partial_folder_fallback_is_specific_to_each_file(tmp_path, monkeypatch, preset, local):
    manager = ConfigManager(tmp_path)
    videos = tmp_path / "Resources/Videos"
    videos.mkdir(parents=True)
    folders = manager.resolve_media_dirs(AppSettings(ew7_videos_dir=str(videos), ew7_audio_dir="missing"))
    assert folders.dev_mode and folders.videos_dir == videos
    engine = main.create_app(manager).state.setlist_engine
    path = folders.audio_dir / "Track.mp3" if preset == "mp3" else folders.videos_dir / "Track.mp4"
    monkeypatch.setattr(engine.media_engine, "execute_download_sync", lambda **kw: path)
    item = SetlistItem(id="x", kind="media", url="https://example.com/media", preset=preset)
    result = SetlistItemResult(id="x", kind="media", title="Song")
    engine._process_media_item("batch", 0, item, result)
    assert result.local_fallback is local and ("Import from" in result.message) is local


def test_no_write_probe_into_redirected_resources(tmp_path, monkeypatch):
    manager = ConfigManager(tmp_path)
    videos = tmp_path / "Resources/Videos"
    videos.mkdir(parents=True)
    original = Path.is_junction
    monkeypatch.setattr(Path, "is_junction", lambda path: path == videos.parent or original(path))
    probes = Mock(return_value=True)
    monkeypatch.setattr(manager, "_is_dir_writable", probes)
    folders = manager.resolve_media_dirs(AppSettings(ew7_videos_dir=str(videos), ew7_audio_dir="missing"))
    assert folders.videos_dir == manager.dev_videos_dir
    assert videos not in [c.args[0] for c in probes.call_args_list]


@pytest.mark.parametrize("name,content", [
    ("ppt/embeddings/object.bin", b"embedded object"),
    ("ppt/charts/_rels/chart1.xml.rels",
     b'<Relationships><Relationship TargetMode="External" Target="linked.png"/></Relationships>'),
])
def test_custom_templates_require_self_contained_content(tmp_path, name, content):
    service = SlideGeneratorService(ConfigManager(tmp_path))
    original = service.get_default_template_path()
    assert validate_template_file(original) == (True, [])
    candidate = tmp_path / "test.pptx"
    shutil.copyfile(original, candidate)
    with zipfile.ZipFile(candidate, "a") as archive:
        archive.writestr(name, content)
    assert not validate_template_file(candidate)[0]


def test_template_catalog_and_selection_refuse_shared_files(tmp_path):
    service = SlideGeneratorService(ConfigManager(tmp_path))
    service.ensure_data_files()
    outside = tmp_path / "outside.pptx"
    shutil.copyfile(service.get_default_template_path(), outside)
    linked = service.templates_dir / "shared.pptx"
    linked.hardlink_to(outside)
    assert all(entry.path != str(linked) for entry in service.list_templates().templates)
    with pytest.raises(SlideGeneratorError, match="unlinked"):
        service.resolve_template_path(str(linked))
