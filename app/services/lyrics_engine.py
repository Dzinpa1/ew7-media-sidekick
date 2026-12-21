"""Multi-source Lyrics Engine (Vault -> LRCLIB -> DDGS Web), projection hygiene, and atomic .txt export."""

from __future__ import annotations

import logging
import re
import time
import unicodedata
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS

from app.config import ConfigManager
from app.database import SongsVault, fold_for_search
from app.models import (
    LyricsExportRequest,
    LyricsExportResponse,
    LyricsFormatRequest,
    LyricsFormatResponse,
    LyricsSearchItem,
    LyricsSearchResponse,
    VaultSongResponse,
)
from app.services.media_engine import (
    MediaEngineError,
    atomic_deliver,
    validate_media_url,
)

logger = logging.getLogger(__name__)

LRCLIB_SEARCH_URL = "https://lrclib.net/api/search"
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

SKIP_WEB_DOMAINS = {
    "youtube.com",
    "youtu.be",
    "tiktok.com",
    "facebook.com",
    "instagram.com",
    "spotify.com",
    "music.apple.com",
    "apple.com",
    "twitter.com",
    "x.com",
    "soundcloud.com",
    "shazam.com",
}

SYNCED_TS_RE = re.compile(r"\[(\d{1,2}:\d{2}(?:\.\d{1,3})?)\]\s*")
BRACKET_HEADER_RE = re.compile(r"^\s*\[[^\]]{1,60}\]\s*$")
PAREN_SECTION_RE = re.compile(
    r"^\s*\(\s*(?:verse|chorus|pre-?chorus|bridge|intro|outro|refrain|hook|vamp|tag|repeat|interlude|instrumental)\b[^)]{0,40}\)\s*$",
    re.IGNORECASE,
)
COLON_SECTION_RE = re.compile(
    r"^\s*(?:verse|chorus|pre-?chorus|bridge|intro|outro|refrain|hook|vamp|tag|interlude|instrumental)(?:\s+\d+)?\s*:?\s*$",
    re.IGNORECASE,
)
TRAILING_PUNCT_RE = re.compile(r"[,.;]+\s*$")

GHANAIAN_ASCII_TABLE = str.maketrans(
    {
        "ɛ": "e",
        "Ɛ": "E",
        "ɔ": "o",
        "Ɔ": "O",
        "ŋ": "n",
        "Ŋ": "N",
    }
)

# Worship & Ghanaian proper nouns preserved when converting shouting ALL-CAPS lines
PROPER_NOUNS: dict[str, str] = {
    "i": "I",
    "i'm": "I'm",
    "i'll": "I'll",
    "i've": "I've",
    "i'd": "I'd",
    "god": "God",
    "god's": "God's",
    "lord": "Lord",
    "lord's": "Lord's",
    "jesus": "Jesus",
    "jesus'": "Jesus'",
    "christ": "Christ",
    "christ's": "Christ's",
    "spirit": "Spirit",
    "jehovah": "Jehovah",
    "yahweh": "Yahweh",
    "onyame": "Onyame",
    "nyankopɔn": "Nyankopɔn",
    "nyankopon": "Nyankopon",
    "awurade": "Awurade",
    "yesu": "Yesu",
    "kristo": "Kristo",
    "amen": "Amen",
    "hallelujah": "Hallelujah",
}
WORD_TOKEN_RE = re.compile(r"([A-Za-zɛƐɔƆŋŊ]+(?:'[A-Za-zɛƐɔƆŋŊ]+)?)")


