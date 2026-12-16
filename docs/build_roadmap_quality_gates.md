# EasyWorship 7 Media Sidekick — Build Progress & Quality-Gate Log

**Current Phase:** Slice 2 Verified → Awaiting Architect Approval for Slice 3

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

* \[x\] **Slice 1: Video & Audio Dropper (Core Media Engine)**

  * \[x\] Fixed Slice 0 tab visibility (`[hidden] { display: none !important; }`) and added persistent Light/Dark theme toggle in header.

  * \[x\] Integrated portable `./bin/yt-dlp.exe`, `./bin/ffmpeg.exe`, `./bin/ffprobe.exe`, and `./bin/deno.exe` (`--ffmpeg-location ./bin`, `--js-runtimes deno:./bin/deno.exe`, UTF-8 decoding, `CREATE_NO_WINDOW`).

  * \[x\] Built `/api/media/search` (`ytsearch5` with `thumbnails[-1]` fallback) and `/api/media/inspect`.

  * \[x\] Built `/api/media/download` & SSE `/api/media/progress/{job_id}` with H.264/AAC enforcement (fast `-c:v copy` path when already H.264 & untrimmed; `libx264 -preset veryfast -crf 23 -pix_fmt yuv420p` when re-encoding), optional `Start`/`End` trim, `loudnorm` audio leveling, strict Windows filename sanitization, collision-safe `Title (2).mp4` atomic move, and guaranteed `/temp/<job_id>/` + `.ew7tmp` cleanup.

  * \[x\] Wired full Tab 2 dual-input UI (URL auto-detect vs YouTube search cards, preset/trim/loudnorm controls, live SSE progress bar).

* \[x\] **Slice 2: Smart Lyrics Rescue & Offline SQLite Vault**

  * \[x\] Installed `beautifulsoup4==4.15.0` and `ddgs==9.16.1` (`from ddgs import DDGS`) and locked `requirements.txt`.

  * \[x\] Initialized `/data/vault.db` (`app/database.py`) with WAL mode, title/artist indexes, deduplicating upsert, and diacritic-/typo-tolerant offline search across `title`, `artist`, and `raw_lyrics` (<100ms).

  * \[x\] Built multi-source cascade (`app/services/lyrics_engine.py`: `vault.db` → LRCLIB → `ddgs` + `httpx` + `BeautifulSoup` with boilerplate cleanup & bounded timeouts) plus offline degradation.

  * \[x\] Implemented projection hygiene engine (`[Header]` stripper, 2/4-line `\n\n` splitter, smart >=80% ALL-CAPS & punctuation cleaner preserving Ghanaian/worship proper nouns, and Ghanaian ASCII fallback `ɛ→e, ɔ→o, ŋ→n`) and collision-safe atomic `.txt` export to `/data/exports/`.

  * \[x\] Wired `/api/lyrics/*` endpoints (`app/routers/lyrics.py`) and full Tab 1 UI (split-pane live editor, source badges, `Copy for EasyWorship` with LAN `execCommand` fallback + auto-save to vault, `Export .txt`, `Browse Vault`, and **"Grab Lyric Video Instead"** emergency bridge to Tab 2).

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

### Slice 1 — Verified (2026-12-16)
* **Live HTTP Check (`http://127.0.0.1:8000`):** `/` (`200`), `/static/styles.css` (`200`), `/static/app.js` (`200`), `/api/health` (`200`, all checks `true`), `/api/media/search?q=` (`400`), `/api/media/inspect` invalid URL (`422`), `/api/media/progress/missing` (`404`).
* **Offline & JS Hygiene:** Zero external CSS/JS CDN links in `/static`; `.\bin\deno.exe check static\app.js` passed (`OK`); `./temp/` empty (`0` items).
* **Exact `pytest` Output (`.venv\Scripts\pytest.exe -v`):**
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0 -- C:\Projects\EW7-Sidekick\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Projects\EW7-Sidekick
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 34 items

