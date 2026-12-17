"""Offline SQLite Lyrics Vault (/data/vault.db) with diacritic- and typo-tolerant search."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from contextlib import closing
from difflib import SequenceMatcher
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


def _fuzzy_tokens_match(query_tokens: list[str], candidate_tokens: list[str], threshold: float = 0.74) -> bool:
    if not query_tokens or not candidate_tokens:
        return False
    for qt in query_tokens:
        matched = False
        for ct in candidate_tokens:
            if qt == ct or (len(qt) >= 3 and qt in ct):
                matched = True
                break
            sm = SequenceMatcher(None, qt, ct)
            if sm.quick_ratio() >= threshold and sm.ratio() >= threshold:
                matched = True
                break
        if not matched:
            return False
    return True


def _score_song(folded_query: str, q_tokens: list[str], row: dict[str, Any]) -> float:
    """Score a vault song, ranking title/artist matches strictly above lyric-body matches."""
    folded_title = fold_for_search(row["title"])
    folded_artist = fold_for_search(row["artist"])
    folded_header = f"{folded_title} {folded_artist}".strip()
    header_tokens = folded_header.split()

    # 1. Title & Artist matches (0.65 .. 1.00)
    if folded_title == folded_query:
        return 1.00
    if folded_query in folded_title:
        return 0.94 if folded_title.startswith(folded_query) else 0.90
    if folded_query in folded_header:
        return 0.87
    if q_tokens and all(tok in header_tokens or any(tok in ht for ht in header_tokens) for tok in q_tokens):
        return 0.84

    sm_title = SequenceMatcher(None, folded_query, folded_title)
    title_ratio = sm_title.ratio() if sm_title.quick_ratio() >= 0.65 else 0.0
    sm_header = SequenceMatcher(None, folded_query, folded_header)
    header_ratio = sm_header.ratio() if sm_header.quick_ratio() >= 0.65 else 0.0
    best_header_ratio = max(title_ratio, header_ratio)
    if best_header_ratio >= 0.65:
        return 0.65 + (best_header_ratio - 0.65) * 0.50

    if _fuzzy_tokens_match(q_tokens, header_tokens, threshold=0.74):
        return 0.74

    # 2. Chorus-line / raw_lyrics matches (0.40 .. 0.60)
    raw_lyrics = row.get("raw_lyrics") or ""
    folded_lyrics = fold_for_search(raw_lyrics)
    if not folded_lyrics:
        return 0.0

    if folded_query in folded_lyrics:
        return 0.60

    lyric_tokens = folded_lyrics.split()
    if q_tokens and (len(q_tokens) >= 2 or len(q_tokens[0]) >= 4):
        if all(tok in lyric_tokens or any(tok in lt for lt in lyric_tokens) for tok in q_tokens):
            return 0.54

    # Line-level fuzzy match for slightly misspelled chorus lines
    q_len = len(folded_query)
    if q_len >= 5:
        best_line_ratio = 0.0
        for line in raw_lyrics.splitlines():
            fl = fold_for_search(line)
            if not fl:
                continue
            max_len = max(q_len, len(fl))
            if abs(q_len - len(fl)) > max_len * 0.4:
                continue
            sm = SequenceMatcher(None, folded_query, fl)
            if sm.quick_ratio() < 0.72:
                continue
            ratio = sm.ratio()
            if ratio > best_line_ratio:
                best_line_ratio = ratio
        if best_line_ratio >= 0.72:
            return 0.40 + (best_line_ratio - 0.72) * 0.50

    return 0.0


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
        q_tokens = folded_q.split()

        with closing(self._connect()) as conn, conn:
            rows = conn.execute(
                """
                SELECT id, title, artist, language, raw_lyrics, source, created_at, updated_at
                FROM songs
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()

        scored: list[tuple[float, int, dict[str, Any]]] = []
        for idx, row in enumerate(rows):
            song = self._row_to_dict(row)
            score = _score_song(folded_q, q_tokens, song)
            if score > 0.0:
                scored.append((score, -idx, song))

        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [item[2] for item in scored[:limit]]
