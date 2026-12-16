"""Pydantic schemas for EasyWorship 7 Media Sidekick."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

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
        return cleaned


class SettingsResponse(AppSettings):
    """Settings response enriched with live resolved target folders."""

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

    url: str = Field(min_length=1)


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

    url: str = Field(min_length=1)
    preset: Literal["720p", "1080p", "mp3"] = "720p"
    start_time: str | None = None
    end_time: str | None = None
    loudnorm: bool | None = None
    title_override: str | None = None


class MediaDownloadStartResponse(BaseModel):
    """Response returned immediately when a download job starts."""

    job_id: str
    status: str


class MediaProgressEvent(BaseModel):
    """SSE payload emitted by /api/media/progress/{job_id}."""

    status: str
    percent: float = 0.0
    speed: str = ""
    filename: str | None = None
    error: str | None = None


class VaultSongSaveRequest(BaseModel):
    """Request body to save or update a song in /data/vault.db."""

    title: str = Field(min_length=1)
    artist: str = ""
    language: str = "en"
    raw_lyrics: str = Field(min_length=1)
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


class LyricsSearchItem(BaseModel):
    """Unified lyric search result across Vault, LRCLIB, and Web."""

    id: int | None = None
    title: str
    artist: str = ""
    language: str = "en"
    raw_lyrics: str
    source: Literal["vault", "lrclib", "web", "manual"]
    snippet: str = ""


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

    raw_lyrics: str = ""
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

    title: str = Field(min_length=1)
    artist: str = ""
    language: str = "en"
    raw_lyrics: str = Field(min_length=1)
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

    raw_text: str = ""


class SetlistItem(BaseModel):
    """Editable confirmation checklist item produced by /api/setlist/parse."""

    id: str = Field(min_length=1)
    kind: Literal["song", "media"]
    title: str = ""
    url: str | None = None
    checked: bool = True
    preset: Literal["720p", "1080p", "mp3"] = "720p"
    loudnorm: bool = True
    start_time: str | None = None
    end_time: str | None = None
    in_vault: bool = False
    vault_song_id: int | None = None
    vault_title: str | None = None


class SetlistParseResponse(BaseModel):
    """Parsed checklist returned by /api/setlist/parse (no downloads yet)."""

    items: list[SetlistItem]
    song_count: int
    media_count: int
    skipped_lines: int = 0


class SetlistRunRequest(BaseModel):
    """User-confirmed checklist submitted to /api/setlist/run."""

    items: list[SetlistItem]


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
    status: Literal["pending", "running", "done", "needs_review", "error"] = "pending"
    message: str = ""
    filename: str | None = None
    source: str | None = None
    formatted_text: str | None = None
    slide_count: int | None = None
    song: VaultSongResponse | None = None
    error: str | None = None


class SetlistBatchProgressEvent(BaseModel):
    """SSE payload emitted by /api/setlist/progress/{job_id}."""

    job_id: str
    status: Literal["running", "completed"]
    completed: int
    total: int
    current_item_id: str | None = None
    done: bool = False
    items: list[SetlistItemResult]