class LyricsEngineError(Exception):
    """Structured error raised by LyricsEngine."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def strip_synced_timestamps(synced_lyrics: str) -> str:
    """Strip [mm:ss.xx] timestamps from LRCLIB syncedLyrics."""
    lines = [SYNCED_TS_RE.sub("", line).strip() for line in (synced_lyrics or "").splitlines()]
    return "\n".join(line for line in lines if line)


def is_section_header(line: str) -> bool:
    """Detect structural lyric headers like [Verse 1], [Chorus], (Chorus x2), or Verse 1:."""
    stripped = line.strip()
    if not stripped:
        return False
    return bool(
        BRACKET_HEADER_RE.match(stripped)
        or PAREN_SECTION_RE.match(stripped)
        or COLON_SECTION_RE.match(stripped)
    )


def apply_ascii_fallback(text: str) -> str:
    """Convert Ghanaian Unicode glyphs (ɛ->e, ɔ->o, ŋ->n) and accents to plain ASCII."""
    mapped = text.translate(GHANAIAN_ASCII_TABLE)
    decomposed = unicodedata.normalize("NFKD", mapped)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _clean_shouting_caps(line: str) -> str:
    """Convert shouting ALL-CAPS lines (>=80% uppercase letters) while preserving proper nouns."""
    cased_letters = [ch for ch in line if ch.isalpha() and ch.lower() != ch.upper()]
    if len(cased_letters) < 4:
        return line

    upper_count = sum(1 for ch in cased_letters if ch.isupper())
    if (upper_count / len(cased_letters)) < 0.80:
        return line

    lowered = line.lower()

    # Capitalize the first alphabetic character in the line
    chars = list(lowered)
    for idx, ch in enumerate(chars):
        if ch.isalpha():
            chars[idx] = ch.upper()
            break
    sentence = "".join(chars)

    # Restore worship & Ghanaian proper nouns
    def _restore_proper(match: re.Match[str]) -> str:
        word = match.group(1)
        replacement = PROPER_NOUNS.get(word.lower())
        return replacement if replacement is not None else word

    return WORD_TOKEN_RE.sub(_restore_proper, sentence)


def _clean_line(line: str, *, clean_caps_punctuation: bool, ascii_fallback: bool) -> str:
    cleaned = " ".join(line.strip().split())
    if clean_caps_punctuation:
        cleaned = _clean_shouting_caps(cleaned)
        cleaned = TRAILING_PUNCT_RE.sub("", cleaned).rstrip()
    if ascii_fallback:
        cleaned = apply_ascii_fallback(cleaned)
    return cleaned


def format_lyrics(request: LyricsFormatRequest) -> LyricsFormatResponse:
    """Apply projection hygiene rules and split into exact \\n\\n EasyWorship slides."""
    normalized = (request.raw_lyrics or "").replace("\r\n", "\n").replace("\r", "\n")
    raw_lines = normalized.split("\n")

    # Group raw lines into stanzas separated by blank lines (or stripped section headers)
    stanzas: list[list[str]] = []
    current_stanza: list[str] = []

    for raw_line in raw_lines:
        stripped = raw_line.strip()
        if not stripped:
            if current_stanza:
                stanzas.append(current_stanza)
                current_stanza = []
            continue

        if request.strip_headers and is_section_header(stripped):
            if current_stanza:
                stanzas.append(current_stanza)
                current_stanza = []
            continue

        cleaned = _clean_line(
            stripped,
            clean_caps_punctuation=request.clean_caps_punctuation,
            ascii_fallback=request.ascii_fallback,
        )
        if cleaned:
            current_stanza.append(cleaned)

    if current_stanza:
        stanzas.append(current_stanza)

    group_size = request.slide_lines
    slides: list[str] = []
    for stanza in stanzas:
        for i in range(0, len(stanza), group_size):
            chunk = stanza[i : i + group_size]
            if chunk:
                slides.append("\n".join(chunk))

    formatted_text = "\n\n".join(slides)
    return LyricsFormatResponse(
        formatted_text=formatted_text,
        slides=slides,
        slide_count=len(slides),
    )


def make_snippet(raw_lyrics: str, max_len: int = 90) -> str:
    """Return a clean one-line preview snippet from raw lyrics."""
    for line in (raw_lyrics or "").splitlines():
        stripped = line.strip()
        if stripped and not is_section_header(stripped):
            if len(stripped) > max_len:
                return stripped[: max_len - 1].rstrip() + "…"
            return stripped
    return ""


def extract_lyrics_from_html(html: str) -> str:
    """Extract clean lyric text from an HTML page after stripping boilerplate elements."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(["script", "style", "nav", "header", "footer", "aside", "noscript", "form", "iframe"]):
        tag.decompose()

    # 1. Explicit lyric container heuristics
    candidates: list[str] = []
    for attr_check in (
        {"data-lyrics-container": "true"},
        {"class_": re.compile(r"lyric|song-text|song_lyrics", re.IGNORECASE)},
        {"id": re.compile(r"lyric", re.IGNORECASE)},
    ):
        found = soup.find_all(["div", "section", "article", "p"], **attr_check)
        if found:
            combined = "\n\n".join(
                el.get_text(separator="\n", strip=True) for el in found
            ).strip()
            if len(combined.splitlines()) >= 4:
                candidates.append(combined)

    # 2. Fallback: pick the densest multi-line block
    if not candidates:
        best_text = ""
        best_score = 0
        for block in soup.find_all(["div", "article", "main", "p"]):
            text = block.get_text(separator="\n", strip=True)
            lines = [ln.strip() for ln in text.splitlines() if 4 <= len(ln.strip()) <= 120]
            if 6 <= len(lines) <= 140:
                avg_len = sum(len(ln) for ln in lines) / len(lines)
                if 10 <= avg_len <= 75 and len(lines) > best_score:
                    best_score = len(lines)
                    best_text = "\n".join(lines)
        if best_text:
            candidates.append(best_text)

    if not candidates:
        return ""

    best = max(candidates, key=lambda txt: len(txt.splitlines()))
    # Bound runaway full-page dumps
    lines = [ln.strip() for ln in best.splitlines() if ln.strip()]
    if len(lines) < 4 or len(lines) > 220:
        return ""
    return "\n".join(lines)


