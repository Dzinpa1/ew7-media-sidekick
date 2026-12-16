# EasyWorship 7 Media Sidekick — Build Progress & Quality-Gate Log

**Current Phase:** Planning Complete → Ready for Slice 0 Implementation

**Last Updated:** 2026-12-16

## 1. Decision Log (Locked)

1. **Companion Architecture:** EasyWorship 7 remains untouched; Sidekick integrates strictly via watched folders (`Resources\Videos`, `Resources\Audio`) and `\n\n` clipboard slide formatting.

2. **Scope Boundaries:** Excluded multi-version Bible bar (EW7 handles Scripture) and altar-call audio pads (unnecessary bloat).

3. **Default Video Quality:** `720p Live Rescue (H.264/AAC)` is default; `1080p Prep` and `MP3 Audio` are selectable toggles.

4. **Setlist Prep UX:** WhatsApp paste always displays a confirmation checklist (thumbnails, vault status, trim controls) before downloading.

5. **Ghanaian Character Handling:** Full UTF-8 (`ɛ`, `ɔ`, `ŋ`) preserved by default with a 1-click `ASCII Fallback` toggle in Lyrics hygiene controls.

6. **Cross-PC Portability:** Built on a dev laptop and deployed to a separate church projection desktop via USB. Auto-fallback Dev Mode folders protect against missing EW7 paths; `/data` isolates persistent state from app updates.

7. **IPHC Slide Generator Migration:** Scheduled for **V1.1 (Slice 4)** so V1.0 ships fast and rock-solid; hooks and `/data` layout are reserved in V1.0.

## 2. Vertical-Slice Build Plan

* \[ \] **Slice 0: Foundation, Dev-Mode & Offline UI Shell**

  * Create directory skeleton (`app/`, `static/`, `bin/`, `data/`, `temp/`, `tests/`).

  * Implement `config.py` with automatic Dev-Mode folder fallback (`./data/dev_ew7/...`).

  * Implement `/api/health` and `/api/settings` endpoints.

  * Build dark-mode booth UI shell (`index.html`, local `styles.css`, `app.js`) with top dependency health badges and Settings modal.

* \[ \] **Slice 1: Video & Audio Dropper (Core Media Engine)**

  * Integrate portable `./bin/yt-dlp.exe` and `./bin/ffmpeg.exe`.

  * Build `/api/media/search` (`ytsearch5`) and `/api/media/inspect`.

  * Build `/api/media/download` with H.264/AAC enforcement, optional `Start`/`End` trim, `loudnorm` audio leveling, filename sanitization, and atomic `/temp` → EW7 folder move.

  * Wire SSE live progress bar in Tab 2.

* \[ \] **Slice 2: Smart Lyrics Rescue & Offline SQLite Vault**

  * Initialize `/data/vault.db` with typo-tolerant search.

  * Build multi-source cascade (`vault.db` → LRCLIB → DuckDuckGo/web fallback).

  * Implement lyric hygiene engine (`[Header]` stripper, 2/4-line `\n\n` splitter, Caps/punctuation cleaner, Ghanaian ASCII fallback).

  * Wire split-pane live editor, `Ctrl+V` clipboard copy (with auto-save to vault), `.txt` export, and **"Grab Lyric Video Instead"** fallback bridge.

* \[ \] **Slice 3: WhatsApp Setlist Prep & 1-Click Engine Updater**

  * Build `/api/setlist/parse` to extract song titles and video links from raw WhatsApp messages.

  * Wire Tab 3 confirmation checklist and batch execution queue.

  * Add 1-click `yt-dlp.exe -U` updater endpoint and Settings button.

* \[ \] **Slice 4 (V1.1): IPHC Order-of-Service Slide Generator Migration**

  * Port `iphc_slide_generator.py` into `app/services/slide_generator.py`.

  * Externalize `MAX_CHARS_TEXT`, colors, font size bounds, and `corrections.txt` into `/data/slide_config.json` + UI controls.

  * Build Tab 4 PDF dropzone, editable slide preview/warning cards, and `.pptx` generation using `/data/templates/`.

* \[ \] **Slice 5: Portable Windows Packaging & Church PC Deployment**

  * Bundle portable Windows Python runtime (or PyInstaller directory build) + `/bin` binaries into `EW7-Sidekick/`.

  * Run full end-to-end rehearsal verification on the actual church projection desktop.

## 3. Mandatory Quality Gate (Run After EVERY Slice)

Before marking any slice complete or starting the next slice, verify all 4 gates:

1. **Automated Unit & API Tests (`pytest`):**

   * Filename sanitizer rejects all Windows illegal characters (`\ / : * ? " < > |`).

   * Lyric splitter produces exact `\n\n` slide breaks and accurate ASCII fallback (`ɛ→e`, `ɔ→o`, `ŋ→n`).

   * Dev-Mode fallback activates cleanly when EW7 folders are absent.

   * API endpoints return structured JSON errors (never unhandled 500 tracebacks) on invalid URLs or empty queries.

2. **Offline Chaos Verification:**

   * Disable network adapter on dev PC; verify UI styling loads 100% intact (zero external network calls) and SQLite Vault returns saved songs in <100ms.

3. **Resource & File Hygiene Audit:**

   * Confirm `./temp/` is empty after completed/failed downloads.

   * Confirm no hardcoded user paths exist in `/app` or `/static`.

4. **Git Tag & Booth Backup Rule:**

   * Commit and tag the passing slice (`git tag slice-X-verified`).

   * Never overwrite a working church PC build without keeping `EW7-Sidekick_BACKUP` alongside it.