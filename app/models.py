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
    active_videos_dir: str
    active_audio_dir: str
