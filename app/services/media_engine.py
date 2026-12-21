"""Core Media Engine: portable yt-dlp/FFmpeg/Deno orchestration and atomic EW7 delivery."""

from __future__ import annotations

import errno
import ipaddress
import json
import logging
import os
import re
import shutil
import signal
import subprocess
import threading
import time
import uuid
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from app.config import ConfigManager, require_local_storage
from app.models import (
    MediaDownloadRequest,
    MediaInspectResponse,
    MediaProgressEvent,
    MediaSearchItem,
    YtDlpUpdateResponse,
)
from app.progress import register_job

logger = logging.getLogger(__name__)

PresetType = Literal["720p", "1080p", "mp3"]

WINDOWS_ILLEGAL_RE = re.compile(r'[\\/:*?"<>|\x00-\x1f\x7f]+')
WHITESPACE_RE = re.compile(r"\s+")
TIMESTAMP_RE = re.compile(r"^(?:(\d{1,2}):)?(\d{1,2}):(\d{2})(?:\.(\d{1,3}))?$")
PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)%")

RESERVED_WINDOWS_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL", "CONIN$", "CONOUT$", "CLOCK$",
    *(f"{prefix}{n}" for prefix in ("COM", "LPT") for n in "¹²³"),
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class MediaEngineError(Exception):
    """Structured error raised by MediaEngine operations."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def sanitize_filename(title: str, max_len: int = 120) -> str:
    """Strip Windows illegal filename chars, trim trailing dots/spaces, cap at max_len."""
    cleaned = WINDOWS_ILLEGAL_RE.sub("", title or "")
    cleaned = WHITESPACE_RE.sub(" ", cleaned).strip(" .")

    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip(" .")

    if not cleaned:
        return "media_download"

    stem, dot, rest = cleaned.partition(".")
    if stem.rstrip().upper() in RESERVED_WINDOWS_NAMES:
        cleaned = f"{stem.rstrip()}_media{dot}{rest}"
        if len(cleaned) > max_len:
            cleaned = cleaned[:max_len].rstrip(" .")

    return cleaned.encode("utf-16-le")[:max_len*2].decode("utf-16-le", "ignore").rstrip(" .")


def validate_media_url(url: str) -> str:
    """Validate that a user-supplied URL uses http(s) with a valid host."""
    cleaned = (url or "").strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        raise MediaEngineError("Please enter a valid http:// or https:// media URL.", 422)

    try:
        parsed = urlparse(cleaned)
        host = (parsed.hostname or "").lower().rstrip(".")
        if (parsed.scheme not in {"http", "https"} or parsed.username is not None
                or "\\" in cleaned or any(ord(ch) < 32 for ch in cleaned)
                or parsed.port == 0 or len(cleaned) > 4096 or "%" in host):
            raise ValueError
        try:
            addr = ipaddress.ip_address(host)
        except ValueError:
            if ("." not in host or host.endswith((".local", ".localhost", ".internal"))
                    or not re.fullmatch(r"[a-z0-9.-]+\.[a-z][a-z0-9-]*", host.encode("idna").decode())):
                raise ValueError from None
        else:
            if not addr.is_global or addr.is_multicast:
                raise ValueError
    except (ValueError, UnicodeError) as exc:
        raise MediaEngineError("Enter a public HTTP or HTTPS media link without login details.", 422) from exc
    return cleaned


def parse_timestamp(value: str | None) -> float | None:
    """Parse MM:SS or HH:MM:SS (with optional ms) into total seconds."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None

    match = TIMESTAMP_RE.match(cleaned)
    if not match:
        raise MediaEngineError(
            f"Invalid timestamp '{cleaned}'. Use MM:SS or HH:MM:SS (e.g. 01:30).",
            422,
        )

    hours_str, minutes_str, seconds_str, frac_str = match.groups()
    hours = int(hours_str) if hours_str is not None else 0
    minutes = int(minutes_str)
    seconds = int(seconds_str)
    fraction = float(f"0.{frac_str}") if frac_str else 0.0

    if seconds >= 60:
        raise MediaEngineError(
            f"Invalid timestamp '{cleaned}': seconds must be between 00 and 59.",
            422,
        )
    if hours_str is not None and minutes >= 60:
        raise MediaEngineError(
            f"Invalid timestamp '{cleaned}': minutes must be between 00 and 59 when hours are specified.",
            422,
        )

    return hours * 3600 + minutes * 60 + seconds + fraction


