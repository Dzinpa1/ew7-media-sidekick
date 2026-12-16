# EasyWorship 7 Media Sidekick — Technical Reference

Developer and lead-architect reference for the FastAPI backend, vanilla JS frontend, portable runtime, data contracts, and API surface.

---

## 1. Architecture Invariants

1. **Zero EasyWorship Database Coupling:** EasyWorship 7's `Songs.db` is never opened, read, or modified. All integration occurs via watched folders (`Resources\Videos`, `Resources\Audio`), `\n\n` clipboard/text exports, and `.pptx` decks in `/data/exports/`.
2. **Atomic Media & Slide Pipeline:**
   - All downloads, FFmpeg transcoding/trimming/leveling, template uploads, and `.pptx` generation stage inside `./temp/<job_id>/`.
   - Delivery into EasyWorship or `/data/exports/` uses collision-safe `Title (2).ext` naming and `os.replace()` (with cross-drive hidden `.ew7tmp` → `os.replace()` fallback cleaned up in `finally:`).
   - `./temp/<job_id>/` is guaranteed deleted on both success and failure; startup purges orphaned `./temp/` entries older than 1 hour.
3. **Portable Zero-PATH Subprocess Execution:**
   - All media subprocesses invoke `./bin/yt-dlp.exe`, `./bin/ffmpeg.exe`, `./bin/ffprobe.exe`, and `./bin/deno.exe` by resolved absolute path (`--ffmpeg-location <bin>`, `--js-runtimes deno:<bin/deno.exe>`, `shell=False`).
   - Subprocesses run with `encoding="utf-8", errors="replace"`, `PYTHONUTF8=1`, and `subprocess.CREATE_NO_WINDOW` on Windows so emojis and Ghanaian UTF-8 titles never cause `cp1252` crashes or flash CMD windows.
4. **100% Local Offline UI:**
   - All HTML/CSS/JS/SVG assets live in `/static/`. Zero external CDNs or web fonts are permitted (enforced by automated `pytest` assertions).
5. **Update-Safe `/data/` Isolation:**
   - All mutable booth state resides strictly inside `/data/` (`config.json`, `vault.db`, `slide_config.json`, `corrections.txt`, `bible_cache.json`, `templates/`, `exports/`, and `dev_ew7/`).

---

## 2. Complete API Reference

### System, Health & Settings (`app/routers/settings.py`)
| Method | Endpoint | Purpose | Key Responses / Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Live Dev-Mode, EW7 folder writability (NTFS write-probe), `/bin` binary presence (`yt_dlp_ok`, `ffmpeg_ok`, `deno_ok`), and mtime-cached `yt_dlp_version`. | `200` `HealthResponse` |
| `GET` | `/api/settings` | Read `/data/config.json` enriched with `dev_mode`, `active_videos_dir`, and `active_audio_dir`. | `200` `SettingsResponse` |
| `POST` | `/api/settings` | Validate via Pydantic and atomically persist `/data/config.json`. | `200` `SettingsResponse`, `422` JSON validation error |
| `POST` | `/api/settings/update-ytdlp` | Sync route running `./bin/yt-dlp.exe -U` (60s timeout), cleaning partial updater files on failure, and refreshing cached `yt_dlp_version`. | `200` (`updated` / `up_to_date` / `offline` / `error`), `409` active download/batch/update guard, `503` missing binary |

