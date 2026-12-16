"""Unit tests for the offline SQLite SongsVault (/data/vault.db)."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from app.database import SongsVault, fold_for_search


def test_vault_initializes_schema_and_indexes(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "vault.db"
    vault = SongsVault(db_path)
    assert db_path.is_file()

    with sqlite3.connect(str(db_path)) as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(songs)").fetchall()}
        indexes = {row[1] for row in conn.execute("PRAGMA index_list(songs)").fetchall()}

    assert {
        "id",
        "title",
        "artist",
        "language",
        "raw_lyrics",
        "source",
        "created_at",
        "updated_at",
    }.issubset(cols)
    assert "idx_songs_title" in indexes
    assert "idx_songs_artist" in indexes
    assert vault.list_songs() == []


def test_vault_upsert_deduplicates_normalized_title_and_artist(tmp_path: Path) -> None:
    vault = SongsVault(tmp_path / "vault.db")
    first = vault.upsert_song(
        title="Mɛkra Hyira Awurade",
        artist="IPHC Choir",
        language="tw",
        raw_lyrics="Mɛkra hyira Awurade\nNa biribiara a ɛwɔ me mu",
        source="manual",
    )
    second = vault.upsert_song(
        title="Mekra Hyira Awurade",
        artist="iphc choir",
        language="tw",
        raw_lyrics="Mɛkra hyira Awurade\nUpdated chorus line",
        source="vault",
    )

    assert second["id"] == first["id"]
    assert "Updated chorus line" in second["raw_lyrics"]
    assert len(vault.list_songs()) == 1


def test_vault_diacritic_and_typo_tolerant_search(tmp_path: Path) -> None:
    vault = SongsVault(tmp_path / "vault.db")
    vault.upsert_song(
        title="Mɛkra Hyira Awurade",
        artist="IPHC Worship",
        language="tw",
        raw_lyrics="Mɛkra hyira Awurade\nƆhene kɛseɛ",
    )
    vault.upsert_song(
        title="Yɛda W'ase",
        artist="Elder Mireku",
        language="tw",
        raw_lyrics="Yɛda W'ase oo Awurade\nW'adɔeɛ dɔɔso",
    )

    assert fold_for_search("Mɛkra") == "mekra"
    assert fold_for_search("Yɛda W'ase") == "yeda wase"

    # Diacritic-agnostic queries
    res_ascii = vault.search_songs("Mekra")
    res_utf8 = vault.search_songs("Mɛkra")
    assert len(res_ascii) >= 1 and res_ascii[0]["title"] == "Mɛkra Hyira Awurade"
    assert len(res_utf8) >= 1 and res_utf8[0]["title"] == "Mɛkra Hyira Awurade"

    # Typo tolerance
    res_typo = vault.search_songs("Mekraa Awurade")
    assert len(res_typo) >= 1 and res_typo[0]["title"] == "Mɛkra Hyira Awurade"

    res_apostrophe = vault.search_songs("Yeda Wase")
    assert len(res_apostrophe) >= 1 and res_apostrophe[0]["title"] == "Yɛda W'ase"


def test_vault_chorus_line_search_ranks_title_above_body(tmp_path: Path) -> None:
    vault = SongsVault(tmp_path / "vault.db")
    vault.upsert_song(
        title="Unrelated Opening Song",
        artist="Choir",
        raw_lyrics="Miracle worker promise keeper\nLight in the darkness my God",
    )
    vault.upsert_song(
        title="Way Maker",
        artist="Sinach",
        raw_lyrics="You are here moving in our midst\nI worship You",
    )
    vault.upsert_song(
        title="Promise Keeper",
        artist="Worship Team",
        raw_lyrics="Forever faithful You remain",
    )

    # Searching a chorus line finds the song whose title doesn't mention it
    chorus_hits = vault.search_songs("Light in the darkness")
    assert len(chorus_hits) == 1
    assert chorus_hits[0]["title"] == "Unrelated Opening Song"

    # Title match ("Promise Keeper") ranks strictly above lyric-body match
    ranked = vault.search_songs("Promise Keeper")
    assert len(ranked) >= 2
    assert ranked[0]["title"] == "Promise Keeper"
    assert ranked[1]["title"] == "Unrelated Opening Song"


def test_vault_offline_search_is_under_100ms(tmp_path: Path) -> None:
    vault = SongsVault(tmp_path / "vault.db")
    for idx in range(150):
        vault.upsert_song(
            title=f"Church Chorus {idx}",
            artist=f"Singer {idx % 10}",
            raw_lyrics=f"Verse {idx} praise the Lord\nChorus {idx} hallelujah",
        )
    vault.upsert_song(
        title="Ɔhene Kɛseɛ",
        artist="Accra Mass Choir",
        language="tw",
        raw_lyrics="Ɔhene kɛseɛ yɛbɔ Wo din\nŊkɔmɔ nyinaa yɛ Wo deɛ",
    )

    start = time.perf_counter()
    results = vault.search_songs("Ohene Kesee")
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    assert len(results) >= 1
    assert results[0]["title"] == "Ɔhene Kɛseɛ"
    assert elapsed_ms < 100.0