def validate_trim_range(start_time: str | None, end_time: str | None) -> tuple[float | None, float | None]:
    """Validate optional Start/End timestamps and ensure End > Start."""
    start_sec = parse_timestamp(start_time)
    end_sec = parse_timestamp(end_time)
    if end_sec is not None and end_sec <= (start_sec or 0):
        raise MediaEngineError("End timestamp must be greater than Start timestamp.", 422)
    return start_sec, end_sec


def format_ffmpeg_timestamp(seconds: float) -> str:
    """Format seconds into HH:MM:SS (or HH:MM:SS.mmm when fractional)."""
    whole = int(seconds)
    frac = round(seconds - whole, 3)
    if frac >= 1.0:
        whole += 1
        frac = 0.0
    hours, rem = divmod(whole, 3600)
    minutes, secs = divmod(rem, 60)
    if frac > 0:
        ms = int(round(frac * 1000))
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def format_duration(seconds: int | float | None) -> str:
    """Format duration seconds into human-readable M:SS or H:MM:SS."""
    if seconds is None:
        return "--:--"
    try:
        total = int(round(float(seconds)))
    except (TypeError, ValueError):
        return "--:--"
    if total < 0:
        return "--:--"
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def extract_thumbnail(entry: dict[str, Any]) -> str | None:
    """Return top-level thumbnail, falling back to the last entry in thumbnails."""
    thumb = entry.get("thumbnail")
    if isinstance(thumb, str) and thumb.strip():
        return thumb.strip()

    thumbnails = entry.get("thumbnails")
    if isinstance(thumbnails, list):
        for item in reversed(thumbnails):
            if isinstance(item, dict):
                url = item.get("url")
                if isinstance(url, str) and url.strip():
                    return url.strip()
    return None


def resolve_unique_destination(
    target_dir: Path, base_name: str, ext: str, max_base_len: int = 120
) -> Path:
    """Return a collision-safe destination path (Title.mp4 -> Title (2).mp4)."""
    clean_base = sanitize_filename(base_name, max_len=max_base_len)
    candidate = target_dir / f"{clean_base}{ext}"
    if not os.path.lexists(candidate):
        return candidate

    counter = 2
    while True:
        suffix = f" ({counter})"
        trimmed = clean_base[: max(1, max_base_len - len(suffix))].rstrip(" .")
        candidate = target_dir / f"{trimmed}{suffix}{ext}"
        if not os.path.lexists(candidate):
            return candidate
        counter += 1


_delivery_lock = threading.Lock()


def atomic_deliver(src: Path, dest_dir: Path, base_name: str, ext: str) -> Path:
    """Serialize filename selection through publication across all booth workers."""
    with _delivery_lock:
        return _deliver(src, dest_dir, base_name, ext)


def _publish_new(src: Path, dest: Path) -> None:
    """Publish without replacing a file created by Explorer or another process."""
    if os.name == "nt":
        os.rename(src, dest)  # Windows rename fails when dest exists.
    else:
        os.link(src, dest)
        try:
            src.unlink()
        except OSError:
            logger.warning("Source cleanup pending for %s", src)


