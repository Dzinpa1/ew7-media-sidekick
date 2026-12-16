"""Unit tests for LyricsEngine: hygiene formatting, multi-source cascade, offline fallback, and export."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import pytest

from app.config import ConfigManager
from app.database import SongsVault
from app.models import LyricsExportRequest, LyricsFormatRequest
from app.services import lyrics_engine as le
from app.services.lyrics_engine import (
    LyricsEngine,
    apply_ascii_fallback,
    extract_lyrics_from_html,
    format_lyrics,
    strip_synced_timestamps,
)


def test_format_lyrics_strips_headers_and_splits_2_and_4_lines() -> None:
    raw = (
        "[Verse 1]\n"
        "Line one,\n"
        "Line two.\n"
        "Line three;\n"
        "Line four.\n"
        "\n"
        "[Chorus]\n"
        "Chorus line one!\n"
        "Chorus line two?\n"
        "Chorus line three,\n"
    )

    res2 = format_lyrics(LyricsFormatRequest(raw_lyrics=raw, strip_headers=True, slide_lines=2))
    assert res2.slide_count == 4
    assert res2.slides == [
        "Line one\nLine two",
        "Line three\nLine four",
        "Chorus line one!\nChorus line two?",
        "Chorus line three",
    ]
    assert res2.formatted_text == (
        "Line one\nLine two\n\n"
        "Line three\nLine four\n\n"
        "Chorus line one!\nChorus line two?\n\n"
        "Chorus line three"
    )

    res4 = format_lyrics(LyricsFormatRequest(raw_lyrics=raw, strip_headers=True, slide_lines=4))
    assert res4.slide_count == 2
    assert res4.slides[0] == "Line one\nLine two\nLine three\nLine four"
    assert res4.slides[1] == "Chorus line one!\nChorus line two?\nChorus line three"

    # When strip_headers is OFF, [Verse 1] is retained
    keep = format_lyrics(LyricsFormatRequest(raw_lyrics="[Verse 1]\nLine one", strip_headers=False, slide_lines=2))
    assert "[Verse 1]" in keep.formatted_text


def test_smart_all_caps_cleaning_preserves_mixed_case_and_proper_nouns() -> None:
    raw = (
        "WE WORSHIP YOU LORD JESUS CHRIST, HALLELUJAH AMEN.\n"
        "ONYAME NYANKOPƆN YESU KRISTO I PRAISE GOD AND JEHOVAH YAHWEH SPIRIT.\n"
        "Normal Mixed Case Line With My Title.\n"
    )
    res = format_lyrics(
        LyricsFormatRequest(
            raw_lyrics=raw,
            strip_headers=True,
            slide_lines=4,
            clean_caps_punctuation=True,
            ascii_fallback=False,
        )
    )
    lines = res.slides[0].splitlines()
    assert lines[0] == "We worship you Lord Jesus Christ, Hallelujah Amen"
    assert lines[1] == "Onyame Nyankopɔn Yesu Kristo I praise God and Jehovah Yahweh Spirit"
    # Mixed-case line kept intact (only trailing period trimmed)
    assert lines[2] == "Normal Mixed Case Line With My Title"


def test_ghanaian_ascii_fallback_toggle() -> None:
    sample = "Yɛda W'ase Ɔhene Ŋkɔmɔ aŋkasa — Ɛyɛ Ɔdɔ Ŋwom"
    utf8_res = format_lyrics(LyricsFormatRequest(raw_lyrics=sample, ascii_fallback=False))
    assert "ɛ" in utf8_res.formatted_text and "ɔ" in utf8_res.formatted_text and "ŋ" in utf8_res.formatted_text

    ascii_res = format_lyrics(LyricsFormatRequest(raw_lyrics=sample, ascii_fallback=True))
    assert ascii_res.formatted_text == "Yeda W'ase Ohene Nkomo ankasa — Eye Odo Nwom"
    assert apply_ascii_fallback("ɛƐɔƆŋŊ") == "eEoOnN"


def test_strip_synced_timestamps_and_html_boilerplate_cleanup() -> None:
    synced = "[00:12.34] You are here\n[00:16.50] Moving in our midst"
    assert strip_synced_timestamps(synced) == "You are here\nMoving in our midst"

    html = """
    <html>
      <head><style>.x{color:red;}</style><script>alert(1)</script></head>
      <body>
        <header><nav>Home | Menu | Login</nav></header>
        <aside>Related Ads</aside>
        <div class="song-lyrics">
          Way Maker, miracle worker<br/>
          Promise keeper, light in the darkness<br/>
          My God, that is who You are<br/>
          Even when I don't see it, You're working<br/>
        </div>
        <footer>Copyright Footer</footer>
      </body>
    </html>
    """
    extracted = extract_lyrics_from_html(html)
    assert "Way Maker, miracle worker" in extracted
    assert "Home | Menu" not in extracted
    assert "Related Ads" not in extracted
    assert "Copyright Footer" not in extracted
    assert "alert(1)" not in extracted


def test_search_cascade_vault_first_then_lrclib_dedup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    vault = SongsVault(tmp_path / "data" / "vault.db")
    vault.upsert_song(
        title="Way Maker",
        artist="Sinach",
        raw_lyrics="You are here moving in our midst\nI worship You",
        source="vault",
    )
    engine = LyricsEngine(mgr, vault)

    class FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> list[dict[str, Any]]:
            return [
                # Duplicate of vault entry -> should be deduplicated
                {
                    "trackName": "Way Maker",
                    "artistName": "Sinach",
                    "plainLyrics": "Duplicate text",
                },
                # Unique LRCLIB synced-only entry
                {
                    "trackName": "Way Maker (Live)",
                    "artistName": "Leeland",
                    "plainLyrics": "",
                    "syncedLyrics": "[00:10.00] Way maker miracle worker\n[00:15.00] Promise keeper",
                },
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

    monkeypatch.setattr(httpx, "Client", FakeClient)

    res = engine.search_lyrics("Way Maker")
    assert res.vault_count == 1
    assert res.online_count == 1
    assert res.offline is False
    assert res.results[0].source == "vault"
    assert res.results[1].source == "lrclib"
    assert "[00:10.00]" not in res.results[1].raw_lyrics


def test_search_cascade_ddgs_fallback_when_lrclib_misses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    vault = SongsVault(tmp_path / "data" / "vault.db")
    engine = LyricsEngine(mgr, vault)

    class FakeResp:
        def __init__(self, status_code: int = 200, json_data: Any = None, text: str = "") -> None:
            self.status_code = status_code
            self._json = json_data
            self.text = text

        def raise_for_status(self) -> None:
            return None

        def json(self) -> Any:
            return self._json

    class FakeClient:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def __enter__(self) -> "FakeClient":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def get(self, url: str, **_kwargs: Any) -> FakeResp:
            if "lrclib.net" in url:
                return FakeResp(200, json_data=[])
            return FakeResp(
                200,
                text=(
                    "<html><body><div class='lyrics'>"
                    "Aseda nka Onyame<br>Yɛda W'ase daa<br>"
                    "W'adɔeɛ dɔɔso<br>Hallelujah Amen"
                    "</div></body></html>"
                ),
            )

    class FakeDDGS:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def text(self, _query: str, max_results: int = 5) -> list[dict[str, str]]:
            return [
                {"title": "YouTube Video", "href": "https://www.youtube.com/watch?v=123"},
                {"title": "Aseda - Nacee Lyrics", "href": "https://ghanagospel.example/aseda"},
            ]

    monkeypatch.setattr(httpx, "Client", FakeClient)
    monkeypatch.setattr(le, "DDGS", FakeDDGS)

    res = engine.search_lyrics("Aseda Nacee")
    assert res.vault_count == 0
    assert res.online_count == 1
    assert res.results[0].source == "web"
    assert res.results[0].title == "Aseda - Nacee"
    assert "Aseda nka Onyame" in res.results[0].raw_lyrics


def test_search_offline_resilience_still_returns_vault_hits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    vault = SongsVault(tmp_path / "data" / "vault.db")
    vault.upsert_song(title="Mɛkra", artist="IPHC", raw_lyrics="Mɛkra hyira Awurade")
    engine = LyricsEngine(mgr, vault)

    class OfflineClient:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def __enter__(self) -> "OfflineClient":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def get(self, _url: str, **_kwargs: Any) -> Any:
            raise httpx.ConnectError("Network unreachable")

    monkeypatch.setattr(httpx, "Client", OfflineClient)

    res = engine.search_lyrics("Mekra")
    assert res.offline is True
    assert res.warning is not None
    assert res.vault_count == 1
    assert res.online_count == 0
    assert res.results[0].title == "Mɛkra"


def test_export_lyrics_txt_sanitizes_avoids_collisions_and_saves_to_vault(tmp_path: Path) -> None:
    mgr = ConfigManager(base_dir=tmp_path)
    vault = SongsVault(tmp_path / "data" / "vault.db")
    engine = LyricsEngine(mgr, vault)

    req = LyricsExportRequest(
        title='Yɛda W\'ase: "Live" | 2026?',
        artist="IPHC Choir",
        language="tw",
        raw_lyrics="[Chorus]\nYɛda W'ase oo,\nAwurade Nyankopɔn.\nLine 3\nLine 4",
        slide_lines=2,
        ascii_fallback=False,
    )
    first = engine.export_lyrics_txt(req)
    assert first.filename == "Yɛda W'ase Live 2026.txt"
    assert Path(first.path).is_file()
    content = Path(first.path).read_text(encoding="utf-8")
    assert content == "Yɛda W'ase oo\nAwurade Nyankopɔn\n\nLine 3\nLine 4\n"
    assert len(vault.list_songs()) == 1

    # Second export creates collision-safe (2).txt and does not duplicate vault row
    second = engine.export_lyrics_txt(req)
    assert second.filename == "Yɛda W'ase Live 2026 (2).txt"
    assert len(vault.list_songs()) == 1
