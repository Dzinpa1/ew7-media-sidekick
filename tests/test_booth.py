"""Regression checks for booth concurrency, routing, uploads and offline use."""

import base64
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import ConfigManager
from app.database import SongsVault
from app.main import create_app
from app.models import (
    AppSettings,
    LyricsExportRequest,
    SetlistItem,
    SlideGenerateRequest,
)
from app.services import media_engine as media
from app.services import slide_generator as slides
from app.services.lyrics_engine import LyricsEngine, LyricsEngineError
from app.services.setlist_engine import SetlistEngineError


@pytest.fixture
def booth(tmp_path):
    manager = ConfigManager(tmp_path)
    app = create_app(manager)
    with TestClient(app) as client:
        yield manager, app.state, client
    assert not list(manager.temp_dir.iterdir())


def test_concurrent_twilight_saves(tmp_path):
    mgr = ConfigManager(tmp_path)
    vault = SongsVault(mgr.data_dir / "vault.db")
    engine = LyricsEngine(mgr, vault)

    def save(n):
        return engine.export_lyrics_txt(
            LyricsExportRequest(title="Mɛkra", raw_lyrics=f"Ɔhene Ŋkɔmɔ {n}\nA\nB")
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        exports = list(pool.map(save, range(20)))
    assert vault.count_songs() == 1
    assert len({e.filename for e in exports}) == 20
    for n, export in enumerate(exports):
        assert Path(export.path).read_bytes() == f"Ɔhene Ŋkɔmɔ {n}\nA\n\nB\n".encode()
    assert not list(mgr.temp_dir.iterdir())


@pytest.mark.parametrize(
    "path",
    [
        "../../exports",
        r"data\..\elsewhere",
        "data/templates",
        "reference_v1_1",
        "C:/temp",
        "//server/share",
        "data/Songs.db",
    ],
)
def test_export_containment(path):
    with pytest.raises(ValidationError):
        AppSettings(slides_output_dir=path)


def test_no_storage_redirect(tmp_path, monkeypatch):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    target = tmp_path / "data"
    created_link = False
    if os.name == "nt":
        res = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(target), str(outside)],
            capture_output=True,
            text=True,
            check=False,
        )
        created_link = res.returncode == 0
    else:
        try:
            target.symlink_to(outside, target_is_directory=True)
            created_link = True
        except OSError:
            created_link = False

    if not created_link:
        real_is_junction = Path.is_junction
        monkeypatch.setattr(
            Path,
            "is_junction",
            lambda self: True if self == target else real_is_junction(self),
        )

    with pytest.raises(ValueError):
        ConfigManager(tmp_path)
    assert not list(outside.iterdir())


def test_legacy_export_path_keeps_defaults(booth):
    mgr, state, client = booth
    mgr.config_path.write_text('{"slides_output_dir": "Z:/old", "default_slide_lines": 4}')
    assert mgr.load_settings().default_slide_lines == 4
    assert mgr.export_folder() == mgr.exports_dir
    with pytest.raises(LyricsEngineError):
        state.lyrics_engine.export_lyrics_txt(LyricsExportRequest(title="A", raw_lyrics="[Verse]"))
    assert client.get("/api/lyrics/vault/count").json() == {"count": 0}


def test_local_security_headers_and_origin(booth):
    _, _, client = booth
    assert "frame-ancestors 'none'" in client.get("/").headers["content-security-policy"]
    assert client.get("/", headers={"Host": "unrelated.example"}).status_code == 403
    assert (
        client.post("/api/settings", headers={"Origin": "https://other.example"}, json={}).status_code == 403
    )
    assert client.get("/docs").status_code == 404
    assert client.post("/api/slides/preview", headers={"content-length": "30000000"}).status_code == 413


def test_lan_requires_pairing_and_local_admin(tmp_path):
    manager = ConfigManager(tmp_path)
    manager.save_settings(AppSettings(lan_bind=True))
    app = create_app(manager)
    with TestClient(app) as local_client:
        info = local_client.get("/api/settings/lan-info")
        assert info.status_code == 200
        body = info.json()
        assert body["lan_active"] is True
        assert body["username"] == "booth"
        assert body["password"] == app.state.lan_password
    with TestClient(app, base_url="http://192.168.1.8:8000", client=("192.168.1.5", 3556)) as client:
        assert client.get("/").status_code == 401
        token = base64.b64encode(f"booth:{app.state.lan_password}".encode()).decode()
        client.headers["Authorization"] = f"Basic {token}"
        assert client.get("/").status_code == 200
        assert client.get("/api/settings/lan-info").status_code == 403
        assert client.post("/api/settings", json={}).status_code == 403
        assert client.post("/api/settings/update-ytdlp").status_code == 403