def _deliver(src: Path, dest_dir: Path, base_name: str, ext: str) -> Path:
    require_local_storage(src, dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    staging = None
    try:
        for _ in range(20):
            dest = resolve_unique_destination(dest_dir, base_name, ext)
            try:
                _publish_new(staging or src, dest)
            except FileExistsError:
                continue
            except OSError as exc:
                if staging or (exc.errno != errno.EXDEV and getattr(exc, "winerror", None) != 17):
                    raise
                # Cross-drive delivery must finish copying before becoming visible.
                staging = dest_dir / f".{uuid.uuid4().hex}.ew7tmp"
                shutil.copy2(src, staging)
                continue
            if staging:
                staging = None
                try:
                    src.unlink()
                except OSError:
                    logger.warning("Source cleanup pending for %s", src)
            return dest
        raise FileExistsError("Repeated file conflicts. Choose another name.")
    finally:
        if staging:
            try:
                staging.unlink(missing_ok=True)
            except OSError:
                logger.warning("Could not remove temporary copy %s", staging)


def build_ytdlp_base_args(bin_dir: Path) -> list[str]:
    """Construct portable yt-dlp base arguments with explicit ffmpeg and deno paths."""
    yt_dlp = bin_dir / "yt-dlp.exe"
    deno = bin_dir / "deno.exe"
    return [
        str(yt_dlp), "--ignore-config", "--no-cache-dir", "--socket-timeout", "20",
        "--retries", "2", "--fragment-retries", "2",
        "--ffmpeg-location",
        str(bin_dir),
        "--js-runtimes",
        f"deno:{deno}",
    ]


def build_ytdlp_download_command(
    bin_dir: Path,
    url: str,
    preset: PresetType,
    output_template: Path,
) -> list[str]:
    """Build yt-dlp download command enforcing H.264/AAC preference for EW7."""
    cmd = [
        *build_ytdlp_base_args(bin_dir),
        "--no-playlist",
        "--newline", "--playlist-items", "1",
        "--progress-template",
        "download:EW7PROG|%(progress._percent_str)s|%(progress._speed_str)s",
        "--no-warnings",
        "-o",
        str(output_template),
    ]

    if preset == "720p":
        cmd.extend(
            [
                "-f",
                (
                    "bestvideo[height<=720][vcodec^=avc1]+bestaudio[acodec^=mp4a]/"
                    "best[height<=720][vcodec^=avc1]/"
                    "bestvideo[height<=720]+bestaudio/"
                    "best[height<=720]/best"
                ),
                "--merge-output-format",
                "mp4",
            ]
        )
    elif preset == "1080p":
        cmd.extend(
            [
                "-f",
                (
                    "bestvideo[height<=1080][vcodec^=avc1]+bestaudio[acodec^=mp4a]/"
                    "best[height<=1080][vcodec^=avc1]/"
                    "bestvideo[height<=1080]+bestaudio/"
                    "best[height<=1080]/best"
                ),
                "--merge-output-format",
                "mp4",
            ]
        )
    else:  # mp3
        cmd.extend(["-f", "bestaudio/best"])

    cmd.append(url)
    return cmd


def build_ffmpeg_command(
    bin_dir: Path,
    input_path: Path,
    output_path: Path,
    preset: PresetType,
    *,
    video_codec: str | None = None,
    audio_codec: str | None = None,
    start_sec: float | None = None,
    end_sec: float | None = None,
    loudnorm: bool = True,
) -> list[str]:
    """Build FFmpeg optimization command with fast H.264 copy path and EW7 codec guarantees."""
    ffmpeg = bin_dir / "ffmpeg.exe"
    cmd: list[str] = [str(ffmpeg), "-y", "-hide_banner", "-nostdin", "-abort_on", "empty_output", "-loglevel", "error"]

    if start_sec is not None:
        cmd.extend(["-ss", format_ffmpeg_timestamp(start_sec)])

    cmd.extend(["-protocol_whitelist", "file,pipe", "-i", str(input_path)])

    if end_sec is not None:
        duration = end_sec - (start_sec or 0.0)
        cmd.extend(["-t", format_ffmpeg_timestamp(duration)])

    if preset == "mp3":
        cmd.extend(["-vn", "-map", "0:a:0"])
        if loudnorm:
            cmd.extend(["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"])
        cmd.extend(["-c:a", "libmp3lame", "-q:a", "2", str(output_path)])
        return cmd

    cmd.extend(["-map", "0:V:0", "-map", "0:a:0?"])
    has_trim = start_sec is not None or end_sec is not None
    is_h264 = (video_codec or "").lower() == "h264"
    is_aac = (audio_codec or "").lower() == "aac"

    if is_h264 and not has_trim:
        cmd.extend(["-c:v", "copy"])
    else:
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-vf",
                "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                "-pix_fmt",
                "yuv420p",
            ]
        )

    if loudnorm:
        cmd.extend(["-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-ar", "48000", "-b:a", "192k"])
    elif is_aac and not has_trim:
        cmd.extend(["-c:a", "copy"])
    else:
        cmd.extend(["-c:a", "aac", "-ar", "48000", "-b:a", "192k"])

    cmd.extend(["-movflags", "+faststart", str(output_path)])
    return cmd


@dataclass
class JobState:
    """Thread-safe state container for a background media download job."""

    job_id: str
    event: MediaProgressEvent = field(
        default_factory=lambda: MediaProgressEvent(status="Searching", percent=0.0)
    )
    history: list[MediaProgressEvent] = field(default_factory=list)
    done: bool = False
    cancel: threading.Event = field(default_factory=threading.Event)
    version: int = 0
    condition: threading.Condition = field(default_factory=threading.Condition)

    def push(
        self,
        status: str,
        *,
        percent: float | None = None,
        speed: str = "",
        filename: str | None = None,
        destination: str | None = None,
        local_fallback: bool = False,
        error: str | None = None,
        done: bool = False,
    ) -> None:
        with self.condition:
            next_percent = self.event.percent if percent is None else percent
            evt = MediaProgressEvent(
                status=status,
                percent=round(max(0.0, min(100.0, float(next_percent))), 1),
                speed=speed,
                filename=filename,
                destination=destination,
                local_fallback=local_fallback,
                error=error,
            )
            self.event = evt
            self.history.append(evt)
            del self.history[:-64]
            self.done = done
            self.version += 1
            self.condition.notify_all()


