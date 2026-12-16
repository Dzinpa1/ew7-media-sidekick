# EasyWorship 7 Media Sidekick — Master Technical Blueprint & Handoff

**Document Version:** 1.0 (Pre-Build Architecture Lock)  
**Target Environment:** Windows 10/11 (Developed on Dev Laptop → Deployed via USB to Church Projection Desktop)  
**Companion Software:** EasyWorship 7 (Closed-source proprietary; untouched)  
**Local Church Context:** International Prayer House Chapel (IPHC) — supports international worship, hymns, and Ghanaian gospel (Twi, Ga, Ewe, English).

---

## 1. Executive Summary & Core Philosophy

**EasyWorship 7 Media Sidekick** is a local-first, zero-install desktop web utility (`http://127.0.0.1:8000`) built with **FastAPI + Vanilla JS + Local Compiled CSS**. It does **not** replace EasyWorship 7 or modify its internal `Songs.db`. Instead, it eliminates live-service and Saturday-prep bottlenecks by feeding EasyWorship 7 through its two safe, native ingestion mechanisms:

1. **Watched Media Folders:** Dropping H.264/AAC `.mp4` videos and `.mp3` audio files into EW7's `Resources\Videos` and `Resources\Audio` folders (EW7 indexes them live without restarting).
2. **Clipboard / Text Import:** Formatting lyrics with double-newline (`\n\n`) slide separators for instant `Ctrl+V` pasting into EasyWorship 7's Song Editor.

### Core Engineering Principles
* **Live-Service Speed:** 720p H.264/AAC default video preset for rapid Sunday rescues on church Wi-Fi/hotspot; sub-100ms offline lyrics search via local SQLite vault.
* **Zero-Crash Windows Reliability:** Atomic staging (`/temp` → EW7 watched folders) so EW7 never locks or crashes trying to index half-downloaded files; strict H.264/AAC codec enforcement to prevent VP9/AV1 black screens.
* **100% Offline UI & USB Portability:** Zero CDN dependencies (no Tailwind CDN). Self-contained folder structure with portable `/bin` executables and isolated `/data` persistence so updates transfer via USB without overwriting church settings or saved local songs.

---

## 2. System Architecture & Portable Directory Layout

Because development occurs on a separate laptop from the church projection desktop, the entire application lives inside a single self-contained directory (`EW7-Sidekick/`).

```text
EW7-Sidekick/
├── start_sidekick.bat          # Launches FastAPI on 127.0.0.1:8000 & opens browser
├── requirements.txt            # Locked Python dependencies
├── app/
│   ├── main.py                 # FastAPI app initialization, lifecycle, static mount
│   ├── config.py               # Settings loader + Dev-Mode auto-fallback logic
│   ├── database.py             # SQLite initialization & FTS5/fuzzy vault queries
│   ├── models.py               # Pydantic request/response schemas
│   ├── routers/
│   │   ├── lyrics.py           # Vault + LRCLIB + web fallback endpoints
│   │   ├── media.py            # In-app YT search, metadata, SSE download pipeline
│   │   ├── setlist.py          # WhatsApp setlist parser & batch queue endpoints
│   │   ├── slides.py           # [V1.1] IPHC Order-of-Service PDF -> PPTX endpoints
│   │   └── settings.py         # Config CRUD, dependency check, 1-click yt-dlp update
│   └── services/
│       ├── lyrics_engine.py    # Multi-source fetcher, cleaner, \n\n splitter, ASCII map
│       ├── media_engine.py     # yt-dlp wrapper, FFmpeg H.264/trim/loudnorm, atomic move
│       ├── setlist_parser.py   # Extracts song titles & URLs from raw WhatsApp text
│       └── slide_generator.py  # [V1.1] Migrated IPHC PDF parser & PPTX template engine
├── static/
│   ├── index.html              # Single-page dark-mode booth UI (4 tabs)
│   ├── styles.css              # Local compiled dark-booth CSS (Zero CDN)
│   └── app.js                  # Vanilla JS state, SSE progress listeners, clipboard API
├── bin/
│   ├── yt-dlp.exe              # Portable YouTube/web downloader binary
│   └── ffmpeg.exe              # Portable transcoding, trimming & loudnorm binary
├── data/                       # PERSISTENT FOLDER (Never overwrite during USB updates)
│   ├── config.json             # EW7 paths, booth defaults, UI slide rules
│   ├── vault.db                # Offline SQLite database of saved/fetched worship songs
│   ├── corrections.txt         # [V1.1] Editable PDF typo replacement rules
│   ├── kjv_bible.json          # [V1.1] Offline KJV dataset for prayer point verses
│   ├── bible_cache.json        # [V1.1] Cached verse lookups
│   ├── templates/              # [V1.1] IPHC .pptx master templates
│   └── exports/                # Saved .txt lyric exports & generated .pptx decks
├── temp/                       # Ephemeral staging folder (auto-cleaned on startup & move)
└── tests/                      # Pytest automated verification suite
```