class LyricsEngine:
    """Coordinates offline SQLite Vault, LRCLIB API, DDGS web fallback, and atomic exports."""

    def __init__(self, config_manager: ConfigManager, vault: SongsVault) -> None:
        self.config_manager = config_manager
        self.vault = vault

    def _search_lrclib(self, query: str, timeout: float = 5.0) -> list[LyricsSearchItem]:
        headers = {"User-Agent": BROWSER_USER_AGENT, "Accept": "application/json"}
        with httpx.Client(timeout=timeout, headers=headers, follow_redirects=False) as client:
            resp = client.get(LRCLIB_SEARCH_URL, params={"q": query})
            resp.raise_for_status()
            payload = resp.json()

        if not isinstance(payload, list):
            return []

        items: list[LyricsSearchItem] = []
        seen: set[tuple[str, str]] = set()
        for entry in payload:
            if not isinstance(entry, dict):
                continue
            value = entry.get("plainLyrics")
            plain = value.strip() if isinstance(value, str) else ""
            if not plain and isinstance(entry.get("syncedLyrics"), str):
                plain = strip_synced_timestamps(entry["syncedLyrics"])
            if not plain or len(plain) > 60000:
                continue

            title = str(entry.get("trackName") or entry.get("name") or query).strip()
            artist = str(entry.get("artistName") or "").strip()
            if not title or len(title) > 300 or len(artist) > 300:
                continue
            key = (fold_for_search(title), fold_for_search(artist))
            if key in seen:
                continue
            seen.add(key)

            items.append(
                LyricsSearchItem(
                    title=title,
                    artist=artist,
                    language="en",
                    raw_lyrics=plain,
                    source="lrclib",
                    snippet=make_snippet(plain),
                )
            )
            if len(items) >= 5:
                break

        return items

    def _search_web_fallback(self, query: str, total_budget_sec: float = 8.0) -> list[LyricsSearchItem]:
        deadline = time.monotonic() + total_budget_sec
        ddgs_results = DDGS(timeout=4).text(f"{query} lyrics", max_results=5)
        if not ddgs_results:
            return []

        items: list[LyricsSearchItem] = []
        headers = {"User-Agent": BROWSER_USER_AGENT}
        inspected = 0

        with httpx.Client(headers=headers, follow_redirects=False) as client:
            for res in ddgs_results:
                remaining = deadline - time.monotonic()
                if remaining <= 0.5 or inspected >= 3 or len(items) >= 2:
                    break

                href = str(res.get("href") or res.get("link") or "").strip()
                if not href.startswith(("http://", "https://")):
                    continue

                host = (urlparse(href).hostname or "").lower().removeprefix("www.")
                if any(host == skip or host.endswith(f".{skip}") for skip in SKIP_WEB_DOMAINS):
                    continue

                inspected += 1
                try:
                    validate_media_url(href)
                    page_resp = client.get(href, timeout=min(4.0, remaining))
                    if page_resp.status_code != 200 or len(page_resp.text) > 1_000_000:
                        continue
                    extracted = extract_lyrics_from_html(page_resp.text)
                    if not extracted:
                        continue
                except (httpx.HTTPError, MediaEngineError):
                    continue

                raw_title = str(res.get("title") or query).strip()
                clean_title = re.sub(r"\s*\|\s*.*$", "", raw_title).strip()
                clean_title = re.sub(r"\s*[-–]\s*(?:azlyrics|genius|musixmatch|lyrics\.com).*$", "", clean_title, flags=re.IGNORECASE).strip()
                clean_title = re.sub(r"\s+lyrics\s*$", "", clean_title, flags=re.IGNORECASE).strip() or query

                items.append(
                    LyricsSearchItem(
                        title=clean_title,
                        artist="",
                        language="en",
                        raw_lyrics=extracted,
                        source="web",
                        snippet=make_snippet(extracted),
                    )
                )

        return items

    def search_lyrics(self, query: str) -> LyricsSearchResponse:
        """Cascade: 1) Offline Vault, 2) LRCLIB, 3) DDGS web fallback if LRCLIB misses."""
        cleaned_query = (query or "").strip()
        if not cleaned_query:
            raise LyricsEngineError("Search query must not be empty.", 400)

        # 1. Local SQLite Vault (always runs first, offline-ready)
        vault_rows = self.vault.search_songs(cleaned_query, limit=8)
        results: list[LyricsSearchItem] = []
        seen_keys: set[tuple[str, str]] = set()

        for row in vault_rows:
            seen_keys.add((fold_for_search(row["title"]), fold_for_search(row["artist"])))
            results.append(
                LyricsSearchItem(
                    id=row["id"],
                    revision=row["revision"],
                    title=row["title"],
                    artist=row["artist"],
                    language=row["language"],
                    raw_lyrics=row["raw_lyrics"],
                    source="vault",
                    snippet=make_snippet(row["raw_lyrics"]),
                )
            )
        vault_count = len(results)

        # 2. LRCLIB online lookup
        online_items: list[LyricsSearchItem] = []
        offline = False
        warning: str | None = None

        try:
            online_items = self._search_lrclib(cleaned_query, timeout=5.0)
        except Exception as exc:
            logger.info("LRCLIB lookup failed for '%s': %s", cleaned_query, exc)
            offline = True
            warning = "Online lookup unavailable (offline mode). Showing Local Vault results."

        # 3. DDGS web fallback when LRCLIB returned zero results and we're not clearly offline
        if not online_items and not offline:
            try:
                online_items = self._search_web_fallback(cleaned_query, total_budget_sec=8.0)
            except Exception as exc:
                logger.info("DDGS web fallback failed for '%s': %s", cleaned_query, exc)
                offline = True
                warning = "Web lyrics fallback unavailable. Showing Local Vault results."

        online_added = 0
        for item in online_items:
            key = (fold_for_search(item.title), fold_for_search(item.artist))
            if key in seen_keys:
                continue
            seen_keys.add(key)
            results.append(item)
            online_added += 1

        return LyricsSearchResponse(
            query=cleaned_query,
            results=results,
            vault_count=vault_count,
            online_count=online_added,
            offline=offline,
            warning=warning,
        )

    def export_lyrics_txt(
        self,
        request: LyricsExportRequest,
        *,
        save_to_vault: bool = True,
        existing_song: dict[str, Any] | None = None,
    ) -> LyricsExportResponse:
        """Format lyrics, optionally upsert to vault.db, and atomically write sanitized .txt to /data/exports/."""
        formatted = format_lyrics(
            LyricsFormatRequest(
                raw_lyrics=request.raw_lyrics,
                strip_headers=request.strip_headers,
                slide_lines=request.slide_lines,
                clean_caps_punctuation=request.clean_caps_punctuation,
                ascii_fallback=request.ascii_fallback,
            )
        )

        if not formatted.slide_count:
            raise LyricsEngineError("Nothing to export after formatting. Check your lyrics and header option.")
        export_dir = self.config_manager.export_folder()
        if save_to_vault or existing_song is None:
            saved_row = self.vault.upsert_song(
                title=request.title,
                artist=request.artist,
                language=request.language,
                raw_lyrics=request.raw_lyrics,
                source=request.source,
                expected_revision=request.expected_revision,
            )
        else:
            saved_row = existing_song

        self.config_manager.ensure_runtime_dirs()
        with TemporaryDirectory(dir=self.config_manager.temp_dir, prefix="lyrics-") as tmp:
            staged = Path(tmp) / "slides.txt"
            staged.write_text(formatted.formatted_text + "\n", encoding="utf-8", newline="\n")
            dest_path = atomic_deliver(staged, export_dir, request.title, ".txt")

        return LyricsExportResponse(
            filename=dest_path.name,
            path=str(dest_path),
            slide_count=formatted.slide_count,
            song=VaultSongResponse(**saved_row),
        )
