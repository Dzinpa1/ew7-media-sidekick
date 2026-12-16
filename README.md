# EasyWorship 7 Media Sidekick

A **local-first, zero-install, offline-capable companion web utility** (`http://127.0.0.1:8000`) built for church projection booths running **EasyWorship 7** on Windows 10/11 — designed specifically for international worship, hymns, and Ghanaian gospel (Twi, Ga, Ewe, English).

> **Companion-Only Safety Guarantee:** EasyWorship 7 Media Sidekick **NEVER** reads, writes, or touches EasyWorship 7's internal `Songs.db`. It integrates strictly through EasyWorship's two safe, native ingestion paths:
> 1. **Watched Media Folders** (`Resources\Videos` and `Resources\Audio`), where atomic H.264/AAC `.mp4` and `.mp3` files appear live without restarting EasyWorship.
> 2. **Blank-Line (`\n\n`) Clipboard & `.txt` Import** for instant `Ctrl+V` pasting into EasyWorship 7's Song Editor, plus ready-to-project `.pptx` slide decks in `/data/exports/`.

---

## Feature Overview (4 Tabs)

| Tab | Module | What It Does |
| :---: | :--- | :--- |
| **1** | **Lyrics Rescue & Offline Vault** | Searches local SQLite `/data/vault.db` first (<100ms, diacritic- & typo-tolerant across titles, artists, and chorus lines), then LRCLIB, then DDGS web fallback. Includes `[Header]` stripping, 2/4-line `\n\n` slide grouping, smart ALL-CAPS cleanup, Ghanaian UTF-8 (`ɛ`, `ɔ`, `ŋ`) with optional `ASCII Fallback`, 1-click Copy (with auto-save to Vault), `.txt` export, and a **"Grab Lyric Video Instead"** emergency bridge to Tab 2. |
| **2** | **Video & Audio Dropper** | Dual input auto-detects pasted URLs (`Inspect`) vs plain-text YouTube searches (`ytsearch5`). Enforces EasyWorship-safe H.264 + AAC `.mp4` (`720p Live Rescue` default, `1080p Prep`) or `Audio Only (MP3)`, optional `MM:SS` Start/End trimming, FFmpeg `loudnorm` audio leveling, collision-safe `Title (2).mp4` naming, atomic `/temp` staging, and live SSE progress streaming. |
| **3** | **WhatsApp Setlist Prep** | Paste raw Saturday-night WhatsApp messages (with timestamps, sender names, emojis, bullets, and mixed song titles + YouTube links). Displays a **Mandatory Confirmation Checklist** with offline `In Local Vault` badges before executing items sequentially with per-item failure isolation. Includes 1-click `Open in Lyrics Editor`, `Copy for EasyWorship`, and missed-song `Grab Lyric Video`. |
| **4** | **IPHC Slide Generator (V1.1)** | Upload weekly order-of-service PDF bulletins (or paste prayer points & confessions), resolve KJV scripture verses offline via `kjv_bible.json`, apply editable `/data/corrections.txt` rules, inspect pre-build warnings (missing verses, overflow, blank slides, unmatched rules), edit slides inline, and atomically build template-cloned `.pptx` decks into `/data/exports/`. |

**Built-In Booth Safeguards:**
- **100% Offline UI:** Local Dark & Light theme CSS/JS in `/static/` — zero external CDNs or fonts.
- **Dev-Mode Auto-Fallback:** Automatically routes to `./data/dev_ew7/Videos` and `./data/dev_ew7/Audio` with a yellow `DEV MODE` badge when EasyWorship folders are absent on a dev laptop.
- **1-Click `yt-dlp` Engine Updater:** Updates `./bin/yt-dlp.exe -U` from the Settings modal with an HTTP `409` active-job lock guard and automatic header version refresh.

---

## Documentation

- **[Church Booth Quick-Start (1-Page Cheat Sheet)](README_CHURCH_BOOTH.md)** — Fast Sunday reference shipped inside every USB release.
- **[Volunteer User Guide](docs/USER_GUIDE.md)** — Step-by-step usage walkthrough across Tabs 1–4 and Settings.
- **[USB Deployment & Upgrade Guide](docs/DEPLOYMENT_GUIDE.md)** — Packaging a standalone USB bundle, deploying to the church PC, LAN tablet access, `/data/` backups, and troubleshooting.
- **[Technical Reference](docs/TECHNICAL_REFERENCE.md)** — Architecture invariants, complete REST/SSE API contract, data schemas, FFmpeg codec matrix, and slide engine internals.

---

## Architecture & Directory Layout