tests/test_api_health_settings.py::test_health_endpoint_in_dev_mode_with_binaries PASSED [  2%]
tests/test_api_health_settings.py::test_health_endpoint_reports_missing_binaries PASSED [  5%]
tests/test_api_health_settings.py::test_settings_get_and_post_persists_and_toggles_dev_mode PASSED [  8%]
tests/test_api_health_settings.py::test_settings_post_invalid_payload_returns_422_json PASSED [ 11%]
tests/test_api_health_settings.py::test_get_bind_host_respects_lan_bind_setting PASSED [ 14%]
tests/test_api_health_settings.py::test_ui_shell_serves_locally_with_zero_external_cdns PASSED [ 17%]
tests/test_api_health_settings.py::test_no_hardcoded_personal_user_paths_in_app_or_static PASSED [ 20%]
tests/test_api_media.py::test_media_search_returns_top_results_with_thumbnail_fallback PASSED [ 23%]
tests/test_api_media.py::test_media_search_empty_query_and_missing_binaries PASSED [ 26%]
tests/test_api_media.py::test_media_inspect_valid_and_invalid_urls PASSED [ 29%]
tests/test_api_media.py::test_media_download_and_sse_progress_stream_success PASSED [ 32%]
tests/test_api_media.py::test_media_download_validation_and_unknown_job_404 PASSED [ 35%]
tests/test_config.py::test_load_settings_creates_default_config PASSED   [ 38%]
tests/test_config.py::test_save_and_reload_settings_persists PASSED      [ 41%]
tests/test_config.py::test_dev_mode_fallback_creates_data_dev_ew7_folders PASSED [ 44%]
tests/test_config.py::test_real_ew7_folders_disable_dev_mode PASSED      [ 47%]
tests/test_config.py::test_partial_missing_folder_triggers_dev_mode_for_missing_only PASSED [ 50%]
tests/test_config.py::test_corrupt_config_recovers_safely PASSED         [ 52%]
tests/test_config.py::test_check_binaries_detects_yt_dlp_ffmpeg_and_deno PASSED [ 55%]
tests/test_config.py::test_unwritable_resolved_folder_reports_folder_error PASSED [ 58%]
tests/test_config.py::test_cleanup_stale_temp_removes_old_and_keeps_recent PASSED [ 61%]
tests/test_config.py::test_app_settings_rejects_invalid_values PASSED    [ 64%]
tests/test_media_engine.py::test_sanitize_filename_strips_all_windows_illegal_chars PASSED [ 67%]
tests/test_media_engine.py::test_sanitize_filename_preserves_ghanaian_utf8_and_caps_120 PASSED [ 70%]
tests/test_media_engine.py::test_sanitize_filename_guards_reserved_windows_names_and_empty PASSED [ 73%]
tests/test_media_engine.py::test_validate_media_url_accepts_http_and_rejects_invalid PASSED [ 76%]
tests/test_media_engine.py::test_parse_timestamp_and_trim_range PASSED   [ 79%]
tests/test_media_engine.py::test_extract_thumbnail_falls_back_to_last_thumbnails_entry PASSED [ 82%]
tests/test_media_engine.py::test_build_ytdlp_download_command_uses_portable_bin_and_h264_aac PASSED [ 85%]
tests/test_media_engine.py::test_build_ffmpeg_command_fast_copy_and_reencode_paths PASSED [ 88%]
tests/test_media_engine.py::test_collision_safe_atomic_deliver_never_overwrites PASSED [ 91%]
tests/test_media_engine.py::test_cross_drive_atomic_deliver_and_cleanup_on_error PASSED [ 94%]
tests/test_media_engine.py::test_pipeline_success_moves_atomically_and_cleans_temp PASSED [ 97%]
tests/test_media_engine.py::test_pipeline_failure_cleans_temp_and_leaves_ew7_clean PASSED [100%]

======================== 34 passed, 1 warning in 3.45s ========================
```

### Slice 2 — Verified (2026-12-16)
* **Live Chrome E2E Check (`http://127.0.0.1:8000`):** Hard reload produced **0 console errors** and **0 failed requests** (including `/static/favicon.svg` & `/favicon.ico` → `200`). Verified Ghanaian UTF-8 (`ɛ`, `ɔ`, `ŋ`) + ALL-CAPS cleaning (`"HALLELUJAH TO ONYAME,"` → `"Hallelujah to Onyame"`), ASCII Fallback toggle ON/OFF, `Save to Vault`, `Export .txt` (`data/exports/Mɛkra Nyi Awurade Ayɛ.txt`), ASCII-folded `"Mekra"` vault lookup with `Local Vault` badge, and zero-result `"Grab Lyric Video Instead"` emergency bridge launching Tab 2 YouTube search.
* **Offline & JS Hygiene:** Zero external CSS/JS CDN links in `/static/*`; `color-scheme: dark` / `light` added for native dark checkboxes/radios; `.\bin\deno.exe check static\app.js` passed (`OK`); `./temp/` empty (`0` items); offline Vault search on 151 songs verified `<100ms`.
* **Exact `pytest` Output (`.venv\Scripts\pytest.exe -v`):**
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0 -- C:\Projects\EW7-Sidekick\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Projects\EW7-Sidekick
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 51 items