DOWNLOAD_TIMEOUT = 900


def _terminate_download(proc):
    if proc.returncode is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run([str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/taskkill.exe"),
                            "/PID", str(proc.pid), "/T", "/F"],
                           timeout=8, check=False, capture_output=True, creationflags=CREATE_NO_WINDOW)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        logger.warning("Could not terminate media helper tree.")
    finally:
        if proc.poll() is None:
            proc.kill()


def _check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise MediaEngineError("Download cancelled.", 409)


@contextmanager
def download_process(command, env, *, cancel=None, timeout=None, capture=False):
    """Monitor streaming and captured tools, including helpers silent on stdout."""
    _check_cancel(cancel)
    proc = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE if capture else subprocess.STDOUT,
        stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
        start_new_session=os.name != "nt", creationflags=CREATE_NO_WINDOW, env=env,
    )
    finished = threading.Event()
    expired = threading.Event()
    deadline = time.monotonic() + (DOWNLOAD_TIMEOUT if timeout is None else timeout)

    def watch():
        while not finished.wait(max(0, min(0.1, deadline - time.monotonic()))):
            if cancel is not None and cancel.is_set():
                _terminate_download(proc)
                return
            if time.monotonic() >= deadline:
                expired.set()
                _terminate_download(proc)
                return

    watcher = threading.Thread(target=watch, daemon=True)
    try:
        watcher.start()
        yield proc
    except BaseException:
        finished.set()
        if watcher.ident is not None:
            watcher.join()
        if proc.poll() is None:
            _terminate_download(proc)
        proc.wait()
        raise
    finally:
        finished.set()
        if watcher.ident is not None:
            watcher.join()
        if proc.stdout is not None:
            proc.stdout.close()
        if capture and proc.stderr is not None:
            proc.stderr.close()
    _check_cancel(cancel)
    if expired.is_set():
        raise MediaEngineError("Media tool timed out. Check the network and try again.", 504)