def test_post_without_content_length_and_streamed_body_limit(booth):
    import asyncio
    from app.boundary import BoothBoundary, MAX_BODY

    _, _, client = booth
    # Verify static/app.js does not regress Browse vault button to undefined
    js = client.get("/static/app.js").text
    assert "Browse vault (${songs.count})" not in js

    # Direct ASGI test: POST with NO Content-Length header passes through (empty body)
    called = False

    async def ok_app(_scope, receive, send):
        nonlocal called
        called = True
        while (await receive()).get("more_body", False):
            pass
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    boundary = BoothBoundary(ok_app)
    scope = {
        "type": "http",
        "method": "POST",
        "scheme": "http",
        "path": "/api/settings/update-ytdlp",
        "headers": [(b"host", b"127.0.0.1:8000")],
        "client": ("127.0.0.1", 50000),
    }
    sent: list[dict] = []

    async def empty_receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def capture_send(msg):
        sent.append(msg)

    asyncio.run(boundary(scope, empty_receive, capture_send))
    assert called is True
    assert sent[0]["status"] == 200

    # Streamed/chunked body exceeding MAX_BODY without Content-Length returns 413
    sent.clear()
    chunks = [
        {"type": "http.request", "body": b"x" * (MAX_BODY // 2 + 10), "more_body": True},
        {"type": "http.request", "body": b"x" * (MAX_BODY // 2 + 10), "more_body": False},
    ]

    async def big_receive():
        return chunks.pop(0)

    asyncio.run(boundary(scope, big_receive, capture_send))
    assert sent[0]["status"] == 413


@pytest.mark.parametrize(
    "url",
    [
        "https://localhost/a",
        "http://127.0.0.1",
        "http://[::1]/",
        "http://192.168.1.1",
        "https://user@example.org",
        "http://[bad",
        "http://host.example:99999",
    ],
)
def test_media_rejects_invalid_and_local_urls(url):
    with pytest.raises(media.MediaEngineError):
        media.validate_media_url(url)


def test_media_guardrails():
    assert media.sanitize_filename("NUL.txt") == "NUL_media.txt"
    assert media.sanitize_filename("COM¹.audio") == "COM¹_media.audio"
    assert len(media.sanitize_filename("🎤" * 150).encode("utf-16-le")) <= 240
    with pytest.raises(media.MediaEngineError):
        media.validate_trim_range(None, "00:00")


def test_stalled_child_is_reaped(monkeypatch):
    monkeypatch.setattr(media, "DOWNLOAD_TIMEOUT", 0.2)
    with pytest.raises(media.MediaEngineError) as exc:
        with media.download_process([sys.executable, "-c", "import time; time.sleep(10)"], None) as proc:
            proc.stdout.read()
            proc.wait()
    assert exc.value.status_code == 504
    assert proc.poll() is not None


def test_sse_resume_bounded_replay(booth):
    _, state, client = booth
    job = media.JobState(job_id="test")
    state.media_engine._jobs["test"] = job
    for n in range(200):
        job.push(str(n), done=n == 199)
    assert len(job.history) == 64
    data = client.get("/api/media/progress/test", headers={"Last-Event-ID": "199"}).text
    assert data.count("data:") == 1 and "id: 200" in data


def test_vault_only_and_ambiguous_titles(booth, monkeypatch):
    _, state, _ = booth
    for artist in ("A", "B"):
        state.vault.upsert_song(title="Thank You Lord", artist=artist, raw_lyrics="Amen")
    monkeypatch.setattr(state.lyrics_engine, "search_lyrics", lambda *_: pytest.fail("Online request"))
    engine = state.setlist_engine
    parsed = engine.parse("1. Thank You Lord\n2. Unknown hymn")
    assert len(parsed.items) == 2
    assert not parsed.items[0].in_vault
    batch = engine.start_batch(parsed.items, vault_only=True)
    with batch.condition:
        assert batch.condition.wait_for(lambda: batch.done, timeout=3)
        assert batch.history[-1].done
        assert all(i.status == "needs_review" for i in batch.items)
    with pytest.raises(SetlistEngineError):
        engine.start_batch([SetlistItem(id="media", kind="media")], vault_only=True)
    with state.media_engine._update_lock, pytest.raises(media.MediaEngineError):
        engine.start_batch(parsed.items)


@pytest.mark.parametrize("path", ["/tmp/elsewhere.pptx", r"..\elsewhere.pptx", "//server/file.pptx"])
def test_template_scope(booth, path):
    _, _, client = booth
    assert client.post("/api/slides/config", json={"selected_template": path}).status_code == 400


def test_safe_verse_ranges_and_chunking(booth):
    _, state, _ = booth
    for ref in ("John 3:16-999999999", "John 3:16,999", "John 3:17-16"):
        assert state.slide_service.fetch_scripture_text(ref) == ""
    chunks = slides.chunk_sentences(["Ɔhene " * 75], 80)
    assert all(len(part) <= 80 for part in chunks)
    assert " ".join(chunks).split() == ["Ɔhene"] * 75


def test_split_deck_rollback(booth, monkeypatch):
    mgr, state, _ = booth
    original = slides.atomic_deliver

    def fail_second(src, folder, name, ext):
        if "Confessions" in name:
            raise PermissionError
        return original(src, folder, name, ext)

    monkeypatch.setattr(slides, "atomic_deliver", fail_second)
    with pytest.raises(slides.SlideGeneratorError):
        state.slide_service.generate_decks(
            SlideGenerateRequest(raw_text="1. Thank God.\nCONFESSIONS FOR THE WEEK\nWe give thanks.")
        )
    assert not list(mgr.exports_dir.iterdir())


def test_failed_update_restores_binary(booth, monkeypatch):
    mgr, state, _ = booth
    mgr.bin_dir.mkdir()
    executable = mgr.bin_dir / "yt-dlp.exe"
    executable.write_bytes(b"original")

    def interrupted(*args, **kwargs):
        executable.write_bytes(b"partial")
        raise media.MediaEngineError("Interrupted", 504)

    monkeypatch.setattr(state.media_engine, "_run_subprocess", interrupted)
    monkeypatch.setattr(mgr, "get_yt_dlp_version", lambda **kwargs: "old")
    assert state.media_engine.update_ytdlp().status == "offline"
    assert executable.read_bytes() == b"original"
    assert list(mgr.bin_dir.iterdir()) == [executable]


def test_reject_wrong_watched_folder(booth):
    mgr, _, _ = booth
    folder = mgr.base_dir / "unrelated" / "Videos"
    folder.mkdir(parents=True)
    resolved = mgr.resolve_media_dirs(AppSettings(ew7_videos_dir=str(folder)))
    assert resolved.videos_dir == mgr.dev_videos_dir
    assert not list(folder.iterdir())


def test_retry_transient_staging_lock(booth, monkeypatch):
    import shutil

    mgr, _, _ = booth
    folder = mgr.temp_dir / "test"
    folder.mkdir()
    rmtree = shutil.rmtree
    attempts = []

    def transient(p):
        if not attempts:
            attempts.append(1)
            raise PermissionError
        rmtree(p)

    monkeypatch.setattr(shutil, "rmtree", transient)
    mgr.clear_staging(folder)
    assert not folder.exists()


def test_bad_media_job_id_does_not_clean_unowned_folder(booth, monkeypatch):
    mgr, state, _ = booth
    engine = state.media_engine
    monkeypatch.setattr(engine, "_require_binaries", lambda **kwargs: None)
    with pytest.raises(media.MediaEngineError):
        engine.execute_download_sync(url="https://example.org/a", preset="720p", job_id="../data")
    assert mgr.config_path.exists()


@pytest.mark.parametrize("endpoint", ["vault", "export"])
def test_versioned_vault_never_silently_overwrites(booth, endpoint):
    manager, state, client = booth
    song = {"title": "Mɛkra", "raw_lyrics": "Ɔhene", "language": "tw", "expected_revision": ""}
    first = client.post("/api/lyrics/vault", json=song).json()
    assert first["revision"] == client.get("/api/lyrics/vault?q=Mekra").json()[0]["revision"]
    update = dict(song, expected_revision=first["revision"], raw_lyrics="Newest verse")
    latest = client.post("/api/lyrics/vault", json=update).json()
    assert first["revision"] != latest["revision"]
    for token in ("", first["revision"]):
        attempt = dict(song, expected_revision=token, title="Mekra", raw_lyrics="Other verse")
        response = client.post("/api/lyrics/" + endpoint, json=attempt)
        assert response.status_code == 409
        assert response.json()["current"] == latest
    assert not list(manager.exports_dir.glob("*.txt"))
    assert state.vault.count_songs() == 1
    accepted = client.post("/api/lyrics/" + endpoint, json=dict(attempt, expected_revision=latest["revision"]))
    assert accepted.status_code == 200
    assert state.vault.get_song(first["id"])["raw_lyrics"] == "Other verse"


def test_two_operators_edit_same_song(booth):
    from app.database import SongConflict

    _, state, _ = booth
    vault = state.vault
    first = vault.upsert_song(title="Aseda", raw_lyrics="First", expected_revision="")
    assert vault.upsert_song(title="Aseda", raw_lyrics="First", expected_revision="") == first

    def save(i):
        try:
            vault.upsert_song(title="Aseda", raw_lyrics=str(i), expected_revision=first["revision"])
            return True
        except SongConflict:
            return False

    with ThreadPoolExecutor(max_workers=6) as pool:
        assert sum(pool.map(save, range(6))) == 1
    assert vault.count_songs() == 1


@pytest.mark.parametrize("change", ["none", "updated", "different_title", "wrong_id"])
def test_setlist_selected_arrangement_must_match(booth, monkeypatch, change):
    manager, state, _ = booth
    monkeypatch.setattr(state.lyrics_engine, "search_lyrics", lambda *_: pytest.fail("Online request"))
    first = state.vault.upsert_song(title="Aseda", artist="Youth", raw_lyrics="Selected arrangement")
    second = state.vault.upsert_song(title="Aseda", artist="Choir", raw_lyrics="Different arrangement")
    row = SetlistItem(id="item-1", kind="song", title="Aseda",
                      vault_song_id=first["id"], chosen_revision=first["revision"])
    if change == "updated":
        state.vault.upsert_song(title="Aseda", artist="Youth", raw_lyrics="New words")
    if change == "different_title":
        row.title = "Another song"
    if change == "wrong_id":
        row.vault_song_id = second["id"]
    batch = state.setlist_engine.start_batch([row], vault_only=True)
    with batch.condition:
        assert batch.condition.wait_for(lambda: batch.done, timeout=3)
        result = batch.items[0]
        if change == "none":
            assert result.status == "done"
            assert result.song.artist == "Youth"
            assert result.formatted_text == "Selected arrangement"
        else:
            assert result.status == "needs_review"
            assert not list(manager.exports_dir.glob("*.txt"))


def test_bad_whatsapp_trim_never_downloads_full_track(booth, monkeypatch):
    _, state, _ = booth
    monkeypatch.setattr(state.media_engine, "execute_download_sync", lambda **_: pytest.fail("Unexpected download"))
    parsed = state.setlist_engine.parse("Intro 02:15 - 01:20 https://example.org/song")
    assert (parsed.items[0].start_time, parsed.items[0].end_time) == ("02:15", "01:20")
    batch = state.setlist_engine.start_batch(parsed.items)
    with batch.condition:
        assert batch.condition.wait_for(lambda: batch.done, timeout=3)
        assert batch.items[0].status == "error"
        assert "timestamp" in batch.items[0].message


def test_pdf_respects_chosen_template_and_flags_blank_date(booth, monkeypatch):
    _, state, client = booth
    service = state.slide_service
    monkeypatch.setattr(service, "extract_pdf_text", lambda _, **kwargs: "SERMON OF THE WEEK\nTitle: Joy\n1. Pray for peace.")
    template = service.get_default_template_path()
    uploaded = service.save_uploaded_template("Choir.pptx", template.read_bytes())
    response = client.post("/api/slides/parse-pdf", files={"file": ("Sunday.pdf", b"example")},
                           data={"template_path": uploaded.path})
    assert response.status_code == 200
    preview = response.json()
    assert preview["template_path"] == uploaded.path
    assert any("service date missing" in w for w in preview["warnings"])
    preview["slides"][0]["date"] = "13 December 2026"
    checked = client.post("/api/slides/preview", json={"slides": preview["slides"]})
    assert checked.status_code == 200
    assert not any("service date missing" in w for w in checked.json()["warnings"])


def test_repeat_link_keeps_separate_clips(booth):
    _, state, _ = booth
    link = "https://example.org/medley"
    items = state.setlist_engine.parse(
        f"{link} 00:10.500 - 00:32.250\n{link} 01:30 - 02:00\n{link} 01:30 - 02:00"
    ).items
    assert [(row.start_time, row.end_time) for row in items] == [
        ("00:10.500", "00:32.250"), ("01:30", "02:00")
    ]
    with pytest.raises(SetlistEngineError, match="own line"):
        state.setlist_engine.parse(f"{link} 00:10 - 00:32 and 01:30 - 02:00")