### Video & Audio Dropper (`app/routers/media.py`)
| Method | Endpoint | Purpose | Key Responses / Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/media/search?q=...` | Runs `ytsearch5:` via `./bin/yt-dlp.exe --flat-playlist --dump-json` with `thumbnails[-1]` fallback. | `200` `MediaSearchResponse`, `400` empty query, `503` missing `/bin` |
| `POST` | `/api/media/inspect` | Fetches single-URL metadata (`--no-playlist --dump-single-json --skip-download`) and sanitized filename preview. | `200` `MediaInspectResponse`, `422` invalid URL, `400` extraction error |
| `POST` | `/api/media/download` | Validates URL + `MM:SS`/`HH:MM:SS` trim range (`end > start`) and starts background atomic pipeline thread. | `200` `{job_id, status}`, `422` invalid URL/timestamps, `503` missing `/bin` |
| `GET` | `/api/media/progress/{job_id}` | Server-Sent Events stream emitting `{status, percent, speed, filename, error}` (`Searching` → `Downloading` → `Optimizing for EW7` → `Ready in EasyWorship!` or `Error`). | `200` `text/event-stream`, `404` unknown `job_id` |

### Smart Lyrics Rescue & Offline Vault (`app/routers/lyrics.py`)
| Method | Endpoint | Purpose | Key Responses / Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/lyrics/search?q=...` | Sync threadpool cascade: 1) Offline `/data/vault.db`, 2) LRCLIB API (5s timeout, strips `syncedLyrics` timestamps), 3) `ddgs` + `httpx` + `BeautifulSoup` fallback (8s budget, strips boilerplate tags). Gracefully degrades offline. | `200` `LyricsSearchResponse` (`vault_count`, `online_count`, `offline`, `warning`), `400` blank query |
| `GET` | `/api/lyrics/vault` | Lists saved vault songs (optional `?q=` offline diacritic/typo/chorus-line filter). | `200` `list[VaultSongResponse]` |
| `POST` | `/api/lyrics/vault` | Deduplicating upsert into `/data/vault.db` keyed by folded `(title, artist)`. | `200` `VaultSongResponse`, `422` blank title/lyrics |
| `POST` | `/api/lyrics/format` | Applies `[Header]` stripping, 2/4-line `\n\n` splitting preserving stanza breaks, smart `>=80%` ALL-CAPS cleanup (preserving Ghanaian & worship proper nouns), and optional Ghanaian ASCII fallback (`ɛ→e`, `ɔ→o`, `ŋ→n`). | `200` `LyricsFormatResponse` (`formatted_text`, `slides`, `slide_count`) |
| `POST` | `/api/lyrics/export` | Formats lyrics, upserts to `/data/vault.db`, and atomically writes collision-safe `.txt` to `/data/exports/`. | `200` `LyricsExportResponse` |