```text
EW7-Sidekick/
├── start_sidekick.bat          # Dual-mode launcher (portable runtime\python.exe -> dev .venv)
├── update_sidekick.bat         # Update-safe church PC upgrader (preserves /data/, creates _BACKUP)
├── README.md                   # Project overview & developer guide
├── README_CHURCH_BOOTH.md      # 1-page church booth quick-start sheet
├── requirements.txt            # Locked Python 3.12 dependencies
├── app/
│   ├── main.py                 # FastAPI entrypoint, lifespan hooks, lan_bind host selection
│   ├── config.py               # Atomic /data/config.json loader, Dev-Mode fallback, /bin checks
│   ├── database.py             # Offline SQLite /data/vault.db + diacritic/typo/chorus search
│   ├── models.py               # Pydantic v2 request/response/config schemas
│   ├── routers/                # settings.py, media.py, lyrics.py, setlist.py, slides.py
│   └── services/               # media_engine.py, lyrics_engine.py, setlist_engine.py, slide_generator.py
├── static/                     # 100% local offline HTML/CSS/JS + SVG favicon (zero CDNs)
├── bin/                        # Portable yt-dlp.exe, deno.exe (v2.3+), ffmpeg.exe, ffprobe.exe
├── reference_v1_1/             # Read-only IPHC .pptx default template & offline kjv_bible.json
├── scripts/
│   └── package_portable.py     # Builds dist/EW7-Sidekick/ with Embeddable Python 3.12 + --upgrade
├── data/                       # PERSISTENT CHURCH DATA (gitignored; preserved across USB updates)
│   ├── config.json             # EW7 folder paths & booth defaults
│   ├── vault.db                # Offline worship lyrics SQLite database
│   ├── slide_config.json       # Slide generator typography, colors & template preferences
│   ├── corrections.txt         # Editable wrong => right bulletin typo rules
│   ├── bible_cache.json        # Cached offline KJV lookups
│   ├── templates/              # Validated custom .pptx templates
│   └── exports/                # Exported .txt lyrics & generated .pptx decks
├── temp/                       # Ephemeral atomic staging folder (auto-cleaned on completion/startup)
└── tests/                      # Pytest automated verification suite (75+ tests)
```

---

## Developer Setup (Windows 10/11)

1. **Clone & create Python 3.12 virtual environment:**
   ```powershell
   git clone https://github.com/Dzinpa1/ew7-media-sidekick.git
   cd ew7-media-sidekick
   py -3.12 -m venv .venv
   .venv\Scripts\pip.exe install -r requirements.txt
   ```
2. **Place portable Windows binaries in `bin/`:**
   - `yt-dlp.exe`, `deno.exe` (v2.3.0+ for YouTube JS challenges), `ffmpeg.exe`, `ffprobe.exe`
3. **Run the app locally:**
   ```powershell
   .\start_sidekick.bat
   ```
   Opens `http://127.0.0.1:8000` automatically (using `./data/dev_ew7/` in `DEV MODE` when EasyWorship 7 is not installed on your dev laptop).
4. **Run verification checks:**
   ```powershell
   .venv\Scripts\pytest.exe -v
   .\bin\deno.exe check static\app.js
   ```

---

## Portable USB Packaging & Church PC Upgrades

### Build a Self-Contained USB Release (`dist/EW7-Sidekick/`)
```powershell
.venv\Scripts\python.exe scripts\package_portable.py
```
- Downloads official **Windows Embeddable Python 3.12.10** once (cached in `.build_cache/`), configures `runtime\python312._pth`, stages verified dependencies, copies `app/`, `static/`, `bin/`, read-only `reference_v1_1/` defaults, launchers, and documentation, and creates clean empty `data/` and `temp/` folders.
- Strictly excludes `.git/`, `.venv/`, `tests/`, `__pycache__/`, and all dev `/data/` runtime files.
- Copy `dist\EW7-Sidekick\` onto a USB drive and then to `C:\EW7-Sidekick\` on the church projection PC (no Python installation required).

### Update an Existing Church PC Safely (Preserves `/data/`)
From the updated USB folder, run:
```bat
update_sidekick.bat "C:\EW7-Sidekick"
```
*(Or from a dev PC: `.venv\Scripts\python.exe scripts\package_portable.py --upgrade "C:\EW7-Sidekick"`)*

This creates a rollback backup at `C:\EW7-Sidekick_BACKUP`, refreshes `app/`, `static/`, `bin/`, `runtime/`, `reference_v1_1/`, launchers, and docs, and **leaves `C:\EW7-Sidekick\data\` 100% untouched** (`vault.db`, `config.json`, `slide_config.json`, `corrections.txt`, `exports/`, `templates/`).