### Dev-PC vs. Church-PC Auto-Fallback Rule
On startup, `app/config.py` checks if the configured EasyWorship paths exist:
* Default Videos: `C:\Users\Public\Documents\Softouch\EasyWorship\Default\v7\Resources\Videos`
* Default Audio: `C:\Users\Public\Documents\Softouch\EasyWorship\Default\v7\Resources\Audio`

If those directories do **not** exist on the host machine (e.g., your dev laptop), Sidekick automatically creates and routes output to `./data/dev_ew7/Videos` and `./data/dev_ew7/Audio` and flags `"dev_mode": true` in `/api/health` so the UI displays a clear `DEV MODE` badge.

---

## 3. Feature Specifications (V1.0 & V1.1)

### Module A: Smart Lyrics Finder & Offline Local Vault (V1.0)
* **Search Hierarchy:**
  1. **Offline SQLite Vault (`vault.db`):** Instant local search with typo-tolerance (important for Twi, Ga, Ewe, and local Ghanaian choruses).
  2. **LRCLIB API (`https://lrclib.net/api/search`):** Primary keyless online lookup for international worship and mainstream African gospel.
  3. **Web Fallback (`duckduckgo-search` + `trafilatura`/`BeautifulSoup`):** Secondary search when LRCLIB misses.
* **Auto-Save to Vault:** Whenever a user fetches a song online, edits it in the split-pane editor, or pastes custom local lyrics and clicks **Copy for EasyWorship**, the song is upserted into `vault.db` so the team never scrambles for that song twice.
* **Projection Hygiene Controls:**
  * `Strip [Headers]`: Removes `[Verse 1]`, `[Chorus]`, `[Bridge]`, etc. (Default: `ON`).
  * `Slide Grouping`: Radio toggle for `2 lines` or `4 lines` per slide separated by `\n\n`.
  * `Clean Punctuation & Caps`: Converts screaming `ALL CAPS` lines to Title/Sentence case and removes distracting trailing commas/periods.
  * `ASCII Fallback (ɛ→e, ɔ→o, ŋ→n)`: Optional toggle if the church PC's EW7 font lacks full Ghanaian Unicode glyph support (Default: `OFF`, preserves UTF-8).
* **Lyric-to-Video Emergency Bridge:** When online + vault lyric searches return zero results, display a prominent **"Grab Lyric Video Instead"** button that switches to Tab 2 and pre-fills In-App YouTube Search with `<query> lyric video`.

### Module B: Video & Audio Dropper (V1.0)
* **Dual Input:** Accepts either a direct URL (YouTube, Facebook, Instagram, web) OR a plain-text search query (runs `yt-dlp "ytsearch5:<query>" --dump-json` to display top 5 thumbnails, titles, channels, and durations).
* **Presets:**
  * `720p Live Rescue (MP4)` **(Default)**: Fast download, forced H.264 (`avc1`) + AAC (`mp4a`) inside `.mp4` container.
  * `1080p Prep (MP4)`: High-resolution H.264/AAC `.mp4` for Saturday rehearsal prep.
  * `Audio Only (MP3)`: Extracts high-quality `.mp3` directly to EW7 `Resources\Audio`.
* **Pre-Drop Processing:**
  * Optional `Start` (`MM:SS`) and `End` (`MM:SS`) trim inputs passed to FFmpeg.
  * Optional `Level Audio` (`loudnorm` filter) toggle (Default: `ON`) to prevent volume spikes in the auditorium.
* **Atomic Delivery Pipeline:**
  1. Download & process inside `./temp/<job_id>/`.
  2. Sanitize filename (strip `\ / : * ? " < > |` and collapse spaces).
  3. Perform atomic `os.replace()` / `shutil.move()` into the target EW7 folder only after processing completes 100%.
  4. Stream live status (`Searching...` → `Downloading 45%` → `Optimizing for EW7...` → `Ready in EasyWorship!`) via Server-Sent Events (SSE).

### Module C: WhatsApp Setlist Batch Prep (V1.0)
* **Input:** Paste a raw Saturday-night WhatsApp message containing mixed song titles, medleys, and YouTube links.
* **Confirmation Step (Mandatory):** Parses the message into a structured checklist before downloading anything:
  * **Songs list:** Shows `In Local Vault` (green badge) vs. `Will Fetch Online` (blue badge), with checkboxes.
  * **Media links list:** Fetches video thumbnails & durations, with per-item quality selector (`720p`/`1080p`/`MP3`), trim boxes, and checkboxes.
* **Execution:** Clicking **Process Selected** batch-fetches missing lyrics into `vault.db` and sequentially downloads/drops checked videos into EW7.

### Module D: Settings & Windows Maintenance (V1.0)
* Editable EW7 `Videos` and `Audio` directory paths saved to `/data/config.json`.
* Default booth preferences (Default slide lines `2` or `4`, Default video quality `720p`, ASCII fallback default, Audio leveling default).
* **1-Click Engine Updater:** Button running `./bin/yt-dlp.exe -U` and streaming output to the UI so volunteers can fix YouTube breaking changes without opening Command Prompt.
* **Dependency Health Badges:** Live status indicators in top bar for `EW7 Folders`, `yt-dlp`, and `FFmpeg`.