tests/test_api_health_settings.py::test_health_endpoint_in_dev_mode_with_binaries PASSED [  1%]
tests/test_api_health_settings.py::test_health_endpoint_reports_missing_binaries PASSED [  3%]
tests/test_api_health_settings.py::test_settings_get_and_post_persists_and_toggles_dev_mode PASSED [  5%]
tests/test_api_health_settings.py::test_settings_post_invalid_payload_returns_422_json PASSED [  7%]
tests/test_api_health_settings.py::test_get_bind_host_respects_lan_bind_setting PASSED [  9%]
tests/test_api_health_settings.py::test_ui_shell_serves_locally_with_zero_external_cdns PASSED [ 11%]
tests/test_api_health_settings.py::test_no_hardcoded_personal_user_paths_in_app_or_static PASSED [ 13%]
tests/test_api_lyrics.py::test_vault_list_and_upsert_endpoints PASSED    [ 15%]
tests/test_api_lyrics.py::test_lyrics_format_endpoint PASSED             [ 17%]
tests/test_api_lyrics.py::test_lyrics_search_endpoint_offline_fallback_and_empty_query PASSED [ 19%]
tests/test_api_lyrics.py::test_lyrics_export_endpoint_writes_txt_and_autosaves_vault PASSED [ 21%]
tests/test_api_media.py::test_media_search_returns_top_results_with_thumbnail_fallback PASSED [ 23%]
tests/test_api_media.py::test_media_search_empty_query_and_missing_binaries PASSED [ 25%]
tests/test_api_media.py::test_media_inspect_valid_and_invalid_urls PASSED [ 27%]
tests/test_api_media.py::test_media_download_and_sse_progress_stream_success PASSED [ 29%]
tests/test_api_media.py::test_media_download_validation_and_unknown_job_404 PASSED [ 31%]
tests/test_config.py::test_load_settings_creates_default_config PASSED   [ 33%]
tests/test_config.py::test_save_and_reload_settings_persists PASSED      [ 35%]
tests/test_config.py::test_dev_mode_fallback_creates_data_dev_ew7_folders PASSED [ 37%]
tests/test_config.py::test_real_ew7_folders_disable_dev_mode PASSED      [ 39%]
tests/test_config.py::test_partial_missing_folder_triggers_dev_mode_for_missing_only PASSED [ 41%]
tests/test_config.py::test_corrupt_config_recovers_safely PASSED         [ 43%]
tests/test_config.py::test_check_binaries_detects_yt_dlp_ffmpeg_and_deno PASSED [ 45%]
tests/test_config.py::test_unwritable_resolved_folder_reports_folder_error PASSED [ 47%]
tests/test_config.py::test_cleanup_stale_temp_removes_old_and_keeps_recent PASSED [ 49%]
tests/test_config.py::test_app_settings_rejects_invalid_values PASSED    [ 50%]
tests/test_database.py::test_vault_initializes_schema_and_indexes PASSED [ 52%]
tests/test_database.py::test_vault_upsert_deduplicates_normalized_title_and_artist PASSED [ 54%]
tests/test_database.py::test_vault_diacritic_and_typo_tolerant_search PASSED [ 56%]
tests/test_database.py::test_vault_chorus_line_search_ranks_title_above_body PASSED [ 58%]
tests/test_database.py::test_vault_offline_search_is_under_100ms PASSED  [ 60%]
tests/test_lyrics_engine.py::test_format_lyrics_strips_headers_and_splits_2_and_4_lines PASSED [ 62%]
tests/test_lyrics_engine.py::test_smart_all_caps_cleaning_preserves_mixed_case_and_proper_nouns PASSED [ 64%]
tests/test_lyrics_engine.py::test_ghanaian_ascii_fallback_toggle PASSED  [ 66%]
tests/test_lyrics_engine.py::test_strip_synced_timestamps_and_html_boilerplate_cleanup PASSED [ 68%]
tests/test_lyrics_engine.py::test_search_cascade_vault_first_then_lrclib_dedup PASSED [ 70%]
tests/test_lyrics_engine.py::test_search_cascade_ddgs_fallback_when_lrclib_misses PASSED [ 72%]
tests/test_lyrics_engine.py::test_search_offline_resilience_still_returns_vault_hits PASSED [ 74%]
tests/test_lyrics_engine.py::test_export_lyrics_txt_sanitizes_avoids_collisions_and_saves_to_vault PASSED [ 76%]
tests/test_media_engine.py::test_sanitize_filename_strips_all_windows_illegal_chars PASSED [ 78%]
tests/test_media_engine.py::test_sanitize_filename_preserves_ghanaian_utf8_and_caps_120 PASSED [ 80%]
tests/test_media_engine.py::test_sanitize_filename_guards_reserved_windows_names_and_empty PASSED [ 82%]
tests/test_media_engine.py::test_validate_media_url_accepts_http_and_rejects_invalid PASSED [ 84%]
tests/test_media_engine.py::test_parse_timestamp_and_trim_range PASSED   [ 86%]
tests/test_media_engine.py::test_extract_thumbnail_falls_back_to_last_thumbnails_entry PASSED [ 88%]
tests/test_media_engine.py::test_build_ytdlp_download_command_uses_portable_bin_and_h264_aac PASSED [ 90%]
tests/test_media_engine.py::test_build_ffmpeg_command_fast_copy_and_reencode_paths PASSED [ 92%]
tests/test_media_engine.py::test_collision_safe_atomic_deliver_never_overwrites PASSED [ 94%]
tests/test_media_engine.py::test_cross_drive_atomic_deliver_and_cleanup_on_error PASSED [ 96%]
tests/test_media_engine.py::test_pipeline_success_moves_atomically_and_cleans_temp PASSED [ 98%]
tests/test_media_engine.py::test_pipeline_failure_cleans_temp_and_leaves_ew7_clean PASSED [100%]

======================== 51 passed, 1 warning in 4.38s ========================
```