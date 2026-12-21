"""Pydantic schemas for EasyWorship 7 Media Sidekick."""

import re
from pathlib import PureWindowsPath
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

DEFAULT_EW7_VIDEOS_DIR = (
    r"C:\Users\Public\Documents\Softouch\EasyWorship\Default\v7\Resources\Videos"
)
DEFAULT_EW7_AUDIO_DIR = (
    r"C:\Users\Public\Documents\Softouch\EasyWorship\Default\v7\Resources\Audio"
)
DEFAULT_SLIDES_OUTPUT_DIR = "./data/exports"


class AppSettings(BaseModel):
    """Persistent application configuration stored in /data/config.json."""

    ew7_videos_dir: str = Field(default=DEFAULT_EW7_VIDEOS_DIR, min_length=1)
    ew7_audio_dir: str = Field(default=DEFAULT_EW7_AUDIO_DIR, min_length=1)
    slides_output_dir: str = Field(default=DEFAULT_SLIDES_OUTPUT_DIR, min_length=1)
    default_slide_lines: Literal[2, 4] = 2
    default_video_preset: Literal["720p", "1080p", "mp3"] = "720p"
    default_loudnorm: bool = True
    default_ascii_fallback: bool = False
    lan_bind: bool = False

    @field_validator("ew7_videos_dir", "ew7_audio_dir", "slides_output_dir")
    @classmethod
    def validate_non_blank_path(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Directory path must not be blank.")
        path = PureWindowsPath(cleaned)
        if (any(part.endswith((" ", ".")) or any(ord(c) < 32 for c in part)
                or re.fullmatch(r"(?i)(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³])",
                                part.partition(".")[0].rstrip()) for part in path.parts)
                or cleaned.startswith(("\\\\", "//")) or ".." in path.parts
                or any(c in cleaned for c in '\0<>|"*?') or ":" in cleaned[len(path.drive):]
                or (path.drive and not path.root)
                or any(part.rstrip(" .").casefold() in {"songs.db", "reference_v1_1"} for part in path.parts)):
            raise ValueError("Choose a local folder without parent traversal or reserved paths.")
        return cleaned

    @field_validator("slides_output_dir")
    @classmethod
    def local_exports(cls, value: str) -> str:
        parts = PureWindowsPath(value).parts
        reserved = {"export_history", "templates", "scripture_prep", "slide_designs", "dev_ew7", "config.json", "slide_config.json", "corrections.txt",
                    "bible_cache.json", "kjv_bible.json", "sidekick.pid", "sidekick.log", "sidekick.log.1",
                    "vault.db", "vault.db-shm", "vault.db-wal", "vault.db-journal"}
        if len(parts) < 2 or parts[0] != "data" or parts[1].casefold() in reserved:
            raise ValueError("Use a relative export folder under data, such as ./data/exports.")
        return value.replace("\\", "/")


class SettingsResponse(AppSettings):
    """Settings response enriched with live resolved target folders."""

    can_manage: bool = True
    dev_mode: bool
    active_videos_dir: str
    active_audio_dir: str


class HealthResponse(BaseModel):
    """System dependency and folder readiness snapshot."""

    status: Literal["ok", "degraded"]
    dev_mode: bool
    ew7_videos_ok: bool
    ew7_audio_ok: bool
    yt_dlp_ok: bool
    ffmpeg_ok: bool
    deno_ok: bool
    ffprobe_ok: bool = False
    yt_dlp_version: str | None = None
    active_videos_dir: str
    active_audio_dir: str


class YtDlpUpdateResponse(BaseModel):
    """Structured result returned by POST /api/settings/update-ytdlp."""

    status: Literal["updated", "up_to_date", "offline", "error"]
    old_version: str | None = None
    new_version: str | None = None
    message: str
    output: str = ""


class MediaSearchItem(BaseModel):
    """Single YouTube search result returned by /api/media/search."""

    id: str = ""
    title: str
    channel: str = ""
    duration: int | None = None
    duration_text: str = "--:--"
    thumbnail: str | None = None
    url: str


class MediaSearchResponse(BaseModel):
    """Top-5 YouTube search response."""

    query: str
    results: list[MediaSearchItem]


class MediaInspectRequest(BaseModel):
    """Request body for single-URL metadata inspection."""

    url: str = Field(min_length=1, max_length=4096)


class MediaInspectResponse(BaseModel):
    """Metadata returned by /api/media/inspect."""

    title: str
    channel: str = ""
    duration: int | None = None
    duration_text: str = "--:--"
    thumbnail: str | None = None
    url: str
    sanitized_filename: str


class MediaDownloadRequest(BaseModel):
    """Request body to enqueue an atomic media download job."""

    url: str = Field(min_length=1, max_length=4096)
    preset: Literal["720p", "1080p", "mp3"] = "720p"
    start_time: str | None = Field(default=None, max_length=32)
    end_time: str | None = Field(default=None, max_length=32)
    loudnorm: bool | None = None
    title_override: str | None = Field(default=None, max_length=1024)


class MediaDownloadStartResponse(BaseModel):
    """Response returned immediately when a download job starts."""

    job_id: str
    status: str


class MediaProgressEvent(BaseModel):
    """SSE payload emitted by /api/media/progress/{job_id}."""

    status: str
    percent: float = 0.0
    speed: str = ""
    destination: str | None = None
    local_fallback: bool = False
    filename: str | None = None
    error: str | None = None


class VaultSongSaveRequest(BaseModel):
    """Request body to save or update a song in /data/vault.db."""

    # Missing for older API clients, empty for new songs in the editor.
    expected_revision: str | None = Field(default=None, max_length=64)
    title: str = Field(min_length=1, max_length=300)
    artist: str = Field(default="", max_length=300)
    language: str = Field(default="en", max_length=48)
    raw_lyrics: str = Field(min_length=1, max_length=60000)
    source: Literal["vault", "lrclib", "web", "manual"] = "manual"

    @field_validator("title", "raw_lyrics")
    @classmethod
    def validate_non_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field must not be blank.")
        return value.strip()


class VaultSongResponse(BaseModel):
    """Serialized song record from /data/vault.db."""

    id: int
    title: str
    artist: str = ""
    language: str = "en"
    raw_lyrics: str
    source: str = "manual"
    created_at: str = ""
    updated_at: str = ""
    revision: str = ""


class LyricsSearchItem(BaseModel):
    """Unified lyric search result across Vault, LRCLIB, and Web."""

    id: int | None = None
    title: str
    artist: str = ""
    language: str = "en"
    raw_lyrics: str
    source: Literal["vault", "lrclib", "web", "manual"]
    snippet: str = ""
    revision: str = ""


class LyricsSearchResponse(BaseModel):
    """Aggregated response from /api/lyrics/search."""

    query: str
    results: list[LyricsSearchItem]
    vault_count: int = 0
    online_count: int = 0
    offline: bool = False
    warning: str | None = None


class LyricsFormatRequest(BaseModel):
    """Projection hygiene formatting request for /api/lyrics/format."""

    raw_lyrics: str = Field(default="", max_length=60000)
    strip_headers: bool = True
    slide_lines: Literal[2, 4] = 2
    clean_caps_punctuation: bool = True
    ascii_fallback: bool = False


class LyricsFormatResponse(BaseModel):
    """Formatted blank-line EasyWorship slide text and slide array."""

    formatted_text: str
    slides: list[str]
    slide_count: int


class LyricsExportRequest(BaseModel):
    """Request to format, auto-save to vault, and atomically export .txt."""

    # Missing for older API clients, empty for new songs in the editor.
    expected_revision: str | None = Field(default=None, max_length=64)
    title: str = Field(min_length=1, max_length=300)
    artist: str = Field(default="", max_length=300)
    language: str = Field(default="en", max_length=48)
    raw_lyrics: str = Field(min_length=1, max_length=60000)
    source: Literal["vault", "lrclib", "web", "manual"] = "manual"
    strip_headers: bool = True
    slide_lines: Literal[2, 4] = 2
    clean_caps_punctuation: bool = True
    ascii_fallback: bool = False

    @field_validator("title", "raw_lyrics")
    @classmethod
    def validate_non_blank_export(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field must not be blank.")
        return value.strip()


class LyricsExportResponse(BaseModel):
    """Result returned by /api/lyrics/export."""

    filename: str
    path: str
    slide_count: int
    song: VaultSongResponse


class SetlistParseRequest(BaseModel):
    """Request body for parsing a raw WhatsApp setlist message."""

    raw_text: str = Field(default="", max_length=24000)


class SetlistItem(BaseModel):
    """Editable confirmation checklist item produced by /api/setlist/parse."""

    id: str = Field(min_length=1, max_length=80)
    kind: Literal["song", "media"]
    title: str = Field(default="", max_length=300)
    url: str | None = Field(default=None, max_length=4096)
    checked: bool = True
    preset: Literal["720p", "1080p", "mp3"] = "720p"
    loudnorm: bool = True
    start_time: str | None = Field(default=None, max_length=32)
    end_time: str | None = Field(default=None, max_length=32)
    in_vault: bool = False
    vault_song_id: int | None = Field(default=None, ge=1, le=2**63 - 1)
    vault_title: str | None = None
    chosen_revision: str | None = Field(default=None, max_length=64)


class SetlistParseResponse(BaseModel):
    """Parsed checklist returned by /api/setlist/parse (no downloads yet)."""

    items: list[SetlistItem]
    song_count: int
    media_count: int
    skipped_lines: int = 0


class SetlistRunRequest(BaseModel):
    """User-confirmed checklist submitted to /api/setlist/run."""

    items: list[SetlistItem] = Field(max_length=60)
    vault_only: bool = False


class SetlistRunStartResponse(BaseModel):
    """Immediate response when a sequential setlist prep batch starts."""

    job_id: str
    status: str
    total: int


class SetlistItemResult(BaseModel):
    """Per-item live status and outcome inside a setlist prep batch."""

    id: str
    kind: Literal["song", "media"]
    title: str
    url: str | None = None
    preset: Literal["720p", "1080p", "mp3"] = "720p"
    status: Literal["pending", "running", "done", "needs_review", "error", "cancelled"] = "pending"
    message: str = ""
    local_fallback: bool = False
    filename: str | None = None
    source: str | None = None
    formatted_text: str | None = None
    slide_count: int | None = None
    song: VaultSongResponse | None = None
    error: str | None = None


class SetlistBatchProgressEvent(BaseModel):
    """SSE payload emitted by /api/setlist/progress/{job_id}."""

    job_id: str
    status: Literal["running", "completed", "cancelled"]
    completed: int
    total: int
    current_item_id: str | None = None
    done: bool = False
    items: list[SetlistItemResult]


HEX_COLOR_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")


def _normalize_hex_color(value: str) -> str:
    match = HEX_COLOR_RE.match((value or "").strip())
    if not match:
        raise ValueError("Color must be a 6-digit hex code such as #FAF7F2.")
    return f"#{match.group(1).upper()}"


class SlideConfig(BaseModel):
    """Persistent IPHC Slide Generator settings stored in /data/slide_config.json."""

    max_chars_text: int = Field(default=210, ge=80, le=600)
    light_color: str = Field(default="#FAF7F2")
    muted_color: str = Field(default="#A8A29E")
    accent_color_override: str | None = None
    title_font_min: int = Field(default=34, ge=16, le=72)
    title_font_max: int = Field(default=54, ge=16, le=96)
    point_font_min: int = Field(default=26, ge=14, le=60)
    point_font_max: int = Field(default=36, ge=14, le=72)
    verse_font_min: int = Field(default=16, ge=10, le=40)
    verse_font_max: int = Field(default=24, ge=10, le=48)
    confession_font_min: int = Field(default=26, ge=14, le=60)
    confession_font_max: int = Field(default=36, ge=14, le=72)
    selected_template: str = ""
    split_decks: bool = True

    @field_validator("light_color", "muted_color")
    @classmethod
    def validate_required_hex(cls, value: str) -> str:
        return _normalize_hex_color(value)

    @field_validator("accent_color_override")
    @classmethod
    def validate_optional_hex(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return _normalize_hex_color(value)

    @model_validator(mode="after")
    def validate_font_ranges(self) -> "SlideConfig":
        pairs = (
            ("title", self.title_font_min, self.title_font_max),
            ("point", self.point_font_min, self.point_font_max),
            ("verse", self.verse_font_min, self.verse_font_max),
            ("confession", self.confession_font_min, self.confession_font_max),
        )
        for label, lo, hi in pairs:
            if lo > hi:
                raise ValueError(f"{label}_font_min ({lo}) must not exceed {label}_font_max ({hi}).")
        return self


class CorrectionRule(BaseModel):
    """Single wrong => right text replacement rule from /data/corrections.txt."""

    wrong: str
    right: str


class CorrectionsResponse(BaseModel):
    """Serialized /data/corrections.txt content and parsed active rules."""

    raw_text: str
    rules: list[CorrectionRule]


class CorrectionsUpdateRequest(BaseModel):
    """Request body for saving /data/corrections.txt."""

    raw_text: str = Field(max_length=20000)


class SlideTemplateInfo(BaseModel):
    """Metadata and prototype validation status for a .pptx template."""

    name: str
    path: str
    source: Literal["default", "custom"]
    valid: bool
    missing_styles: list[str] = Field(default_factory=list)


class SlideTemplatesResponse(BaseModel):
    """Available .pptx templates and current selection."""

    templates: list[SlideTemplateInfo]
    selected_template: str
    default_template: str | None = None


class ServiceDate(BaseModel):
    iso: str = ""
    display: str = ""
    time: str = ""
    confidence: Literal["high", "review", "missing", "manual"] = "missing"
    evidence: str = "Enter the service date from the bulletin."


class SlideDesign(BaseModel, extra="forbid"):
    """Sparse overrides. Missing values inherit the original IPHC shapes."""

    font: Literal["Tahoma", "Arial", "Calibri", "Aptos", "Georgia", "Verdana",
                  "Segoe UI", "Times New Roman", "Trebuchet MS"] | None = None
    size: int | None = Field(default=None, ge=10, le=96)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    bold: bool | None = None
    italic: bool | None = None
    underline: bool | None = None
    align: Literal["left", "center", "right", "justify"] | None = None
    spacing: float | None = Field(default=None, ge=0.9, le=2.0, allow_inf_nan=False)
    background: str | None = Field(default=None, pattern=r"^(#[0-9A-Fa-f]{6}|[0-9a-f]{64})$")
    logo: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    corner: Literal["top-left", "top-right", "bottom-left", "bottom-right"] | None = None
    scale: int | None = Field(default=None, ge=5, le=20)


class SlideItem(BaseModel):
    """Structured single slide description shared between preview and .pptx builder."""

    type: Literal["title", "heading_points", "point", "heading_confessions", "confession", "reading", "passage"]
    n: int | None = None
    title: str = ""
    date: str = ""
    details: list[str] = Field(default_factory=list)
    body: str = Field(default="", max_length=12000)
    ref: str = Field(default="", max_length=240)
    verse: str = Field(default="", max_length=20000)
    design: SlideDesign | None = None


class BulletinSection(BaseModel):
    name: str
    slides: list[SlideItem]
    hymn: str = ""


class SlidePreviewRequest(BaseModel):
    """Request body for POST /api/slides/preview."""

    service_date_text: str | None = Field(default=None, max_length=80)

    raw_text: str | None = Field(default=None, max_length=100000)
    slides: list[SlideItem] | None = Field(default=None, max_length=250)
    template_path: str | None = None
    config_override: SlideConfig | None = None


class SlidePreviewResponse(BaseModel):
    """Slide-by-slide preview and actionable warnings returned before building .pptx."""

    raw_text: str = ""
    service_date: ServiceDate = Field(default_factory=ServiceDate)
    sections: list[BulletinSection] = Field(default_factory=list)
    slides: list[SlideItem]
    warnings: list[str] = Field(default_factory=list)
    matched_corrections: list[str] = Field(default_factory=list)
    unmatched_corrections: list[str] = Field(default_factory=list)
    template_ok: bool = True
    template_path: str = ""
    prayer_slide_count: int = 0
    confession_slide_count: int = 0


class ExportOptions(BaseModel):
    on_conflict: Literal["ask", "version", "replace"] = "version"
    confirmation: str = Field(default="", pattern=r"^(?:[a-f0-9]{64})?$")
    theme: str = Field(default="", max_length=250)


class ExportConflict(BaseModel):
    filenames: list[str]
    confirmation: str


class SlideGenerateRequest(ExportOptions):
    """Request body for POST /api/slides/generate."""

    deck_name: str = Field(default="IPHC_Service", min_length=1)
    service_date: str | None = Field(default=None, pattern=r"^20[0-9]{2}-[0-9]{2}-[0-9]{2}$")
    service_name: str = Field(default="", max_length=55)
    raw_text: str | None = Field(default=None, max_length=100000)
    slides: list[SlideItem] | None = Field(default=None, max_length=250)
    template_path: str | None = None
    split_decks: bool | None = None


class GeneratedDeckFile(BaseModel):
    """Single generated .pptx deck metadata."""

    id: str
    deck_type: Literal["prayer_points", "confessions", "service", "combined", "scripture"]
    filename: str
    path: str
    slide_count: int


class SlideGenerateResponse(BaseModel):
    """Response returned by POST /api/slides/generate."""

    desktop: bool = False
    conflict: ExportConflict | None = None
    files: list[GeneratedDeckFile]
    warnings: list[str] = Field(default_factory=list)




