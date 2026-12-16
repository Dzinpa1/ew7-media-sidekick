# EasyWorship 7 Media Sidekick — Build Progress & Quality-Gate Log

**Current Phase:** Slice 0 Verified → Awaiting Architect Approval for Slice 1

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

* \[x\] **Slice 0: Foundation, Dev-Mode & Offline UI Shell**

  * \[x\] Create directory skeleton (`app/`, `app/routers/`, `static/`, `bin/`, `data/`, `temp/`, `tests/`), `.venv` (Python 3.12.10), locked `requirements.txt`, `pytest.ini`, and `start_sidekick.bat`.

  * \[x\] Implement `app/config.py` and `app/models.py` with atomic `/data/config.json` persistence, automatic Dev-Mode folder fallback (`./data/dev_ew7/Videos`, `./data/dev_ew7/Audio`), writability probes, `/bin` executable detection (`yt-dlp.exe`, `ffmpeg.exe`, `deno.exe`), and stale `/temp` cleanup.

  * \[x\] Implement `GET /api/health`, `GET /api/settings`, `POST /api/settings`, and `python -m app.main` `lan_bind` host resolution (`127.0.0.1` vs `0.0.0.0`).

  * \[x\] Build dark-mode booth 3-tab UI shell (`static/index.html`, `static/styles.css`, `static/app.js`) with zero external CDNs, live header health badges (yellow `DEV MODE`, green `EW7 Ready`, red `Folder Error`, `yt-dlp`, `FFmpeg`, `Deno`), and Settings modal.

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

## 4. Verification Log

### Slice 0 — Verified (2026-12-16)
* **Live HTTP Check (`http://127.0.0.1:8000`):** `/` (`200`), `/static/styles.css` (`200`), `/static/app.js` (`200`), `/api/health` (`200`, `dev_mode: true`, `ew7_videos_ok: true`, `ew7_audio_ok: true`, `yt_dlp_ok: true`, `ffmpeg_ok: true`, `deno_ok: true`), `/api/settings` (`200`).
* **Offline & JS Hygiene:** Zero external CDN/URL references in `/static`; `.\bin\deno.exe check static\app.js` passed (`OK`); `./temp/` empty (`0` items).
* **Exact `pytest` Output (`.venv\Scripts\pytest.exe -v`):**
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0 -- C:\Projects\EW7-Sidekick\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Projects\EW7-Sidekick
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 17 items

tests/test_api_health_settings.py::test_health_endpoint_in_dev_mode_with_binaries PASSED [  5%]
tests/test_api_health_settings.py::test_health_endpoint_reports_missing_binaries PASSED [ 11%]
tests/test_api_health_settings.py::test_settings_get_and_post_persists_and_toggles_dev_mode PASSED [ 17%]
tests/test_api_health_settings.py::test_settings_post_invalid_payload_returns_422_json PASSED [ 23%]
tests/test_api_health_settings.py::test_get_bind_host_respects_lan_bind_setting PASSED [ 29%]
tests/test_api_health_settings.py::test_ui_shell_serves_locally_with_zero_external_cdns PASSED [ 35%]
tests/test_api_health_settings.py::test_no_hardcoded_personal_user_paths_in_app_or_static PASSED [ 41%]
tests/test_config.py::test_load_settings_creates_default_config PASSED   [ 47%]
tests/test_config.py::test_save_and_reload_settings_persists PASSED      [ 52%]
tests/test_config.py::test_dev_mode_fallback_creates_data_dev_ew7_folders PASSED [ 58%]
tests/test_config.py::test_real_ew7_folders_disable_dev_mode PASSED      [ 64%]
tests/test_config.py::test_partial_missing_folder_triggers_dev_mode_for_missing_only PASSED [ 70%]
tests/test_config.py::test_corrupt_config_recovers_safely PASSED         [ 76%]
tests/test_config.py::test_check_binaries_detects_yt_dlp_ffmpeg_and_deno PASSED [ 82%]
tests/test_config.py::test_unwritable_resolved_folder_reports_folder_error PASSED [ 88%]
tests/test_config.py::test_cleanup_stale_temp_removes_old_and_keeps_recent PASSED [ 94%]
tests/test_config.py::test_app_settings_rejects_invalid_values PASSED    [100%]

======================== 17 passed, 1 warning in 3.02s ========================
```