### Module E: IPHC Order-of-Service Slide Generator (V1.1 Migration)
Migrates the existing `iphc_slide_generator.py` (`pypdf` + `python-pptx`) into Tab 4 of Sidekick, eliminating `.py` code edits and `pyinstaller` rebuilds.

* **Core Engine Preserved:** Keeps exact Tahoma glyph-width calculation (`_W_BOLD`, `_W_REG`), deep XML slide cloning (`clone_slide`) preserving template shapes/backgrounds, offline `kjv_bible.json` scripture resolution, and split-word repair (`_vocab()`).
* **Hardcoded Rules Moved to UI (`/data/slide_config.json`):**
  * `max_chars_text` (default `210` chars per confession slide) → UI number input.
  * Title slide colors (`LIGHT`: `#FAF7F2`, `MUTED`: `#A8A29E`, `accent` override) → Visual color pickers.
  * Font size bounds (`title`: `34–54pt`, `point_body`: `26–36pt`, `verse`: `16–24pt`, `confession`: `26–36pt`) → UI inputs.
  * `corrections.txt` rules → Live editable table in the UI (`wrong text => right text`).
  * Template selector → Dropdown listing `.pptx` files inside `/data/templates/`.
* **Pre-Build Review Step:** Uploading the weekly PDF parses Sermon Title/Details, Prayer Points + KJV Verses, and Confessions into editable cards in the browser (highlighting any parser warnings like missing verses or split words) before generating `<Bulletin>_Prayer_Points.pptx` and `<Bulletin>_Confessions.pptx` into `/data/exports/` (or a custom EW7 presentation folder).

---

## 4. Data Contracts & SQLite Schema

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

### `/data/vault.db` (SQLite3)
```sql
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    artist TEXT DEFAULT '',
    language TEXT DEFAULT 'en',
    raw_lyrics TEXT NOT NULL,
    source TEXT DEFAULT 'manual', -- 'vault', 'lrclib', 'web', 'manual'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_songs_title ON songs(title);
CREATE INDEX IF NOT EXISTS idx_songs_artist ON songs(artist);
```

### API Endpoints Contract
| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns `dev_mode`, `yt_dlp_ok`, `ffmpeg_ok`, `ew7_videos_ok`, `ew7_audio_ok`. |
| `GET/POST` | `/api/settings` | Read or update `/data/config.json`. |
| `POST` | `/api/settings/update-ytdlp` | Executes `./bin/yt-dlp.exe -U` and returns log output. |
| `GET` | `/api/lyrics/search?q=...` | Searches `vault.db` first, then LRCLIB, then web fallback. |
| `POST` | `/api/lyrics/vault` | Saves/updates a song in `vault.db` (triggered on Copy/Export/Save). |
| `POST` | `/api/lyrics/format` | Applies hygiene toggles & returns `\n\n` formatted string + slide array. |
| `GET` | `/api/media/search?q=...` | Runs `ytsearch5` via `yt-dlp` and returns top 5 video metadata items. |
| `POST` | `/api/media/inspect` | Fetches thumbnail, title, and duration for a single pasted URL. |
| `POST` | `/api/media/download` | Starts background download job; returns `job_id`. |
| `GET` | `/api/media/progress/{job_id}` | SSE stream emitting `{status, percent, speed, filename, error}`. |
| `POST` | `/api/setlist/parse` | Parses raw WhatsApp text into `{songs: [...], videos: [...]}` preview list. |
| `POST` | `/api/slides/parse-pdf` | *(V1.1)* Parses uploaded bulletin PDF into editable slide JSON + warnings. |
| `POST` | `/api/slides/generate` | *(V1.1)* Generates Prayer Points & Confessions `.pptx` decks from reviewed JSON. |

---

## 5. Failure-Mode Matrix (Booth Safeguards)

| Failure Scenario | Mitigation Built Into Architecture |
| :--- | :--- |
| **Church Wi-Fi drops mid-service** | Local CSS/JS (no CDN); SQLite `vault.db` serves all previously used local & English songs offline in <50ms. |
| **EW7 freezes/crashes during download** | All downloads happen in `./temp/`; atomic move into EW7 folder happens only after FFmpeg finishes closing the file. |
| **YouTube video plays audio-only / black screen in EW7** | `yt-dlp` format selector forces H.264 (`vcodec^=avc1`) + AAC (`acodec^=mp4a`) or transcodes via FFmpeg. |
| **YouTube updates anti-bot protection** | Portable `./bin/yt-dlp.exe` updated via 1-click button in Settings without touching Python or CMD. |
| **Illegal Windows filename characters in video title** | Strict regex sanitizer strips `\ / : * ? " < > |`, trims trailing dots/spaces, and caps length at 120 chars. |
| **Corrupt or incomplete temp files left behind** | Startup routine purges orphaned folders in `./temp/` older than 1 hour. |
| **Output `.pptx` already open in PowerPoint/EW7** | Catches `PermissionError` cleanly and returns a user-friendly alert in the UI instead of crashing the server. |