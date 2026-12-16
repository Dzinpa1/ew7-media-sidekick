"""Unit tests for WhatsApp setlist parsing, vault checks, batch execution, and failure isolation."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.config import ConfigManager
from app.database import SongsVault
from app.models import SetlistItem
from app.services.lyrics_engine import LyricsEngine
from app.services.media_engine import MediaEngine
from app.services.setlist_engine import SetlistEngine, SetlistEngineError


def _make_engines(tmp_path: Path) -> tuple[ConfigManager, SongsVault, LyricsEngine, MediaEngine, SetlistEngine]:
    mgr = ConfigManager(base_dir=tmp_path)
    mgr.bin_dir.mkdir(parents=True, exist_ok=True)
    for name in ("yt-dlp.exe", "ffmpeg.exe", "ffprobe.exe", "deno.exe"):
        (mgr.bin_dir / name).write_bytes(b"stub")
    vault = SongsVault(tmp_path / "data" / "vault.db")
    lyrics = LyricsEngine(mgr, vault)
    media = MediaEngine(mgr)
    setlist = SetlistEngine(mgr, vault, lyrics, media)
    return mgr, vault, lyrics, media, setlist


def test_parse_messy_whatsapp_message_preserves_ghanaian_utf8_and_short_titles(tmp_path: Path) -> None:
    _mgr, vault, _lyrics, _media, setlist = _make_engines(tmp_path)
    vault.upsert_song(
        title="Mɛkra Nyi Awurade Ayɛ",
        artist="IPHC Choir",
        language="tw",
        raw_lyrics="Mɛkra nyi Awurade ayɛ\nƆhene kɛseɛ",
    )

    raw_whatsapp = """
    [12/12/2026, 8:42 PM] Worship Leader: Good evening team 🙏🔥
    12/12/26, 20:43 - Worship Leader: Praise & Worship:
    1. Mɛkra Nyi Awurade Ayɛ
    2) Aseda
    • Yɛda W'ase (0:45 - 2:30)
    Choir Ministration:
    🔥 Way Maker - https://youtu.be/abc123xyz (00:15 - 01:45)
    12/12/26, 20:45 - Sis. Ama: https://www.youtube.com/watch?v=xyz987
    Announcements:
    <Media omitted>
    God bless you all!
    """

    parsed = setlist.parse(raw_whatsapp)
    assert parsed.song_count == 3
    assert parsed.media_count == 2
    assert len(parsed.items) == 5

    songs = [i for i in parsed.items if i.kind == "song"]
    media = [i for i in parsed.items if i.kind == "media"]

    assert songs[0].title == "Mɛkra Nyi Awurade Ayɛ"
    assert songs[0].in_vault is True
    assert songs[0].vault_title == "Mɛkra Nyi Awurade Ayɛ"

    # Short Ghanaian title ("Aseda") and inline time hint ("Yɛda W'ase (0:45 - 2:30)") preserved
    assert songs[1].title == "Aseda"
    assert songs[1].in_vault is False
    assert songs[2].title == "Yɛda W'ase (0:45 - 2:30)"

    assert media[0].title == "Way Maker"
    assert media[0].url == "https://youtu.be/abc123xyz"
    assert media[0].start_time == "00:15"
    assert media[0].end_time == "01:45"

    assert media[1].url == "https://www.youtube.com/watch?v=xyz987"
    assert media[1].preset == "720p"


def test_parse_empty_input_raises_400(tmp_path: Path) -> None:
    _mgr, _vault, _lyrics, _media, setlist = _make_engines(tmp_path)
    with pytest.raises(SetlistEngineError) as exc:
        setlist.parse("   \n\n  ")
    assert exc.value.status_code == 400


def test_batch_execution_isolates_failures_routes_presets_and_avoids_duplicate_vault_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr, vault, _lyrics, _media, setlist = _make_engines(tmp_path)

    # Pre-seed a vault song so batch should NOT redundantly upsert it
    vault.upsert_song(
        title="Mɛkra Nyi Awurade Ayɛ",
        artist="IPHC Choir",
        language="tw",
        raw_lyrics="Mɛkra nyi Awurade ayɛ\nƆhene kɛseɛ",
    )

    upsert_calls: list[str] = []
    real_upsert = vault.upsert_song

    def spy_upsert(*args: Any, **kwargs: Any) -> dict[str, Any]:
        upsert_calls.append(str(kwargs.get("title") or ""))
        return real_upsert(*args, **kwargs)

    monkeypatch.setattr(vault, "upsert_song", spy_upsert)

    # Mock online lyrics search: returns offline so unknown song becomes needs_review
    class OfflineClient:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def __enter__(self) -> "OfflineClient":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def get(self, _url: str, **_kwargs: Any) -> Any:
            raise httpx.ConnectError("Offline")

    monkeypatch.setattr(httpx, "Client", OfflineClient)

    # Mock media download: dead link fails, mp3 link succeeds into Audio folder
    class FakePopen:
        def __init__(self, cmd: list[str], **_kwargs: Any) -> None:
            self.url = cmd[-1]
            out_tpl = Path(cmd[cmd.index("-o") + 1])
            if "deadlink" in self.url:
                self.stdout = io.StringIO("ERROR: Video unavailable\n")
                self.rc = 1
            else:
                (out_tpl.parent / "source.m4a").write_bytes(b"audio-bytes")
                self.stdout = io.StringIO("EW7PROG|100.0%| 2.0MiB/s\n")
                self.rc = 0

        def wait(self) -> int:
            return self.rc

    def fake_run(self: MediaEngine, cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        exe = Path(cmd[0]).name.lower()
        if exe == "ffmpeg.exe":
            Path(cmd[-1]).write_bytes(b"mp3-data")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        raise AssertionError(f"Unexpected tool: {exe}")

    monkeypatch.setattr(subprocess, "Popen", FakePopen)
    monkeypatch.setattr(MediaEngine, "_run_subprocess", fake_run)

    checklist = [
        SetlistItem(id="item-1", kind="song", title="Mɛkra Nyi Awurade Ayɛ", checked=True),
        SetlistItem(id="item-2", kind="song", title="Unknown Song Not In Vault", checked=True),
        SetlistItem(
            id="item-3",
            kind="media",
            title="Dead Video",
            url="https://youtu.be/deadlink",
            preset="720p",
            checked=True,
        ),
        SetlistItem(
            id="item-4",
            kind="media",
            title="Choir Instrumental",
            url="https://youtu.be/goodaudio",
            preset="mp3",
            checked=True,
        ),
        SetlistItem(
            id="item-5",
            kind="song",
            title="Unchecked Song Should Skip",
            checked=False,
        ),
    ]

    batch = setlist.start_batch(checklist)
    with batch.condition:
        batch.condition.wait_for(lambda: batch.done, timeout=8.0)

    assert batch.done is True
    assert batch.completed == 4
    assert len(batch.items) == 4  # unchecked item-5 excluded

    # 1. Existing vault song exported .txt cleanly WITHOUT redundant vault upsert
    assert batch.items[0].status == "done"
    assert batch.items[0].filename == "Mɛkra Nyi Awurade Ayɛ.txt"
    assert batch.items[0].formatted_text is not None
    assert (mgr.exports_dir / "Mɛkra Nyi Awurade Ayɛ.txt").is_file()
    assert upsert_calls == []

    # 2. Missed song marked needs_review without aborting batch
    assert batch.items[1].status == "needs_review"

    # 3. Dead video link marked error without aborting batch
    assert batch.items[2].status == "error"
    assert batch.items[2].error and "Video unavailable" in batch.items[2].error

    # 4. Subsequent MP3 item STILL succeeded into EW7 Audio folder (preset routing!)
    assert batch.items[3].status == "done"
    assert batch.items[3].filename == "Choir Instrumental.mp3"
    assert (mgr.dev_audio_dir / "Choir Instrumental.mp3").is_file()

    # Temp directory must be completely clean
    assert list(mgr.temp_dir.iterdir()) == []