class MediaEngine:
    """Handles YouTube search, URL inspection, atomic downloads, and yt-dlp self-updates."""

    def __init__(self, config_manager: ConfigManager) -> None:
        self.config_manager = config_manager
        self._jobs: dict[str, JobState] = {}
        self._jobs_lock = threading.Lock()
        self._active_sync_downloads = 0
        self._update_lock = threading.Lock()

    @property
    def updating(self) -> bool:
        return self._update_lock.locked()

    def check_idle_updater(self):
        if self._update_lock.locked():
            raise MediaEngineError("Media update in progress. Try again shortly.", 409)

    @contextmanager
    def _using_tool(self):
        with self._jobs_lock:
            self.check_idle_updater()
            if self._active_sync_downloads >= 6:
                raise MediaEngineError("Media tools busy. Try again shortly.", 409)
            self._active_sync_downloads += 1
        try:
            yield
        finally:
            with self._jobs_lock:
                self._active_sync_downloads -= 1

    def has_active_jobs(self) -> bool:
        """Return True if any download job or synchronous batch download is currently running."""
        with self._jobs_lock:
            if self._active_sync_downloads > 0:
                return True
            return any(not job.done for job in self._jobs.values())

    def _require_binaries(self, *, need_ffmpeg: bool = False, need_ffprobe: bool = False) -> None:
        bin_dir = self.config_manager.bin_dir
        missing: list[str] = []
        if not (bin_dir / "yt-dlp.exe").is_file():
            missing.append("yt-dlp.exe")
        if not (bin_dir / "deno.exe").is_file():
            missing.append("deno.exe")
        if need_ffmpeg and not (bin_dir / "ffmpeg.exe").is_file():
            missing.append("ffmpeg.exe")
        if need_ffprobe and not (bin_dir / "ffprobe.exe").is_file():
            missing.append("ffprobe.exe")
        if missing:
            raise MediaEngineError(
                f"Missing required portable binary in /bin: {', '.join(missing)}.",
                status_code=503,
            )

    @staticmethod
    def _subprocess_env() -> dict[str, str]:
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        return env

    def _run_subprocess(self, cmd: list[str], *, timeout: int = 60,
                        cancel: threading.Event | None = None) -> subprocess.CompletedProcess[str]:
        try:
            with download_process(cmd, self._subprocess_env(), timeout=timeout,
                                  cancel=cancel, capture=True) as proc:
                stdout, stderr = proc.communicate()
                return subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)
        except OSError as exc:
            raise MediaEngineError("Media tool unavailable. Check the installation.", 503) from exc

    def search_youtube(self, query: str, limit: int = 5) -> list[MediaSearchItem]:
        """Search YouTube via portable yt-dlp ytsearch5 and return top results."""
        cleaned_query = (query or "").strip()
        if not cleaned_query:
            raise MediaEngineError("Search query must not be empty.", 400)

        self._require_binaries()
        cmd = [
            *build_ytdlp_base_args(self.config_manager.bin_dir),
            "--flat-playlist",
            "--dump-json",
            "--no-warnings",
            f"ytsearch{limit}:{cleaned_query}",
        ]
        with self._using_tool():
            result = self._run_subprocess(cmd, timeout=45)
        if result.returncode != 0 and not result.stdout.strip():
            err_msg = (result.stderr or "").strip().splitlines()
            detail = err_msg[-1] if err_msg else "YouTube search failed."
            raise MediaEngineError(detail, 400)

        items: list[MediaSearchItem] = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            vid_id = str(entry.get("id") or "")
            raw_url = entry.get("webpage_url") or entry.get("url") or ""
            if raw_url and not str(raw_url).startswith(("http://", "https://")) and vid_id:
                video_url = f"https://www.youtube.com/watch?v={vid_id}"
            elif raw_url:
                video_url = str(raw_url)
            elif vid_id:
                video_url = f"https://www.youtube.com/watch?v={vid_id}"
            else:
                continue

            duration_val = entry.get("duration")
            duration_int = int(round(duration_val)) if isinstance(duration_val, (int, float)) else None

            items.append(
                MediaSearchItem(
                    id=vid_id,
                    title=str(entry.get("title") or "Untitled Video"),
                    channel=str(entry.get("channel") or entry.get("uploader") or ""),
                    duration=duration_int,
                    duration_text=format_duration(duration_int),
                    thumbnail=extract_thumbnail(entry),
                    url=video_url,
                )
            )
            if len(items) >= limit:
                break

        return items

    def inspect_url(self, url: str, *, cancel=None) -> MediaInspectResponse:
        """Inspect a single media URL via portable yt-dlp without downloading."""
        valid_url = validate_media_url(url)
        self._require_binaries()

        cmd = [
            *build_ytdlp_base_args(self.config_manager.bin_dir),
            "--no-playlist",
            "--dump-single-json",
            "--skip-download",
            "--no-warnings",
            valid_url,
        ]
        with self._using_tool():
            result = self._run_subprocess(cmd, timeout=45, cancel=cancel)
        if result.returncode != 0 or not result.stdout.strip():
            err_lines = (result.stderr or "").strip().splitlines()
            detail = err_lines[-1] if err_lines else "Could not inspect the provided URL."
            raise MediaEngineError(detail, 400)

        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise MediaEngineError("Media metadata response could not be parsed.", 400) from exc

        title = str(data.get("title") or "Untitled Media")
        duration_val = data.get("duration")
        duration_int = int(round(duration_val)) if isinstance(duration_val, (int, float)) else None

        return MediaInspectResponse(
            title=title,
            channel=str(data.get("channel") or data.get("uploader") or ""),
            duration=duration_int,
            duration_text=format_duration(duration_int),
            thumbnail=extract_thumbnail(data),
            url=str(data.get("webpage_url") or valid_url),
            sanitized_filename=sanitize_filename(title),
        )

    def probe_codecs(self, media_path: Path, *, cancel=None) -> tuple[str | None, str | None]:
        """Inspect video and audio codecs via portable ./bin/ffprobe.exe."""
        ffprobe = self.config_manager.bin_dir / "ffprobe.exe"
        if not ffprobe.is_file():
            return None, None

        cmd = [
            str(ffprobe),
            "-v",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-show_entries",
            "stream=codec_type,codec_name:stream_disposition=attached_pic",
            "-of",
            "json",
            str(media_path),
        ]
        result = self._run_subprocess(cmd, timeout=20, cancel=cancel)
        if result.returncode != 0 or not result.stdout.strip():
            return None, None

        try:
            parsed = json.loads(result.stdout)
        except json.JSONDecodeError:
            return None, None

        vcodec: str | None = None
        acodec: str | None = None
        if not isinstance(parsed, dict) or not isinstance(parsed.get("streams"), list):
            return None, None
        for stream in parsed["streams"]:
            if not isinstance(stream, dict):
                continue
            flags = stream.get("disposition")
            if isinstance(flags, dict) and flags.get("attached_pic") == 1:
                continue
            ctype = stream.get("codec_type")
            cname = stream.get("codec_name")
            if ctype == "video" and not vcodec and isinstance(cname, str):
                vcodec = cname.lower()
            elif ctype == "audio" and not acodec and isinstance(cname, str):
                acodec = cname.lower()
        return vcodec, acodec

    def get_job(self, job_id: str) -> JobState | None:
        with self._jobs_lock:
            return self._jobs.get(job_id)

    def start_download_job(self, request: MediaDownloadRequest) -> JobState:
        """Validate request, register job, and start background atomic pipeline thread."""
        valid_url = validate_media_url(request.url)
        start_sec, end_sec = validate_trim_range(request.start_time, request.end_time)
        self._require_binaries(need_ffmpeg=True)

        settings = self.config_manager.load_settings()
        use_loudnorm = settings.default_loudnorm if request.loudnorm is None else request.loudnorm

        job_id = uuid.uuid4().hex[:12]
        job = JobState(job_id=job_id)
        job.push("Searching", percent=0.0)

        with self._jobs_lock:
            self.check_idle_updater()
            register_job(self._jobs, job, limit=2, retained=24)

        worker = threading.Thread(
            target=self._run_download_pipeline,
            kwargs={
                "job": job,
                "url": valid_url,
                "preset": request.preset,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "loudnorm": use_loudnorm,
                "title_override": request.title_override,
            },
            daemon=False,
            name=f"media-job-{job_id}",
        )
        try:
            worker.start()
        except RuntimeError:
            with self._jobs_lock:
                self._jobs.pop(job_id, None)
            raise
        return job

    def execute_download_sync(
        self,
        *,
        url: str,
        preset: PresetType,
        start_sec: float | None = None,
        end_sec: float | None = None,
        loudnorm: bool = True,
        title_override: str | None = None,
        job_id: str | None = None,
        cancel: threading.Event | None = None,
        on_progress: Callable[[str, float, str], None] | None = None,
    ) -> Path:
        """Run the full portable yt-dlp/FFmpeg atomic pipeline synchronously inside ./temp/<id>/."""
        valid_url = validate_media_url(url)
        self._require_binaries(need_ffmpeg=True)

        run_id = job_id or uuid.uuid4().hex[:12]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", run_id):
            raise MediaEngineError("Invalid media job.", 422)
        job_dir = self.config_manager.temp_dir / run_id
        created = False

        def _emit(status: str, pct: float, speed: str = "") -> None:
            if on_progress is not None:
                on_progress(status, pct, speed)

        with self._jobs_lock:
            self.check_idle_updater()
            self._active_sync_downloads += 1

        try:
            require_local_storage(self.config_manager.temp_dir)
            _check_cancel(cancel)
            job_dir.mkdir(parents=True, exist_ok=False)
            created = True

            resolved_dirs = self.config_manager.resolve_media_dirs()
            target_dir = resolved_dirs.audio_dir if preset == "mp3" else resolved_dirs.videos_dir
            target_ok = resolved_dirs.ew7_audio_ok if preset == "mp3" else resolved_dirs.ew7_videos_ok
            if not target_ok:
                raise MediaEngineError(
                    f"Destination folder is not writable: {target_dir}",
                    status_code=500,
                )

            media_title = (title_override or "").strip()
            if not media_title:
                _emit("Searching", 5.0, "")
                info = self.inspect_url(valid_url, cancel=cancel)
                media_title = info.title

            safe_base = sanitize_filename(media_title)
            download_template = job_dir / "source.%(ext)s"
            dl_cmd = build_ytdlp_download_command(
                self.config_manager.bin_dir,
                url=valid_url,
                preset=preset,
                output_template=download_template,
            )

            _emit("Downloading", 8.0, "")
            with download_process(dl_cmd, self._subprocess_env(), cancel=cancel) as proc:
                last_output_line = ""
                assert proc.stdout is not None
                for raw_line in proc.stdout:
                    line = raw_line.strip()
                    if not line:
                        continue
                    if line.startswith("EW7PROG|"):
                        parts = line.split("|")
                        pct_match = PERCENT_RE.search(parts[1]) if len(parts) > 1 else None
                        speed = parts[2].strip() if len(parts) > 2 else ""
                        if speed.upper() in {"NA", "N/A", "UNKNOWN"}:
                            speed = ""
                        if pct_match:
                            raw_pct = float(pct_match.group(1))
                            scaled = 8.0 + (raw_pct * 0.72)  # 8% -> 80% during download
                            _emit("Downloading", scaled, speed)
                    else:
                        last_output_line = line

                ret_code = proc.wait()
            if ret_code != 0:
                raise MediaEngineError(last_output_line or "Download failed.", 400)

            staged_sources = [
                p
                for p in job_dir.iterdir()
                if p.is_file() and p.name.startswith("source.") and not p.name.endswith(".part")
            ]
            if not staged_sources:
                raise MediaEngineError("Downloaded source file was not produced.", 500)
            source_file = max(staged_sources, key=lambda p: p.stat().st_size)

            _emit("Optimizing for EW7", 85.0, "")
            ext = ".mp3" if preset == "mp3" else ".mp4"
            optimized_path = job_dir / f"optimized{ext}"

            vcodec: str | None = None
            acodec: str | None = None
            if preset != "mp3":
                vcodec, acodec = self.probe_codecs(source_file, cancel=cancel)

            ffmpeg_cmd = build_ffmpeg_command(
                self.config_manager.bin_dir,
                input_path=source_file,
                output_path=optimized_path,
                preset=preset,
                video_codec=vcodec,
                audio_codec=acodec,
                start_sec=start_sec,
                end_sec=end_sec,
                loudnorm=loudnorm,
            )
            ff_result = self._run_subprocess(ffmpeg_cmd, timeout=600, cancel=cancel)
            if ff_result.returncode != 0 or not optimized_path.is_file() or not optimized_path.stat().st_size:
                err_lines = (ff_result.stderr or "").strip().splitlines()
                detail = err_lines[-1] if err_lines else "FFmpeg optimization failed."
                raise MediaEngineError(detail, 500)

            _emit("Optimizing for EW7", 96.0, "")
            _check_cancel(cancel)
            final_path = atomic_deliver(optimized_path, target_dir, safe_base, ext)
            return final_path
        finally:
            if created and job_dir.exists():
                self.config_manager.clear_staging(job_dir)
            with self._jobs_lock:
                self._active_sync_downloads = max(0, self._active_sync_downloads - 1)

    def _run_download_pipeline(
        self,
        *,
        job: JobState,
        url: str,
        preset: PresetType,
        start_sec: float | None,
        end_sec: float | None,
        loudnorm: bool,
        title_override: str | None,
    ) -> None:
        try:
            final_path = self.execute_download_sync(
                url=url,
                preset=preset,
                start_sec=start_sec,
                end_sec=end_sec,
                loudnorm=loudnorm,
                title_override=title_override,
                job_id=job.job_id,
                cancel=job.cancel,
                on_progress=lambda status, pct, speed: job.push(status, percent=pct, speed=speed),
            )
            job.push(
                "Ready in EasyWorship!",
                percent=100.0,
                speed="",
                filename=final_path.name,
                destination=str(final_path.parent),
                local_fallback=self.config_manager.is_fallback_media(final_path),
                done=True,
            )
        except MediaEngineError as exc:
            if job.cancel.is_set():
                job.push("Cancelled", done=True)
                return
            logger.warning("Download job %s failed: %s", job.job_id, exc.message)
            job.push("Error", speed="", error=exc.message, done=True)
        except Exception:  # pragma: no cover - defensive booth safeguard
            logger.exception("Unexpected failure in download job %s", job.job_id)
            job.push("Error", speed="", error="Media could not be saved. Check the booth console.", done=True)

    def _cleanup_updater_artifacts(self) -> None:
        """Remove partial or temporary yt-dlp updater files inside /bin after a failed update."""
        bin_dir = self.config_manager.bin_dir
        if not bin_dir.is_dir():
            return
        for pattern in ("yt-dlp.exe.new", "yt-dlp.exe.part", "yt-dlp.exe.old", "yt-dlp*.tmp"):
            for artifact in bin_dir.glob(pattern):
                if artifact.is_file():
                    try:
                        artifact.unlink()
                    except OSError:
                        pass

    def update_ytdlp(
        self,
        *,
        active_batch_check: Callable[[], bool] | None = None,
    ) -> YtDlpUpdateResponse:
        """Run ./bin/yt-dlp.exe -U safely with HTTP 409 busy guard and artifact cleanup."""
        if not self._update_lock.acquire(blocking=False):
            raise MediaEngineError(
                "A yt-dlp engine update is already in progress.",
                status_code=409,
            )

        backup = None
        verified = False
        try:
            if self.has_active_jobs() or (active_batch_check is not None and active_batch_check()):
                raise MediaEngineError(
                    "Cannot update yt-dlp while a media download or setlist batch is running. Wait for it to finish and try again.",
                    status_code=409,
                )

            yt_dlp = self.config_manager.bin_dir / "yt-dlp.exe"
            if not yt_dlp.is_file():
                raise MediaEngineError("Portable ./bin/yt-dlp.exe was not found.", status_code=503)

            old_version = self.config_manager.get_yt_dlp_version(force_refresh=True)
            # Keep our own recovery copy even if the updater renames the original.
            candidate = yt_dlp.with_name(f".recovery-{uuid.uuid4().hex}.bak")
            try:
                shutil.copy2(yt_dlp, candidate)
            except OSError:
                candidate.unlink(missing_ok=True)
                raise
            backup = candidate
            cmd = [str(yt_dlp), "--ignore-config", "-U"]

            try:
                res = self._run_subprocess(cmd, timeout=60)
            except MediaEngineError as exc:
                self._cleanup_updater_artifacts()
                new_version = old_version
                is_timeout = exc.status_code == 504
                return YtDlpUpdateResponse(
                    status="offline" if is_timeout else "error",
                    old_version=old_version,
                    new_version=new_version,
                    message=(
                        "Update timed out (offline or slow network). Existing yt-dlp binary preserved."
                        if is_timeout
                        else exc.message
                    ),
                    output=exc.message,
                )

            combined = "\n".join(
                part.strip() for part in (res.stdout, res.stderr) if part and part.strip()
            ).strip()
            lower_out = combined.lower()

            if res.returncode != 0:
                self._cleanup_updater_artifacts()
                new_version = old_version
                offline_markers = (
                    "unable to download",
                    "getaddrinfo",
                    "name or service not known",
                    "connection",
                    "timed out",
                    "network",
                    "urlopen error",
                    "failed to resolve",
                    "no internet",
                )
                if any(marker in lower_out for marker in offline_markers):
                    return YtDlpUpdateResponse(
                        status="offline",
                        old_version=old_version,
                        new_version=new_version,
                        message="Unable to reach update server (offline). Existing yt-dlp binary is unchanged.",
                        output=combined,
                    )
                last_line = combined.splitlines()[-1] if combined else "yt-dlp update failed."
                return YtDlpUpdateResponse(
                    status="error",
                    old_version=old_version,
                    new_version=new_version,
                    message=last_line,
                    output=combined,
                )

            new_version = self.config_manager.get_yt_dlp_version(force_refresh=True)
            if not new_version:
                return YtDlpUpdateResponse(status="error", old_version=old_version, new_version=old_version,
                                          message="Update did not pass the version check. Previous version restored.")
            verified = True
            if "up to date" in lower_out or (
                old_version and new_version and old_version == new_version and "updated yt-dlp" not in lower_out
            ):
                return YtDlpUpdateResponse(
                    status="up_to_date",
                    old_version=old_version,
                    new_version=new_version or old_version,
                    message=f"yt-dlp is already up to date ({new_version or old_version or 'latest'}).",
                    output=combined,
                )

            return YtDlpUpdateResponse(
                status="updated",
                old_version=old_version,
                new_version=new_version,
                message=(
                    f"Updated yt-dlp from {old_version} to {new_version}."
                    if old_version and new_version and old_version != new_version
                    else f"yt-dlp updated cleanly ({new_version or 'latest'})."
                ),
                output=combined,
            )
        finally:
            try:
                if backup is not None:
                    if verified:
                        try:
                            backup.unlink(missing_ok=True)
                        except OSError:
                            logger.warning("Could not delete yt-dlp recovery copy %s", backup)
                    else:
                        restored = False
                        for delay in (0.0, 0.1, 0.3, 0.6):
                            if delay:
                                time.sleep(delay)
                            try:
                                os.replace(backup, yt_dlp)
                                restored = True
                                break
                            except OSError:
                                continue
                        if not restored:
                            logger.error("Could not restore yt-dlp from recovery copy %s", backup)
                        self.config_manager.invalidate_yt_dlp_version_cache()
                        if not restored:
                            raise MediaEngineError(
                                f"Could not restore the media tool. Keep bin/{backup.name} and "
                                "restore the previous version before downloading again.", 503
                            )
            finally:
                self._update_lock.release()
