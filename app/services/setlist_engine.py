"""WhatsApp Setlist Parser and Sequential Batch Prep Engine."""

from __future__ import annotations

import logging
import re
import threading
import unicodedata
import uuid
from dataclasses import dataclass, field

from app.config import ConfigManager
from app.database import SongConflict, SongsVault, fold_for_search
from app.models import (
    LyricsExportRequest,
    LyricsFormatRequest,
    LyricsSearchItem,
    SetlistBatchProgressEvent,
    SetlistItem,
    SetlistItemResult,
    SetlistParseResponse,
)
from app.progress import register_job
from app.services.lyrics_engine import LyricsEngine, LyricsEngineError, format_lyrics
from app.services.media_engine import MediaEngine, MediaEngineError, validate_trim_range

logger = logging.getLogger(__name__)

# WhatsApp export/copy line prefixes:
#   [12/12/2026, 8:42 PM] Worship Leader: ...
#   12/12/26, 20:15 - Sis. Ama: ...
WA_BRACKET_PREFIX_RE = re.compile(
    r"^\s*\[\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4},?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s*[APap][Mm])?\]\s*[^:\n]{1,60}:\s*"
)
WA_DASH_PREFIX_RE = re.compile(
    r"^\s*\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4},?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s*[APap][Mm])?\s*[-–—]\s*[^:\n]{1,60}:\s*"
)
ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\ufeff\u202a-\u202e\ufe0f\u20e3]")
URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
LEADING_LIST_MARKER_RE = re.compile(
    r"^\s*(?:(?:\d{1,2}|[a-zA-Z])[.)\]]\s+|\d{1,2}\s*[-–—]\s+|[-*•▪▫◦‣➤►➔👉🎵🎶🎤🙏🔥✨✅▶️–—]+\s*)+"
)
INLINE_TIME_RANGE_RE = re.compile(
    r"\(?\s*(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d{1,3})?)\s*(?:[-–—]|to)\s*(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d{1,3})?)\s*\)?",
    re.IGNORECASE,
)

WA_SYSTEM_PHRASES = (
    "<media omitted>",
    "image omitted",
    "video omitted",
    "audio omitted",
    "this message was deleted",
    "you deleted this message",
    "messages and calls are end-to-end encrypted",
)

SECTION_HEADERS = {
    "praise",
    "worship",
    "praise & worship",
    "praise and worship",
    "praise songs",
    "worship songs",
    "announcements",
    "announcement",
    "offertory",
    "offering",
    "opening prayer",
    "closing prayer",
    "benediction",
    "altar call",
    "sermon",
    "word",
    "choir ministration",
    "special ministration",
    "special song",
    "sunday service",
    "sunday setlist",
    "setlist",
    "song list",
    "songs",
    "songs for sunday",
    "order of service",
    "rehearsal",
    "videos",
    "video links",
    "links",
    "media",
}

CHAT_FILLER_PREFIXES = (
    "good morning",
    "good afternoon",
    "good evening",
    "hello team",
    "hi team",
    "hello everyone",
    "hi everyone",
    "dear team",
    "please prepare",
    "pls prepare",
    "kindly prepare",
    "please find",
    "here is the",
    "here are the",
    "see you at",


    "thanks everyone",
    "thanks team",

    "happy sunday",
    "media team",
)


