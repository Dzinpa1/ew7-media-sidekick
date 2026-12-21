"""Offline SQLite Lyrics Vault (/data/vault.db) with diacritic- and typo-tolerant search."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from contextlib import closing
from difflib import SequenceMatcher
from functools import lru_cache
from heapq import nlargest
from pathlib import Path
from typing import Any

from app.config import require_local_storage

GHANAIAN_FOLD_TABLE = str.maketrans(
    {
        "ɛ": "e",
        "Ɛ": "e",
        "ɔ": "o",
        "Ɔ": "o",
        "ŋ": "n",
        "Ŋ": "n",
    }
)
APOSTROPHE_RE = re.compile(r"['’`]+")
NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def fold_for_search(text: str) -> str:
    """Fold Ghanaian characters, diacritics, case, and punctuation for resilient matching."""
    if not text:
        return ""
    mapped = text.translate(GHANAIAN_FOLD_TABLE)
    decomposed = unicodedata.normalize("NFKD", mapped)
    stripped_marks = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    lowered = stripped_marks.lower()
    no_apostrophes = APOSTROPHE_RE.sub("", lowered)
    return NON_ALNUM_RE.sub(" ", no_apostrophes).strip()


def _similarity(query: str, text: str, threshold: float) -> float:
    # Skip impossible length pairs before building SequenceMatcher's character index.
    if 2 * min(len(query), len(text)) < threshold * (len(query) + len(text)):
        return 0.0
    match = SequenceMatcher(None, query, text)
    return match.ratio() if match.quick_ratio() >= threshold else 0.0


def _scorer(query: str):
    """Keep small caches only for this search, never across edits or vaults."""
    tokens = query.split()
    folded = lru_cache(maxsize=4096)(fold_for_search)
    similar = lru_cache(maxsize=4096)(_similarity)

    def fold(text):
        return folded(text) if len(text) <= 256 else fold_for_search(text)

    def score(row: sqlite3.Row) -> float:
        title = fold(row["title"])
        header = (title + " " + fold(row["artist"] or "")).strip()
        if title == query:
            return 1.0
        if query in title:
            return 0.94 if title.startswith(query) else 0.90
        if query in header:
            return 0.87
        if all(t in header for t in tokens):
            return 0.84
        best = max(_similarity(query, title, 0.65), _similarity(query, header, 0.65))
        if best >= 0.65:
            return 0.65 + (best - 0.65) * 0.50
        words = header.split()
        if all(any(t == word or (len(t) >= 3 and t in word) or similar(t, word, 0.74) >= 0.74
                   for word in words) for t in tokens):
            return 0.74

        # A phrase may cross stanza boundaries. Preserve the separate lines
        # for fuzzy matches without normalizing the entire song a second time.
        lines = [fold(line) for line in (row["raw_lyrics"] or "").splitlines()]
        lyrics = " ".join(filter(None, lines))
        if query in lyrics:
            return 0.60
        if (len(tokens) >= 2 or len(tokens[0]) >= 4) and all(t in lyrics for t in tokens):
            return 0.54
        if len(query) >= 5:
            best = max((similar(query, line, 0.72) for line in set(lines)
                        if min(len(query), len(line)) >= 0.60 * max(len(query), len(line))), default=0)
            if best >= 0.72:
                return 0.40 + (best - 0.72) * 0.50
        return 0.0

    return score


class SongConflict(Exception):
    """The operator did not review this version of an existing song."""

    def __init__(self, current: dict[str, Any]) -> None:
        super().__init__("A different version of this song is already saved.")
        self.current = current


class SongsVault:
    """SQLite persistence and offline search engine for /data/vault.db."""

    def __init__(self, db_path: Path, *, initialize: bool = True) -> None:
        if db_path.name.casefold() != "vault.db" or db_path.is_symlink():
            raise ValueError("Only a local Sidekick vault is supported.")
        self.db_path = db_path
        if initialize:
            self.init_db()

    def _connect(self, *, create: bool = False) -> sqlite3.Connection:
        path = self.db_path
        require_local_storage(path.parent, path, *(path.with_name(path.name + suffix)
                                                 for suffix in ("-wal", "-shm", "-journal")))
        if create:
            path.parent.mkdir(parents=True, exist_ok=True)
        mode = "rwc" if create else "rw"
        conn = sqlite3.connect(f"{path.absolute().as_uri()}?mode={mode}", uri=True, timeout=5.0)
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error:
            conn.close()
            raise

    def init_db(self) -> None:
        """Create the songs table and title/artist indexes if missing."""
        with closing(self._connect(create=True)) as conn, conn:
            if conn.execute("PRAGMA journal_mode=WAL").fetchone()[0].lower() != "wal":
                raise sqlite3.OperationalError("Vault storage does not support WAL.")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS songs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    artist TEXT DEFAULT '',
                    language TEXT DEFAULT 'en',
                    raw_lyrics TEXT NOT NULL,
                    source TEXT DEFAULT 'manual',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_songs_title ON songs(title);
                CREATE INDEX IF NOT EXISTS idx_songs_artist ON songs(artist);
                """
            )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        # SQLite timestamps have second precision. Compare the actual editable
        # content so two edits in the same second cannot silently collide.
        fields = [row[k] for k in ("id", "title", "artist", "language", "raw_lyrics")]
        return {
            "revision": hashlib.sha256(json.dumps(fields).encode()).hexdigest(),
            "id": int(row["id"]),
            "title": str(row["title"]),
            "artist": str(row["artist"] or ""),
            "language": str(row["language"] or "en"),
            "raw_lyrics": str(row["raw_lyrics"]),
            "source": str(row["source"] or "manual"),
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    def exact_song(self, title: str) -> dict[str, Any] | None:
        key = fold_for_search(title)
        if not key:
            return None
        with closing(self._connect()) as conn:
            conn.create_function("folded", 1, fold_for_search)
            rows = conn.execute("SELECT * FROM songs WHERE folded(title) = ? LIMIT 2", (key,)).fetchall()
        return self._row_to_dict(rows[0]) if len(rows) == 1 else None

    def setlist_matches(self, titles: set[str]) -> dict[str, tuple[int, str]]:
        """Match folded keys in one scan. Multiple arrangements always require review."""
        matches: dict[str, tuple[int, str]] = {}
        if not titles:
            return matches
        seen: set[str] = set()
        with closing(self._connect()) as conn:
            for row in conn.execute("SELECT id, title FROM songs"):
                key = fold_for_search(row["title"])
                if key in titles:
                    if key in seen:
                        matches.pop(key, None)
                    else:
                        matches[key] = (row["id"], row["title"])
                        seen.add(key)
        return matches

    def count_songs(self) -> int:
        with closing(self._connect()) as conn:
            return conn.execute("SELECT COUNT(*) FROM songs").fetchone()[0]

    def list_songs(self, limit: int = 200) -> list[dict[str, Any]]:
        """Return saved songs ordered by most recently updated."""
        with closing(self._connect()) as conn, conn:
            rows = conn.execute(
                """
                SELECT id, title, artist, language, raw_lyrics, source, created_at, updated_at
                FROM songs
                ORDER BY updated_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_song(self, song_id: int) -> dict[str, Any] | None:
        """Fetch a single saved song by primary key."""
        with closing(self._connect()) as conn, conn:
            row = conn.execute(
                """
                SELECT id, title, artist, language, raw_lyrics, source, created_at, updated_at
                FROM songs
                WHERE id = ?
                """,
                (song_id,),
            ).fetchone()
        return self._row_to_dict(row) if row else None

    def upsert_song(
        self,
        *,
        title: str,
        raw_lyrics: str,
        artist: str = "",
        language: str = "en",
        source: str = "manual",
        expected_revision: str | None = None,
    ) -> dict[str, Any]:
        """Insert or update a song matching the same folded (title, artist) pair."""
        clean_title = title.strip()
        clean_artist = artist.strip()
        clean_lang = (language or "en").strip() or "en"
        clean_source = (source or "manual").strip() or "manual"

        def identity(text: str) -> str:
            return fold_for_search(text) or text.strip().casefold()

        target_key = (identity(clean_title), identity(clean_artist))

        with closing(self._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            existing_rows = conn.execute(
                "SELECT id, title, artist FROM songs"
            ).fetchall()

            matched_id: int | None = None
            for row in existing_rows:
                row_key = (identity(row["title"]), identity(row["artist"] or ""))
                if row_key == target_key:
                    matched_id = int(row["id"])
                    break

            if matched_id is not None and expected_revision is not None:
                current = self._row_to_dict(conn.execute(
                    "SELECT * FROM songs WHERE id = ?", (matched_id,)
                ).fetchone())
                if (current["title"], current["artist"], current["language"], current["raw_lyrics"]) == (
                    clean_title, clean_artist, clean_lang, raw_lyrics
                ):
                    return current
                if expected_revision != current["revision"]:
                    raise SongConflict(current)

            if matched_id is not None:
                conn.execute(
                    """
                    UPDATE songs
                    SET title = ?, artist = ?, language = ?, raw_lyrics = ?, source = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (clean_title, clean_artist, clean_lang, raw_lyrics, clean_source, matched_id),
                )
                song_id = matched_id
            else:
                cursor = conn.execute(
                    """
                    INSERT INTO songs (title, artist, language, raw_lyrics, source)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (clean_title, clean_artist, clean_lang, raw_lyrics, clean_source),
                )
                assert cursor.lastrowid is not None
                song_id = int(cursor.lastrowid)

            saved = conn.execute(
                """
                SELECT id, title, artist, language, raw_lyrics, source, created_at, updated_at
                FROM songs
                WHERE id = ?
                """,
                (song_id,),
            ).fetchone()

        assert saved is not None
        return self._row_to_dict(saved)

    def search_songs(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        """Run fast offline diacritic- and typo-tolerant search across title, artist, and lyrics."""
        folded_q = fold_for_search(query)
        if not folded_q:
            return []
        score = _scorer(folded_q)
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT * FROM songs ORDER BY updated_at DESC, id DESC")
            ranked = ((value, row) for row in rows if (value := score(row)) > 0)
            # nlargest is stable for ties. Only returned rows need revision hashes.
            return [self._row_to_dict(row) for _, row in nlargest(limit, ranked, key=lambda item: item[0])]