### WhatsApp Setlist Prep (`app/routers/setlist.py`)
| Method | Endpoint | Purpose | Key Responses / Codes |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/setlist/parse` | Strips WhatsApp timestamps/senders/emojis/bullets/section headers while preserving Ghanaian UTF-8, short titles, and inline time hints; tags songs offline against `/data/vault.db`. | `200` `SetlistParseResponse`, `400` empty text |
| `POST` | `/api/setlist/run` | Starts sequential background worker for checked checklist items only, with per-item failure isolation and clean batch vault writes (no duplicate upserts for unchanged vault hits). | `200` `{job_id, status, total}`, `400` zero checked items |
| `GET` | `/api/setlist/progress/{job_id}` | SSE stream emitting `SetlistBatchProgressEvent` (`completed`, `total`, `done`, per-item `status`, `filename`, `formatted_text`, `song`, `error`). | `200` `text/event-stream`, `404` unknown `job_id` |

### IPHC Order-of-Service Slide Generator (`app/routers/slides.py`)
| Method | Endpoint | Purpose | Key Responses / Codes |
| :--- | :--- | :--- | :--- |
| `GET` / `POST` | `/api/slides/config` | Read or atomically persist `/data/slide_config.json` (hex colors, font min<=max bounds, `max_chars_text`, `selected_template`, `split_decks`). | `200` `SlideConfig`, `422` invalid bounds/hex |
| `GET` / `POST` | `/api/slides/corrections` | Read or atomically save `/data/corrections.txt` (`wrong text => right text`). | `200` `CorrectionsResponse` |
| `GET` | `/api/slides/templates` | Lists read-only default template in `/reference_v1_1/` plus custom `.pptx` files in `/data/templates/` with prototype validation status. | `200` `SlideTemplatesResponse` |
| `POST` | `/api/slides/templates/upload` | Validates uploaded `.pptx` via `Presentation` + `find_prototypes()` inside `./temp/` before atomic storage in `/data/templates/` (rejects path traversal & invalid decks). | `200` `SlideTemplateInfo`, `400` invalid `.pptx`/path |
| `POST` | `/api/slides/parse-pdf` | Extracts text from an uploaded `.pdf` bulletin via `pypdf` and returns parsed slides + warnings. | `200` `SlidePreviewResponse`, `400` invalid PDF |
| `POST` | `/api/slides/preview` | Parses raw order-of-service text or validates edited slides, resolves offline KJV verses against `kjv_bible.json`, applies `corrections.txt`, and flags actionable pre-build warnings. | `200` `SlidePreviewResponse`, `400` empty input |
| `POST` | `/api/slides/generate` | Stages `.pptx` inside `./temp/<job_id>/` and delivers atomically to `/data/exports/` with collision-safe `Name (2).pptx` naming. | `200` `SlideGenerateResponse`, `400` invalid template, `423` target file locked (`PermissionError`) |

---

## 3. Persistent `/data/` Contracts

### `/data/config.json`
```json
{
  "ew7_videos_dir": "C:\\Users\\Public\\Documents\\Softouch\\EasyWorship\\Default\\v7\\Resources\\Videos",
  "ew7_audio_dir": "C:\\Users\\Public\\Documents\\Softouch\\EasyWorship\\Default\\v7\\Resources\\Audio",
  "slides_output_dir": "./data/exports",
  "default_slide_lines": 2,
  "default_video_preset": "720p",
  "default_loudnorm": true,
  "default_ascii_fallback": false,
  "lan_bind": false
}
```
Corrupt JSON files are backed up to `config.json.corrupt.bak` and reset cleanly to defaults without crashing startup.

### `/data/vault.db` (SQLite3, WAL Mode)
```sql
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
```
- `fold_for_search()` maps `ɛ/Ɛ → e`, `ɔ/Ɔ → o`, `ŋ/Ŋ → n`, strips Unicode combining marks & apostrophes, lowercases, and normalizes punctuation.
- Search scores rank `title`/`artist` matches (`0.65–1.00`) strictly above `raw_lyrics` chorus-line matches (`0.40–0.60`), using `SequenceMatcher.quick_ratio()` pre-filtering to stay well under `100ms`.

### `/data/slide_config.json`
```json
{
  "max_chars_text": 210,
  "light_color": "#FAF7F2",
  "muted_color": "#A8A29E",
  "accent_color_override": null,
  "title_font_min": 34,
  "title_font_max": 54,
  "point_font_min": 26,
  "point_font_max": 36,
  "verse_font_min": 16,
  "verse_font_max": 24,
  "confession_font_min": 26,
  "confession_font_max": 36,
  "selected_template": "",
  "split_decks": true
}
```

---

## 4. Media Codec & FFmpeg Optimization Matrix

| Scenario | Video Flags | Audio Flags | Container / Flags |
| :--- | :--- | :--- | :--- |
| `720p` / `1080p`, already `h264`, untrimmed, `loudnorm=ON` | `-c:v copy` *(fast live path)* | `-af loudnorm=I=-16:TP=-1.5:LRA=11 -c:a aac -b:a 192k` | `.mp4` + `-movflags +faststart` |
| `720p` / `1080p`, already `h264` + `aac`, untrimmed, `loudnorm=OFF` | `-c:v copy` | `-c:a copy` | `.mp4` + `-movflags +faststart` |
| `720p` / `1080p`, non-H.264 (VP9/AV1) **or** trimmed | `-c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p` | `loudnorm` + `-c:a aac -b:a 192k` (or `-c:a aac -b:a 192k`) | `.mp4` + `-movflags +faststart` |
| `mp3` (Audio Only) | `-vn` | optional `loudnorm` + `-c:a libmp3lame -q:a 2` | `.mp3` → active EW7 Audio dir |

Trimming uses `-ss <start>` before `-i` and `-t <end - start>` after `-i` for fast, unambiguous seeking across FFmpeg versions.

---

## 5. Slide Generator Internals (`app/services/slide_generator.py`)

- **Glyph-Width Measurement:** Uses embedded Tahoma bold (`_W_BOLD`) and regular (`_W_REG`) ASCII em-width tables with `LINE_K = 1.207` and a 12% kerning safety margin so text wrapping and auto-sizing work identically even without Tahoma font metrics queried from the OS.
- **Deep XML Cloning:** `clone_slide()` copies `p:bg` (re-binding `a:blip` `r:embed` image relationships via `new.part.relate_to(part, RT.IMAGE)`) and all prototype shapes (`p:sp`, `p:pic`, `p:grpSp`, `p:cxnSp`), preserving exact template backgrounds, red boxes, and accent rules.
- **Offline KJV Bible:** Reads `/data/kjv_bible.json` with read-only fallback to `/reference_v1_1/kjv_bible.json` (zero network calls) and caches resolved passages in `/data/bible_cache.json`.

---

## 6. Verification & Packaging Commands

```powershell
# Run full automated test suite (75+ tests)
.venv\Scripts\pytest.exe -v

# Syntax-check local frontend JS using bundled Deno
.\bin\deno.exe check static\app.js

# Build standalone portable Windows USB release (dist\EW7-Sidekick\)
.venv\Scripts\python.exe scripts\package_portable.py

# Upgrade an existing church PC installation without touching /data/
.venv\Scripts\python.exe scripts\package_portable.py --upgrade "C:\EW7-Sidekick"
```