class SetlistEngineError(Exception):
    """Structured error raised by SetlistEngine."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _strip_emojis(text: str) -> str:
    """Remove decorative emojis/symbols while keeping Ghanaian UTF-8 letters and punctuation."""
    cleaned_chars: list[str] = []
    for ch in text:
        cat = unicodedata.category(ch)
        # Skip 'So' (Symbol, other -> emojis/pictographs) and 'Sk' (modifier symbols)
        if cat in {"So", "Sk"}:
            cleaned_chars.append(" ")
        else:
            cleaned_chars.append(ch)
    return " ".join("".join(cleaned_chars).split())


def _strip_whatsapp_prefix(line: str) -> str:
    cleaned = ZERO_WIDTH_RE.sub("", line or "")
    cleaned = WA_BRACKET_PREFIX_RE.sub("", cleaned)
    cleaned = WA_DASH_PREFIX_RE.sub("", cleaned)
    return cleaned.strip()


def _clean_candidate_text(text: str) -> str:
    cleaned = _strip_emojis(text)
    cleaned = LEADING_LIST_MARKER_RE.sub("", cleaned).strip()
    cleaned = re.sub(r"^[\s\-–—|:]+|[\s\-–—|]+$", "", cleaned).strip()
    return cleaned


def _is_noise_or_section_header(cleaned: str) -> bool:
    if not cleaned:
        return True
    lower = cleaned.lower().strip()

    if any(phrase in lower for phrase in WA_SYSTEM_PHRASES):
        return True

    # Standalone section header ending with ":" (unless it contains digits like a time hint 0:45)
    if lower.endswith(":") and not re.search(r"\d:\d{2}", lower):
        return True

    normalized_label = lower.rstrip(":").strip()
    if normalized_label in SECTION_HEADERS:
        return True

    # Conversational greetings / sign-offs (without losing short real titles like "Aseda" or "Mɛkra")
    if lower.rstrip("!. ") in {"thank you", "god bless", "god bless you", "god bless you all", "shalom"}:
        return True
    if any(lower.startswith(prefix) for prefix in CHAT_FILLER_PREFIXES):
        return True

    # Must contain at least 2 alphanumeric / letter characters
    alpha_chars = [ch for ch in cleaned if ch.isalnum()]
    if len(alpha_chars) < 2:
        return True

    return False


def parse_whatsapp_setlist(
    raw_text: str,
    *,
    vault: SongsVault,
    config_manager: ConfigManager,
) -> SetlistParseResponse:
    """Parse raw WhatsApp setlist text into an editable confirmation checklist (offline-only)."""
    if not (raw_text or "").strip():
        raise SetlistEngineError("Please paste a WhatsApp setlist message first.", 400)

    settings = config_manager.load_settings()
    default_preset = settings.default_video_preset
    default_loudnorm = settings.default_loudnorm

    items: list[SetlistItem] = []
    seen_clips: set[tuple[str, str | None, str | None]] = set()
    seen_songs: set[str] = set()
    skipped_lines = 0
    counter = 0

    if len(raw_text) > 24000:
        raise SetlistEngineError("Paste a shorter setlist.", 422)
    for raw_line in raw_text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = _strip_whatsapp_prefix(raw_line)
        if not line:
            continue

        if len(line) > 2048:
            raise SetlistEngineError("Split long entries onto separate lines.", 422)
        urls = URL_RE.findall(line)
        if urls:
            # Extract non-URL hint text on this same line
            non_url_text = URL_RE.sub(" ", line)
            start_hint: str | None = None
            end_hint: str | None = None
            ranges = INLINE_TIME_RANGE_RE.findall(non_url_text)
            if len(ranges) > 1:
                raise SetlistEngineError("Put each clip on its own line with the link and one time range.", 422)
            if ranges:
                # Keep invalid ranges visible for correction. Dropping them would
                # silently turn a requested excerpt into the entire recording.
                start_hint, end_hint = ranges[0]
                non_url_text = INLINE_TIME_RANGE_RE.sub(" ", non_url_text)

            label_hint = _clean_candidate_text(non_url_text)
            if _is_noise_or_section_header(label_hint):
                label_hint = ""

            if len(label_hint) > 300:
                raise SetlistEngineError("Use up to 300 characters per media title.", 422)

            for raw_url in urls:
                clean_url = raw_url.rstrip(").,;!?]}>")
                clip = (clean_url, start_hint, end_hint)
                if not clean_url or clip in seen_clips:
                    skipped_lines += int(len(urls) == 1)
                    continue
                if counter >= 60:
                    raise SetlistEngineError("Use up to 60 entries at a time.", 422)
                seen_clips.add(clip)
                counter += 1
                items.append(
                    SetlistItem(
                        id=f"item-{counter}",
                        kind="media",
                        title=label_hint,
                        url=clean_url,
                        checked=True,
                        preset=default_preset,
                        loudnorm=default_loudnorm,
                        start_time=start_hint,
                        end_time=end_hint,
                    )
                )
            continue

        cleaned = _clean_candidate_text(line)
        if _is_noise_or_section_header(cleaned):
            skipped_lines += 1
            continue

        song_key = fold_for_search(cleaned)
        if not song_key or song_key in seen_songs:
            skipped_lines += 1
            continue
        seen_songs.add(song_key)

        # Offline-only Local Vault check (zero network calls)
        if counter >= 60 or len(cleaned) > 240:
            raise SetlistEngineError("Use up to 60 entries and 240 characters per title.", 422)

        counter += 1
        items.append(
            SetlistItem(
                id=f"item-{counter}",
                kind="song",
                title=cleaned,
                url=None,
                checked=True,
                preset=default_preset,
                loudnorm=default_loudnorm,
            )
        )

    matches = vault.setlist_matches(seen_songs)
    for item in items:
        if item.kind == "song" and (hit := matches.get(fold_for_search(item.title))):
            item.in_vault = True
            item.vault_song_id, item.vault_title = hit

    song_count = sum(1 for item in items if item.kind == "song")
    media_count = sum(1 for item in items if item.kind == "media")
    return SetlistParseResponse(
        items=items,
        song_count=song_count,
        media_count=media_count,
        skipped_lines=skipped_lines,
    )


@dataclass
class SetlistBatchState:
    """Thread-safe container tracking sequential batch progress and SSE event history."""

    job_id: str
    items: list[SetlistItemResult]
    status: str = "running"
    completed: int = 0
    current_item_id: str | None = None
    done: bool = False
    cancel: threading.Event = field(default_factory=threading.Event)
    vault_only: bool = False
    version: int = 0
    history: list[SetlistBatchProgressEvent] = field(default_factory=list)
    condition: threading.Condition = field(default_factory=threading.Condition)

    def snapshot(self) -> SetlistBatchProgressEvent:
        return SetlistBatchProgressEvent(
            job_id=self.job_id,
            status=self.status,
            completed=self.completed,
            total=len(self.items),
            current_item_id=self.current_item_id,
            done=self.done,
            items=[item.model_copy(deep=True) for item in self.items],
        )

    def emit(self) -> None:
        with self.condition:
            self.history.append(self.snapshot())
            self.version += 1
            del self.history[:-3]
            self.condition.notify_all()


class SetlistEngine:
    """Manages WhatsApp setlist parsing and sequential failure-isolated batch execution."""

    def __init__(
        self,
        config_manager: ConfigManager,
        vault: SongsVault,
        lyrics_engine: LyricsEngine,
        media_engine: MediaEngine,
    ) -> None:
        self.config_manager = config_manager
        self.vault = vault
        self.lyrics_engine = lyrics_engine
        self.media_engine = media_engine
        self._batches: dict[str, SetlistBatchState] = {}
        self._lock = threading.Lock()

    def parse(self, raw_text: str) -> SetlistParseResponse:
        return parse_whatsapp_setlist(
            raw_text,
            vault=self.vault,
            config_manager=self.config_manager,
        )

    def get_batch(self, job_id: str) -> SetlistBatchState | None:
        with self._lock:
            return self._batches.get(job_id)

    def has_active_batches(self) -> bool:
        """Return True if any setlist prep batch is currently running."""
        with self._lock:
            return any(not batch.done for batch in self._batches.values())

    def start_batch(self, items: list[SetlistItem], *, vault_only: bool = False) -> SetlistBatchState:
        """Start sequential execution of user-confirmed checklist items."""
        confirmed = [item for item in items if item.checked]
        if len({item.id for item in confirmed}) != len(confirmed):
            raise SetlistEngineError("Checklist rows must have unique IDs.", 422)
        if vault_only and any(item.kind == "media" for item in confirmed):
            raise SetlistEngineError("Uncheck media links or enable online prep.", 422)
        if not confirmed:
            raise SetlistEngineError("Select at least one checklist item to run.", 400)

        job_id = uuid.uuid4().hex[:12]
        result_items = [
            SetlistItemResult(
                id=item.id,
                kind=item.kind,
                title=item.title.strip() or (item.url or "Untitled Item"),
                url=item.url,
                preset=item.preset,
                status="pending",
                message="Queued",
            )
            for item in confirmed
        ]
        batch = SetlistBatchState(job_id=job_id, items=result_items, vault_only=vault_only)
        batch.emit()

        with self._lock:
            self.media_engine.check_idle_updater()
            register_job(self._batches, batch, limit=1, retained=3)

        worker = threading.Thread(
            target=self._run_batch_worker,
            args=(batch, confirmed),
            daemon=False,
            name=f"setlist-batch-{job_id}",
        )
        try:
            worker.start()
        except RuntimeError:
            with self._lock:
                self._batches.pop(job_id, None)
            raise
        return batch

    def _run_batch_worker(
        self,
        batch: SetlistBatchState,
        confirmed: list[SetlistItem],
    ) -> None:
        try:
            for idx, item in enumerate(confirmed):
                if batch.cancel.is_set():
                    for pending in batch.items[idx:]:
                        pending.status = "cancelled"
                        pending.message = "Skipped by operator"
                    break
                res_slot = batch.items[idx]
                batch.current_item_id = item.id
                res_slot.status = "running"
                res_slot.message = (
                    "Searching lyrics..."
                    if item.kind == "song"
                    else f"Downloading ({item.preset.upper()})..."
                )
                batch.emit()

                try:
                    if item.kind == "song":
                        self._process_song_item(item, res_slot, batch.vault_only)
                    else:
                        self._process_media_item(batch.job_id, idx, item, res_slot)
                except SongConflict:
                    res_slot.status = "needs_review"
                    res_slot.message = "A saved version changed. Choose the song again."
                except (MediaEngineError, LyricsEngineError) as exc:
                    res_slot.status = "error"
                    res_slot.error = exc.message
                    res_slot.message = exc.message
                except Exception:  # pragma: no cover - defensive isolation
                    logger.exception("Setlist item %s failed unexpectedly", item.id)
                    res_slot.status = "error"
                    res_slot.error = "Check the booth console and retry this item."
                    res_slot.message = res_slot.error
                finally:
                    batch.completed += 1
                    batch.emit()
        finally:
            with batch.condition:
                batch.current_item_id = None
                batch.status = "cancelled" if batch.completed < len(batch.items) else "completed"
                batch.done = True
                batch.emit()

    def _process_song_item(self, item: SetlistItem, res_slot: SetlistItemResult, vault_only: bool) -> None:
        query = (item.title or "").strip()
        if not query:
            res_slot.status = "needs_review"
            res_slot.message = "Missing song title."
            return

        if item.chosen_revision is not None:
            existing_row = self.vault.get_song(item.vault_song_id) if item.vault_song_id else None
            if (not existing_row or existing_row["revision"] != item.chosen_revision
                    or existing_row["title"] != query):
                res_slot.status = "needs_review"
                res_slot.message = "The selected song changed. Choose the version again."
                return
        else:
            existing_row = self.vault.exact_song(query)
        if existing_row:
            top = LyricsSearchItem(**{**existing_row, "source": "vault"})
        else:
            results = [] if vault_only else self.lyrics_engine.search_lyrics(query).results
            exact = [r for r in results if fold_for_search(r.title) == fold_for_search(query)]
            if len(exact) != 1 or exact[0].source == "vault":
                res_slot.status = "needs_review"
                res_slot.message = "Choose a saved version or add this song in Lyrics Rescue."
                return
            top = exact[0]
        settings = self.config_manager.load_settings()
        should_save = existing_row is None
        export_req = LyricsExportRequest(
            title=top.title,
            artist=top.artist,
            language=top.language,
            raw_lyrics=top.raw_lyrics,
            source=top.source,
            expected_revision="",
            strip_headers=True,
            slide_lines=settings.default_slide_lines,
            clean_caps_punctuation=True,
            ascii_fallback=settings.default_ascii_fallback,
        )
        export_res = self.lyrics_engine.export_lyrics_txt(
            export_req,
            save_to_vault=should_save,
            existing_song=existing_row,
        )
        formatted = format_lyrics(
            LyricsFormatRequest(
                raw_lyrics=top.raw_lyrics,
                strip_headers=True,
                slide_lines=settings.default_slide_lines,
                clean_caps_punctuation=True,
                ascii_fallback=settings.default_ascii_fallback,
            )
        )

        res_slot.status = "done"
        res_slot.source = top.source
        res_slot.filename = export_res.filename
        res_slot.slide_count = export_res.slide_count
        res_slot.formatted_text = formatted.formatted_text
        res_slot.song = export_res.song
        res_slot.message = f"Saved {export_res.filename}"

    def _process_media_item(
        self,
        batch_job_id: str,
        idx: int,
        item: SetlistItem,
        res_slot: SetlistItemResult,
    ) -> None:
        url = (item.url or "").strip()
        if not url:
            raise MediaEngineError("Media item is missing a URL.", 422)

        start_sec, end_sec = validate_trim_range(item.start_time, item.end_time)
        final_path = self.media_engine.execute_download_sync(
            url=url,
            preset=item.preset,
            start_sec=start_sec,
            end_sec=end_sec,
            loudnorm=item.loudnorm,
            title_override=item.title.strip() or None,
            job_id=f"sl-{batch_job_id[:8]}-{idx}",
        )
        folder_label = str(final_path.parent)
        res_slot.status = "done"
        res_slot.filename = final_path.name
        res_slot.local_fallback = self.config_manager.is_fallback_media(final_path)
        label = "Saved outside EasyWorship. Import from" if res_slot.local_fallback else "Saved to"
        res_slot.message = f"{label} {folder_label}: {final_path.name}"
