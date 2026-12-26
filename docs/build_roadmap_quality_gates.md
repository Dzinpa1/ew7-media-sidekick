# EasyWorship 7 Media Sidekick — Build Progress & Quality-Gate Log

**Current phase** · Stage 8 final verification · 26 December 2026

## Windows review and final verification

Use `stage-8-final-verification` for the next rehearsal build. Record the full SHA from [the latest Windows run](https://github.com/Dzinpa1/ew7-media-sidekick/actions/workflows/stage-8-checks.yml?query=branch%3Astage-8-final-verification). A passing run qualifies that source revision for supervised rehearsal. Physical deployment is still on hold.

| Evidence | Result |
| --- | --- |
| Independent Windows report | Antigravity found shortcut failures on Ghanaian paths and CLI crashes after otherwise successful work on `906a1e5`. Review commit `a40e047` introduced native Unicode shortcuts, guarded console output, case-change cleanup and accessible trim reset. Its local report records 303 passes and four link-related skips. |
| Independent source verification | All 84 files matched GitHub on `a40e047`. Only 11 files differed from `906a1e5`. The [Windows run on 674c6d5](https://github.com/Dzinpa1/ew7-media-sidekick/actions/runs/51989012212) changed only the CI branch filter. All 307 tests passed with zero skips, including native shortcut read-back. Deno check, lint, offline browser and reference checks passed. |
| Two additional findings | Two distinct filenames with the same case-folded text could lose one history record. Redirected CP1252 output could print question marks in a valid path. Reproduced three failing checks, then verified all three after correcting the catalog and UTF-8 streams. The browser rehearsal now checks that resetting a clip clears its accessible description and error flags. |
| Original IPHC bulletins | The private December PDFs passed locally on both the reviewed code and the follow-up. 6 December had 20 unique references, including eight sermon passages and 28 verses. 13 December had 15 occurrences and 14 unique references. Each run built and reopened 21 decks with 180 editable slides in total and verified staging cleanup. |
| Follow-up source checks | Linux Python 3.12 ran 302 passing tests with six Windows-only skips under `-W error`. Confirm all 308 on Windows at the exact branch tip before accepting a build. |
| Portable evidence | Antigravity reports that the prior `a40e047` bundle passed Windows tool and runtime checks, same-drive copy verification, active-session rejection and locked rollback. The disposable upgrade preserved all 15 data and three reference files. That evidence applies to the prior build only. |

**Next gate.** Build a fresh release from the verified tip. Check the new manifest, real USB drive letter, application startup, Ghanaian shortcut paths and redirected output. Rehearse upgrade and rollback on an isolated copy. Use [the Windows review brief](ANTIGRAVITY_STAGE_8.md) and [the offline booth sheet](EW7_REHEARSAL.html) for physical checks. No private PDFs or church data belong in the source tree.

## Stage 8 verification · historical baseline, 21 December

Base commit `8b77527` on `stage-7-export-management`. Candidate branch `stage-8-release-audit`. Hold deployment pending [independent Windows review](ANTIGRAVITY_STAGE_8.md). **Hosted Windows checks passed on [baebd7e](https://github.com/Dzinpa1/ew7-media-sidekick/actions/runs/50764382335).** All 303 tests passed with warnings treated as errors and zero skips. Deno check and lint passed for all four scripts. The Chromium rehearsal covered 64 views and nine cache-disabled reloads. It confirmed no external requests, uncaught page errors or unexpected console errors. A separate conflicting save deliberately returned HTTP 409. Temporary storage ended empty and the reference tree matched Stage 7.

### Earlier development evidence

| Check | Development evidence |
| --- | --- |
| Automated suite | 263 passed, 4 Windows-only checks skipped with warnings treated as errors before adding the final regressions. Of the first 27 new checks, 26 passed. One provider fixture constructed a real HTTP client and hit a missing proxy dependency. The revised test replaces the client. |
| Vault | In a 2,501-song synthetic vault with repeated choruses, the median of three Linux searches for Ohene Kesee fell from 697.6 to 65.1 ms. A lyric phrase fell from 829.9 to 70.7 ms. Measure on the projection PC before drawing conclusions about a real library. |
| Interface | Twenty initial automated accessibility scans covering the four tabs and Settings at 375 and 1366 pixels in both themes reported no violations. The expanded browser run stopped at the new mocked media stream. The revised fixture uses a real local progress response and passed on Windows. |
| Bulletins | The two original PDFs produced 21 presentations containing 180 editable slides across all test modes. The 6 December sermon had 8 passages and 28 verses. A separate browser check downloaded six files with 63 slides, verified their bytes, opened them and confirmed empty temporary storage. |
| Deployment | Fixture builds and rollback checks ran without production binaries. The Windows runtime smoke check, actual portable bundle, USB update, tray, PowerPoint and booth hardware remain separate verification gates. Earlier Windows results apply only to their recorded versions. |

The original workspace disconnected before the full rerun. Changes were reconstructed against the published Stage 7 tree and verified on a hosted Windows runner. Recheck the two private PDFs locally against the final commit. They were excluded from GitHub and CI.

### Hosted Windows results

The [initial Windows regression report](https://github.com/Dzinpa1/ew7-media-sidekick/actions/runs/50763118375) recorded 297 passes and four failures. Downloads incorrectly rejected existing presentations on Windows. The corrected implementation compares two open handles for file identity and checks the current path against its history key. New tests cover switched handles, closed streams and changed paths.

The [Windows run on 74f7aeb](https://github.com/Dzinpa1/ew7-media-sidekick/actions/runs/50763750768) recorded 303 passed, zero failed and zero skipped. Deno checks and lint passed. Chromium reached the clipboard read-back assertion, where the original test required LF from the operating system. The updated check asserts the exact LF input at the native write call and accepts only LF or CRLF when reading it back. The UTF-8 text file check remains byte-for-byte.

## Stage 7 verification

Branch `stage-7-export-management` builds on published Stage 6B commit `0e9e181`. The main branch remains at `3977c29`. The [operator guide](USER_GUIDE.md#service-history) explains the choices and the [technical reference](TECHNICAL_REFERENCE.md#presentation-storage-and-recovery) documents the storage and recovery protocol.

| Check | Result |
| --- | --- |
| Automated checks with warnings treated as errors | 263 passed including 14 new export checks. Four Windows-only desktop checks skipped. |
| Offline interface | Deno type checks and lint plus Node syntax checks passed for all four local scripts. Chromium exercised 64 views and nine cache-disabled reloads. Zero unexpected console errors, uncaught page errors or external requests. The intentional vault conflict produced the expected 409. |
| History and downloads | Exercised date and theme search, numbered sets, replacement, cancellation including KJV design, Save As, Twi filenames and download verification. In both themes the history list fitted widths of 320, 768 and 1366 pixels. Automated accessibility scans reported no violations in the history, copy and conflict dialogs tested. |
| December bulletins | The full regression reopened 21 files and 180 editable slides. A separate browser run retrieved six prayer, confession and combined KJV presentations by date and theme. All six downloads matched the booth files byte for byte and reopened with 63 slides in total. |
| Recovery and isolation | Forced process exits during new publication and replacement restored the previous set. An exit after catalog commit retained the completed set. Also checked lock failures, invalid names, concurrent requests, stale approvals, redirected storage, paired access and cleanup. |
| Deployment | Upgrade fixtures preserved the catalog, pending record, backups and existing presentations. Windows app discovery and launch arguments used test doubles. Actual PowerPoint, Explorer, EasyWorship, Windows file locks, physical USB upgrade and booth output await hardware checks. No production bundle was built without the Windows media binaries. |

**Next release gate.** Rehearse the Windows portable release from a clean build, including the Stage 6B checks. Verify the previous installation and church backup before deployment.

## Stage 6B verification

Branch `stage-6b-ew7-feasibility` builds on published Stage 6 commit `5c88c62`. Main remains at `3977c29`.

**Decision recorded.** Keep reference copying, manual Scripture scheduling and optional PowerPoint import. No supported end-to-end interface for safe automatic Scripture insertion was found. See the [integration review](TECHNICAL_REFERENCE.md#easyworship-7-handoff) for sources and conditions for reconsideration.

| Check | Result |
| --- | --- |
| Automated checks with warnings treated as errors | 249 passed, four Windows-only tests skipped. The rehearsal example and bundle checksum manifest are covered. |
| Deno check and lint | Passed for all three local application scripts. |
| Offline browser | 64 views, nine cache-disabled reloads, zero external requests, uncaught page errors or unexpected console errors. The intentional concurrent save produced the expected 409. Verified escape, fallback selection, invalid-reference blocking and cancellation without marking progress. |
| Real bulletin handoff | Chromium copied the reference alone for all 20 and 15 rows and again for eight and one sermon entries in Live assistant. Zero prepared after each bulletin. This measures the sending browser only. |
| Presentation regression | Generated and reopened 21 presentations with 180 editable slides across both PDFs. The 6 December sermon produced eight references and 28 KJV slides. |
| Rehearsal aid | Standalone file opened offline in Chromium. Checked narrow layouts in both themes, status counts, literal Twi notes and print mode. No fixture content was read from church data. |
| Pending Windows evidence | Run the [rehearsal sheet](EW7_REHEARSAL.html) on an isolated Windows installation. Record the build, installed Bible selection, typing versus paste, highlighting, cancellation, scheduling, recovery and PowerPoint playback. Physical USB packaging, projection and live hardware checks remain open. This checkout lacks the four Windows media binaries. |

## Stage 6 verification

Branch `stage-6-slide-designer` builds on Stage 5B commit `d777882`. Main remains at `3977c29`. The pre-build blueprint and earlier logs are historical records. See the [current technical reference](TECHNICAL_REFERENCE.md) for the active storage, API and packaging details.

| Check | Result |
| --- | --- |
| Automated checks with warnings treated as errors | 248 passed, four Windows-only tests skipped |
| Deno check and lint, Node syntax | Passed for all three local scripts |
| Offline Chromium checks | 64 views, nine cache-disabled reloads, zero unexpected console or page errors and zero external requests. The intentional simultaneous-save conflict raised the expected 409. |
| Actual 6 and 13 December bulletins | Generated and reopened 21 files containing 180 editable slides across service and scripture scenarios. Each issue was tested with separate and combined KJV exports. |
| Browser export check | Reopened 15 files from both issues and rendered 93 slides in LibreOffice. Alphanumeric slide text survived conversion. Browser accessibility checks covered both themes at four widths in each designer workflow. |
| Packaging and upgrade | Fixture tests passed, including preserved design files. The local checkout lacks Windows media binaries. |
| Hardware | Windows PowerPoint, installed translations, projection equipment and physical USB deployment still need rehearsal. |

The designer uses original template shapes. Local changes support whole selections and individual slides. The prayer point and confession defaults are unchanged. A real template background exceeded the user upload size limit, so preview decoding now downsamples the original photo without changing the export. Keyboard undo and redo work after a toolbar button loses focus. Rechecks now flag potential overflow after text changes.

## Delivery sequence

- **Stages 1–5** retain the Windows tray and redirected Desktop work, offline interface, four workflows, bulletin dates and editable service details. Keep the original IPHC design available.
- **Stage 5B** adds a full-bulletin checklist, KJV review, corrections, shared progress and manual reference transfer to EasyWorship. PowerPoint starts with prayer points and confessions only. Acceptance includes both December PDFs, eight sermon passages covering 28 verses on 6 December and shared progress for the repeated Psalm on 13 December. Rehearse on the physical church PC before deployment.
- **Stage 6** delivered the visual PowerPoint designer and optional scripture exports. Use reviewed references to produce individual passage presentations or a combined presentation in the chosen order. Keep text editable, identify the translation, check overflow and retain the existing default selection. EasyWorship remains the primary scripture projection tool.
- **Stage 6B** completed the documented feasibility review and Sidekick handoff tests. Native automation is on hold. Windows rehearsal remains pending.
- **Stage 7** added presentation retrieval, date and theme search, Save As, downloads, local Windows actions and recoverable batch versioning. Cancellation leaves the original files unchanged.
- **Later release work** covers Windows USB verification and the church hardware rehearsal. Earlier acceptance records below describe their respective builds.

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

* \[x\] **Slice 3: WhatsApp Setlist Prep & 1-Click Engine Updater**

  * \[x\] Built WhatsApp setlist parser (`app/services/setlist_engine.py`, `POST /api/setlist/parse`) stripping chat headers/bullets/section headers while preserving Ghanaian UTF-8 (`ɛ`, `ɔ`, `ŋ`), short titles, inline time hints, and offline Local Vault status (`In Local Vault` vs. `Will Fetch Online`).

  * \[x\] Built sequential failure-isolated batch runner (`POST /api/setlist/run` + SSE `GET /api/setlist/progress/{job_id}`) with clean batch vault writes (no redundant upserts for unchanged vault hits), preset-to-folder routing (`720p`/`1080p` → Videos, `mp3` → Audio), and guaranteed `/temp` cleanup.

  * \[x\] Wired Tab 3 confirmation checklist, per-item progress badges, 1-click `Open in Lyrics Editor`, `Copy for EasyWorship`, and missed-song `Grab Lyric Video` bridge to Tab 2.

  * \[x\] Added 1-click `POST /api/settings/update-ytdlp` (`./bin/yt-dlp.exe -U` off the event loop, HTTP 409 guard during active downloads/batches/updates, partial artifact cleanup on failure, cached `yt_dlp_version` refresh in `/api/health` header badge) and Settings modal updater UI.

* \[x\] **Slice 4 (V1.1): IPHC Order-of-Service Slide Generator Migration**

  * \[x\] Installed `pypdf==7.4.0`, `python-pptx==1.0.2`, `python-multipart==0.0.34` and locked `requirements.txt`.

  * \[x\] Ported `iphc_slide_generator.py` into `app/services/slide_generator.py` preserving exact Tahoma width tables, deep XML slide cloning, offline `kjv_bible.json` resolution, and split-word repair without touching `/reference_v1_1/`.

  * \[x\] Externalized `max_chars_text`, title colors, font size bounds, split-decks toggle, and template selection into `/data/slide_config.json` (atomic writes + corrupt recovery) and editable `/data/corrections.txt` rules.

  * \[x\] Built `/api/slides/*` endpoints (`config`, `corrections`, `templates`, validated `templates/upload`, `parse-pdf`, `preview` with low-noise actionable warnings, and atomic collision-safe `generate` via `./temp/<id>/` → `/data/exports/`).

  * \[x\] Built Tab 4 (`IPHC Slides`) UI with PDF upload, order-of-service editor, `.pptx` template selector/uploader, editable pre-build slide preview & warnings, slide settings & `corrections.txt` panels, Dark/Light parity, and zero external CDNs.

* \[x\] **Slice 5: Portable Windows Packaging & Church PC Deployment**

  * \[x\] Built self-contained Windows portable packaging script (`scripts/package_portable.py`) bundling Embeddable Python `3.12.10` (`runtime/` + patched `python312._pth` + verified `Lib/site-packages`), `app/`, `static/`, `/bin` (`yt-dlp.exe`, `deno.exe`, `ffmpeg.exe`, `ffprobe.exe`), read-only `/reference_v1_1` default assets (`IPHC_Prayer_Points_6_Slides_New Template.pptx`, `kjv_bible.json`), launchers, booth guide, and clean empty `/data` & `/temp` while strictly excluding all dev/test/runtime artifacts.

  * \[x\] Updated `start_sidekick.bat` for hermetic space-safe dual-mode launch (`.\runtime\python.exe` → `.\.venv\Scripts\python.exe` with `cd /d "%~dp0"`), added `update_sidekick.bat` + `--upgrade <target_dir>` preserving `<target_dir>\data\` untouched with automatic `_BACKUP`, and authored `README_CHURCH_BOOTH.md`.

  * \[x\] Verified real standalone `dist\EW7-Sidekick\runtime\python.exe` boot end-to-end in Chrome across all 4 tabs (0 console errors, 0 external CDNs, isolated `/data/`, offline KJV + template verified).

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

### Slice 3 — Verified (2026-12-16)
* **Live Chrome E2E Check (`http://127.0.0.1:8000`):** Hard reload produced **0 console errors**, **0 external CDN requests**, and `yt-dlp 2026.12.12` header badge. Verified messy WhatsApp parsing (`Mɛkra Nyi Awurade Ayɛ` `In Local Vault` + `zzzxxyyynonexistent888` `Will Fetch Online`), sequential batch execution with failure isolation (`Ready` + `Needs Review` + collision-safe `Mɛkra Nyi Awurade Ayɛ (2).txt`), 1-click `Open in Lyrics Editor` handoff to Tab 1, and live `POST /api/settings/update-ytdlp` (`yt-dlp is already up to date (2026.12.12).`) with automatic header badge refresh.
* **Offline & Hygiene Audit:** Zero external CSS/JS CDN links in `/static/*`; `.\bin\deno.exe check static\app.js` passed (`OK`); `./temp/` empty (`0` items); `reference_v1_1/` untouched.
* **Exact `pytest` Output (`.venv\Scripts\pytest.exe -v`):**
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0 -- C:\Projects\EW7-Sidekick\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Projects\EW7-Sidekick
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 61 items

tests/test_api_health_settings.py::test_health_endpoint_in_dev_mode_with_binaries PASSED [  1%]
tests/test_api_health_settings.py::test_health_endpoint_reports_missing_binaries PASSED [  3%]
tests/test_api_health_settings.py::test_settings_get_and_post_persists_and_toggles_dev_mode PASSED [  4%]
tests/test_api_health_settings.py::test_settings_post_invalid_payload_returns_422_json PASSED [  6%]
tests/test_api_health_settings.py::test_get_bind_host_respects_lan_bind_setting PASSED [  8%]
tests/test_api_health_settings.py::test_ui_shell_serves_locally_with_zero_external_cdns PASSED [  9%]
tests/test_api_health_settings.py::test_no_hardcoded_personal_user_paths_in_app_or_static PASSED [ 11%]
tests/test_api_lyrics.py::test_vault_list_and_upsert_endpoints PASSED    [ 13%]
tests/test_api_lyrics.py::test_lyrics_format_endpoint PASSED             [ 14%]
tests/test_api_lyrics.py::test_lyrics_search_endpoint_offline_fallback_and_empty_query PASSED [ 16%]
tests/test_api_lyrics.py::test_lyrics_export_endpoint_writes_txt_and_autosaves_vault PASSED [ 18%]
tests/test_api_media.py::test_media_search_returns_top_results_with_thumbnail_fallback PASSED [ 19%]
tests/test_api_media.py::test_media_search_empty_query_and_missing_binaries PASSED [ 21%]
tests/test_api_media.py::test_media_inspect_valid_and_invalid_urls PASSED [ 22%]
tests/test_api_media.py::test_media_download_and_sse_progress_stream_success PASSED [ 24%]
tests/test_api_media.py::test_media_download_validation_and_unknown_job_404 PASSED [ 26%]
tests/test_api_setlist.py::test_setlist_parse_endpoint_and_validation PASSED [ 27%]
tests/test_api_setlist.py::test_setlist_run_and_sse_progress_stream PASSED [ 29%]
tests/test_config.py::test_load_settings_creates_default_config PASSED   [ 31%]
tests/test_config.py::test_save_and_reload_settings_persists PASSED      [ 32%]
tests/test_config.py::test_dev_mode_fallback_creates_data_dev_ew7_folders PASSED [ 34%]
tests/test_config.py::test_real_ew7_folders_disable_dev_mode PASSED      [ 36%]
tests/test_config.py::test_partial_missing_folder_triggers_dev_mode_for_missing_only PASSED [ 37%]
tests/test_config.py::test_corrupt_config_recovers_safely PASSED         [ 39%]
tests/test_config.py::test_check_binaries_detects_yt_dlp_ffmpeg_and_deno PASSED [ 40%]
tests/test_config.py::test_unwritable_resolved_folder_reports_folder_error PASSED [ 42%]
tests/test_config.py::test_cleanup_stale_temp_removes_old_and_keeps_recent PASSED [ 44%]
tests/test_config.py::test_app_settings_rejects_invalid_values PASSED    [ 45%]
tests/test_database.py::test_vault_initializes_schema_and_indexes PASSED [ 47%]
tests/test_database.py::test_vault_upsert_deduplicates_normalized_title_and_artist PASSED [ 49%]
tests/test_database.py::test_vault_diacritic_and_typo_tolerant_search PASSED [ 50%]
tests/test_database.py::test_vault_chorus_line_search_ranks_title_above_body PASSED [ 52%]
tests/test_database.py::test_vault_offline_search_is_under_100ms PASSED  [ 54%]
tests/test_lyrics_engine.py::test_format_lyrics_strips_headers_and_splits_2_and_4_lines PASSED [ 55%]
tests/test_lyrics_engine.py::test_smart_all_caps_cleaning_preserves_mixed_case_and_proper_nouns PASSED [ 57%]
tests/test_lyrics_engine.py::test_ghanaian_ascii_fallback_toggle PASSED  [ 59%]
tests/test_lyrics_engine.py::test_strip_synced_timestamps_and_html_boilerplate_cleanup PASSED [ 60%]
tests/test_lyrics_engine.py::test_search_cascade_vault_first_then_lrclib_dedup PASSED [ 62%]
tests/test_lyrics_engine.py::test_search_cascade_ddgs_fallback_when_lrclib_misses PASSED [ 63%]
tests/test_lyrics_engine.py::test_search_offline_resilience_still_returns_vault_hits PASSED [ 65%]
tests/test_lyrics_engine.py::test_export_lyrics_txt_sanitizes_avoids_collisions_and_saves_to_vault PASSED [ 67%]
tests/test_media_engine.py::test_sanitize_filename_strips_all_windows_illegal_chars PASSED [ 68%]
tests/test_media_engine.py::test_sanitize_filename_preserves_ghanaian_utf8_and_caps_120 PASSED [ 70%]
tests/test_media_engine.py::test_sanitize_filename_guards_reserved_windows_names_and_empty PASSED [ 72%]
tests/test_media_engine.py::test_validate_media_url_accepts_http_and_rejects_invalid PASSED [ 73%]
tests/test_media_engine.py::test_parse_timestamp_and_trim_range PASSED   [ 75%]
tests/test_media_engine.py::test_extract_thumbnail_falls_back_to_last_thumbnails_entry PASSED [ 77%]
tests/test_media_engine.py::test_build_ytdlp_download_command_uses_portable_bin_and_h264_aac PASSED [ 78%]
tests/test_media_engine.py::test_build_ffmpeg_command_fast_copy_and_reencode_paths PASSED [ 80%]
tests/test_media_engine.py::test_collision_safe_atomic_deliver_never_overwrites PASSED [ 81%]
tests/test_media_engine.py::test_cross_drive_atomic_deliver_and_cleanup_on_error PASSED [ 83%]
tests/test_media_engine.py::test_pipeline_success_moves_atomically_and_cleans_temp PASSED [ 85%]
tests/test_media_engine.py::test_pipeline_failure_cleans_temp_and_leaves_ew7_clean PASSED [ 86%]
tests/test_setlist_engine.py::test_parse_messy_whatsapp_message_preserves_ghanaian_utf8_and_short_titles PASSED [ 88%]
tests/test_setlist_engine.py::test_parse_empty_input_raises_400 PASSED   [ 90%]
tests/test_setlist_engine.py::test_batch_execution_isolates_failures_routes_presets_and_avoids_duplicate_vault_writes PASSED [ 91%]
tests/test_ytdlp_updater.py::test_update_ytdlp_updated_and_refreshes_cached_version PASSED [ 93%]
tests/test_ytdlp_updater.py::test_update_ytdlp_up_to_date PASSED         [ 95%]
tests/test_ytdlp_updater.py::test_update_ytdlp_offline_cleans_partial_artifacts PASSED [ 96%]
tests/test_ytdlp_updater.py::test_update_ytdlp_refuses_409_during_active_download_or_batch PASSED [ 98%]
tests/test_ytdlp_updater.py::test_update_ytdlp_missing_binary_returns_503 PASSED [100%]

======================= 61 passed, 1 warning in 12.06s ========================
```

### Slice 4 — Verified (2026-12-16)
* **Live Chrome E2E Check (`http://127.0.0.1:8000`):** Hard reload produced **0 console errors**, **0 external CDN requests**, and all 4 tabs (`Lyrics Rescue`, `Video & Audio Drop`, `Setlist Prep`, `IPHC Slides`). Verified default template (`IPHC_Prayer_Points_6_Slides_New Template.pptx`), `Load Sample` resolving offline KJV verses (`Psalms 91:11-12`, `1 Corinthians 15:58`), bogus reference (`Hezekiah 9:99`) amber pre-build warning, `.pptx` generation into `data/exports/` (`IPHC_Sunday_Service_Prayer_Points.pptx` & `IPHC_Sunday_Service_Confessions.pptx`), and `/data/slide_config.json` + `/data/corrections.txt` saves.
* **Offline & Hygiene Audit:** Zero external CSS/JS CDN links in `/static/*`; `.\bin\deno.exe check static\app.js` passed (`OK`); `./temp/` empty (`0` items); `/reference_v1_1/` completely untouched.
* **Exact `pytest` Output (`.venv\Scripts\pytest.exe -v`):**
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0 -- C:\Projects\EW7-Sidekick\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Projects\EW7-Sidekick
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 70 items

tests/test_api_health_settings.py::test_health_endpoint_in_dev_mode_with_binaries PASSED [  1%]
tests/test_api_health_settings.py::test_health_endpoint_reports_missing_binaries PASSED [  2%]
tests/test_api_health_settings.py::test_settings_get_and_post_persists_and_toggles_dev_mode PASSED [  4%]
tests/test_api_health_settings.py::test_settings_post_invalid_payload_returns_422_json PASSED [  5%]
tests/test_api_health_settings.py::test_get_bind_host_respects_lan_bind_setting PASSED [  7%]
tests/test_api_health_settings.py::test_ui_shell_serves_locally_with_zero_external_cdns PASSED [  8%]
tests/test_api_health_settings.py::test_no_hardcoded_personal_user_paths_in_app_or_static PASSED [ 10%]
tests/test_api_lyrics.py::test_vault_list_and_upsert_endpoints PASSED    [ 11%]
tests/test_api_lyrics.py::test_lyrics_format_endpoint PASSED             [ 12%]
tests/test_api_lyrics.py::test_lyrics_search_endpoint_offline_fallback_and_empty_query PASSED [ 14%]
tests/test_api_lyrics.py::test_lyrics_export_endpoint_writes_txt_and_autosaves_vault PASSED [ 15%]
tests/test_api_media.py::test_media_search_returns_top_results_with_thumbnail_fallback PASSED [ 17%]
tests/test_api_media.py::test_media_search_empty_query_and_missing_binaries PASSED [ 18%]
tests/test_api_media.py::test_media_inspect_valid_and_invalid_urls PASSED [ 20%]
tests/test_api_media.py::test_media_download_and_sse_progress_stream_success PASSED [ 21%]
tests/test_api_media.py::test_media_download_validation_and_unknown_job_404 PASSED [ 22%]
tests/test_api_setlist.py::test_setlist_parse_endpoint_and_validation PASSED [ 24%]
tests/test_api_setlist.py::test_setlist_run_and_sse_progress_stream PASSED [ 25%]
tests/test_api_slides.py::test_slides_config_and_corrections_endpoints PASSED [ 27%]
tests/test_api_slides.py::test_slides_templates_preview_and_generate_endpoints PASSED [ 28%]
tests/test_api_slides.py::test_slides_upload_validation_endpoints PASSED [ 30%]
tests/test_config.py::test_load_settings_creates_default_config PASSED   [ 31%]
tests/test_config.py::test_save_and_reload_settings_persists PASSED      [ 32%]
tests/test_config.py::test_dev_mode_fallback_creates_data_dev_ew7_folders PASSED [ 34%]
tests/test_config.py::test_real_ew7_folders_disable_dev_mode PASSED      [ 35%]
tests/test_config.py::test_partial_missing_folder_triggers_dev_mode_for_missing_only PASSED [ 37%]
tests/test_config.py::test_corrupt_config_recovers_safely PASSED         [ 38%]
tests/test_config.py::test_check_binaries_detects_yt_dlp_ffmpeg_and_deno PASSED [ 40%]
tests/test_config.py::test_unwritable_resolved_folder_reports_folder_error PASSED [ 41%]
tests/test_config.py::test_cleanup_stale_temp_removes_old_and_keeps_recent PASSED [ 42%]
tests/test_config.py::test_app_settings_rejects_invalid_values PASSED    [ 44%]
tests/test_database.py::test_vault_initializes_schema_and_indexes PASSED [ 45%]
tests/test_database.py::test_vault_upsert_deduplicates_normalized_title_and_artist PASSED [ 47%]
tests/test_database.py::test_vault_diacritic_and_typo_tolerant_search PASSED [ 48%]
tests/test_database.py::test_vault_chorus_line_search_ranks_title_above_body PASSED [ 50%]
tests/test_database.py::test_vault_offline_search_is_under_100ms PASSED  [ 51%]
tests/test_lyrics_engine.py::test_format_lyrics_strips_headers_and_splits_2_and_4_lines PASSED [ 52%]
tests/test_lyrics_engine.py::test_smart_all_caps_cleaning_preserves_mixed_case_and_proper_nouns PASSED [ 54%]
tests/test_lyrics_engine.py::test_ghanaian_ascii_fallback_toggle PASSED  [ 55%]
tests/test_lyrics_engine.py::test_strip_synced_timestamps_and_html_boilerplate_cleanup PASSED [ 57%]
tests/test_lyrics_engine.py::test_search_cascade_vault_first_then_lrclib_dedup PASSED [ 58%]
tests/test_lyrics_engine.py::test_search_cascade_ddgs_fallback_when_lrclib_misses PASSED [ 60%]
tests/test_lyrics_engine.py::test_search_offline_resilience_still_returns_vault_hits PASSED [ 61%]
tests/test_lyrics_engine.py::test_export_lyrics_txt_sanitizes_avoids_collisions_and_saves_to_vault PASSED [ 62%]
tests/test_media_engine.py::test_sanitize_filename_strips_all_windows_illegal_chars PASSED [ 64%]
tests/test_media_engine.py::test_sanitize_filename_preserves_ghanaian_utf8_and_caps_120 PASSED [ 65%]
tests/test_media_engine.py::test_sanitize_filename_guards_reserved_windows_names_and_empty PASSED [ 67%]
tests/test_media_engine.py::test_validate_media_url_accepts_http_and_rejects_invalid PASSED [ 68%]
tests/test_media_engine.py::test_parse_timestamp_and_trim_range PASSED   [ 70%]
tests/test_media_engine.py::test_extract_thumbnail_falls_back_to_last_thumbnails_entry PASSED [ 71%]
tests/test_media_engine.py::test_build_ytdlp_download_command_uses_portable_bin_and_h264_aac PASSED [ 72%]
tests/test_media_engine.py::test_build_ffmpeg_command_fast_copy_and_reencode_paths PASSED [ 74%]
tests/test_media_engine.py::test_collision_safe_atomic_deliver_never_overwrites PASSED [ 75%]
tests/test_media_engine.py::test_cross_drive_atomic_deliver_and_cleanup_on_error PASSED [ 77%]
tests/test_media_engine.py::test_pipeline_success_moves_atomically_and_cleans_temp PASSED [ 78%]
tests/test_media_engine.py::test_pipeline_failure_cleans_temp_and_leaves_ew7_clean PASSED [ 80%]
tests/test_setlist_engine.py::test_parse_messy_whatsapp_message_preserves_ghanaian_utf8_and_short_titles PASSED [ 81%]
tests/test_setlist_engine.py::test_parse_empty_input_raises_400 PASSED   [ 82%]
tests/test_setlist_engine.py::test_batch_execution_isolates_failures_routes_presets_and_avoids_duplicate_vault_writes PASSED [ 84%]
tests/test_slide_generator.py::test_tahoma_sizing_and_reference_normalization_parity PASSED [ 85%]
tests/test_slide_generator.py::test_slide_config_persistence_and_corrupt_recovery PASSED [ 87%]
tests/test_slide_generator.py::test_kjv_lookup_corrections_and_actionable_warnings PASSED [ 88%]
tests/test_slide_generator.py::test_blank_and_overflow_slide_warnings PASSED [ 90%]
tests/test_slide_generator.py::test_atomic_pptx_generation_collision_safety_and_readonly_reference PASSED [ 91%]
tests/test_slide_generator.py::test_template_upload_rejects_traversal_and_invalid_pptx PASSED [ 92%]
tests/test_ytdlp_updater.py::test_update_ytdlp_updated_and_refreshes_cached_version PASSED [ 94%]
tests/test_ytdlp_updater.py::test_update_ytdlp_up_to_date PASSED         [ 95%]
tests/test_ytdlp_updater.py::test_update_ytdlp_offline_cleans_partial_artifacts PASSED [ 97%]
tests/test_ytdlp_updater.py::test_update_ytdlp_refuses_409_during_active_download_or_batch PASSED [ 98%]
tests/test_ytdlp_updater.py::test_update_ytdlp_missing_binary_returns_503 PASSED [100%]

======================= 70 passed, 1 warning in 16.40s ========================
```

### Slice 5 — Verified (2026-12-16)
* **Portable Bundle Build & Standalone Chrome E2E (`dist\EW7-Sidekick\runtime\python.exe` on `http://127.0.0.1:8000`):** Hard reload produced **0 console errors**, **0 external CDN requests**, yellow `DEV MODE`, green `EW7 Ready`, green `yt-dlp 2026.12.12`, green `FFmpeg`, green `Deno`, and active output paths isolated inside `dist\EW7-Sidekick\data\dev_ew7\`. Verified all 4 tabs (strictly 1 panel visible at a time), empty clean vault (`Browse Vault (0)`), and Tab 4 default template + offline KJV resolution (`All pre-build checks passed`).
* **Offline & Hygiene Audit:** Zero external CSS/JS CDN links in `/static/*`; `.\bin\deno.exe check static\app.js` passed (`OK`); `dist/` and `.build_cache/` ignored in `.gitignore`; `/reference_v1_1/` originals untouched.
* **Exact `pytest` Output (`.venv\Scripts\pytest.exe -v`):**
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0 -- C:\Projects\EW7-Sidekick\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Projects\EW7-Sidekick
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 75 items

tests/test_api_health_settings.py::test_health_endpoint_in_dev_mode_with_binaries PASSED [  1%]
tests/test_api_health_settings.py::test_health_endpoint_reports_missing_binaries PASSED [  2%]
tests/test_api_health_settings.py::test_settings_get_and_post_persists_and_toggles_dev_mode PASSED [  4%]
tests/test_api_health_settings.py::test_settings_post_invalid_payload_returns_422_json PASSED [  5%]
tests/test_api_health_settings.py::test_get_bind_host_respects_lan_bind_setting PASSED [  6%]
tests/test_api_health_settings.py::test_ui_shell_serves_locally_with_zero_external_cdns PASSED [  8%]
tests/test_api_health_settings.py::test_no_hardcoded_personal_user_paths_in_app_or_static PASSED [  9%]
tests/test_api_lyrics.py::test_vault_list_and_upsert_endpoints PASSED    [ 10%]
tests/test_api_lyrics.py::test_lyrics_format_endpoint PASSED             [ 12%]
tests/test_api_lyrics.py::test_lyrics_search_endpoint_offline_fallback_and_empty_query PASSED [ 13%]
tests/test_api_lyrics.py::test_lyrics_export_endpoint_writes_txt_and_autosaves_vault PASSED [ 14%]
tests/test_api_media.py::test_media_search_returns_top_results_with_thumbnail_fallback PASSED [ 16%]
tests/test_api_media.py::test_media_search_empty_query_and_missing_binaries PASSED [ 17%]
tests/test_api_media.py::test_media_inspect_valid_and_invalid_urls PASSED [ 18%]
tests/test_api_media.py::test_media_download_and_sse_progress_stream_success PASSED [ 20%]
tests/test_api_media.py::test_media_download_validation_and_unknown_job_404 PASSED [ 21%]
tests/test_api_setlist.py::test_setlist_parse_endpoint_and_validation PASSED [ 22%]
tests/test_api_setlist.py::test_setlist_run_and_sse_progress_stream PASSED [ 24%]
tests/test_api_slides.py::test_slides_config_and_corrections_endpoints PASSED [ 25%]
tests/test_api_slides.py::test_slides_templates_preview_and_generate_endpoints PASSED [ 26%]
tests/test_api_slides.py::test_slides_upload_validation_endpoints PASSED [ 28%]
tests/test_config.py::test_load_settings_creates_default_config PASSED   [ 29%]
tests/test_config.py::test_save_and_reload_settings_persists PASSED      [ 30%]
tests/test_config.py::test_dev_mode_fallback_creates_data_dev_ew7_folders PASSED [ 32%]
tests/test_config.py::test_real_ew7_folders_disable_dev_mode PASSED      [ 33%]
tests/test_config.py::test_partial_missing_folder_triggers_dev_mode_for_missing_only PASSED [ 34%]
tests/test_config.py::test_corrupt_config_recovers_safely PASSED         [ 36%]
tests/test_config.py::test_check_binaries_detects_yt_dlp_ffmpeg_and_deno PASSED [ 37%]
tests/test_config.py::test_unwritable_resolved_folder_reports_folder_error PASSED [ 38%]
tests/test_config.py::test_cleanup_stale_temp_removes_old_and_keeps_recent PASSED [ 40%]
tests/test_config.py::test_app_settings_rejects_invalid_values PASSED    [ 41%]
tests/test_database.py::test_vault_initializes_schema_and_indexes PASSED [ 42%]
tests/test_database.py::test_vault_upsert_deduplicates_normalized_title_and_artist PASSED [ 44%]
tests/test_database.py::test_vault_diacritic_and_typo_tolerant_search PASSED [ 45%]
tests/test_database.py::test_vault_chorus_line_search_ranks_title_above_body PASSED [ 46%]
tests/test_database.py::test_vault_offline_search_is_under_100ms PASSED  [ 48%]
tests/test_lyrics_engine.py::test_format_lyrics_strips_headers_and_splits_2_and_4_lines PASSED [ 49%]
tests/test_lyrics_engine.py::test_smart_all_caps_cleaning_preserves_mixed_case_and_proper_nouns PASSED [ 50%]
tests/test_lyrics_engine.py::test_ghanaian_ascii_fallback_toggle PASSED  [ 52%]
tests/test_lyrics_engine.py::test_strip_synced_timestamps_and_html_boilerplate_cleanup PASSED [ 53%]
tests/test_lyrics_engine.py::test_search_cascade_vault_first_then_lrclib_dedup PASSED [ 54%]
tests/test_lyrics_engine.py::test_search_cascade_ddgs_fallback_when_lrclib_misses PASSED [ 56%]
tests/test_lyrics_engine.py::test_search_offline_resilience_still_returns_vault_hits PASSED [ 57%]
tests/test_lyrics_engine.py::test_export_lyrics_txt_sanitizes_avoids_collisions_and_saves_to_vault PASSED [ 58%]
tests/test_media_engine.py::test_sanitize_filename_strips_all_windows_illegal_chars PASSED [ 60%]
tests/test_media_engine.py::test_sanitize_filename_preserves_ghanaian_utf8_and_caps_120 PASSED [ 61%]
tests/test_media_engine.py::test_sanitize_filename_guards_reserved_windows_names_and_empty PASSED [ 62%]
tests/test_media_engine.py::test_validate_media_url_accepts_http_and_rejects_invalid PASSED [ 64%]
tests/test_media_engine.py::test_parse_timestamp_and_trim_range PASSED   [ 65%]
tests/test_media_engine.py::test_extract_thumbnail_falls_back_to_last_thumbnails_entry PASSED [ 66%]
tests/test_media_engine.py::test_build_ytdlp_download_command_uses_portable_bin_and_h264_aac PASSED [ 68%]
tests/test_media_engine.py::test_build_ffmpeg_command_fast_copy_and_reencode_paths PASSED [ 69%]
tests/test_media_engine.py::test_collision_safe_atomic_deliver_never_overwrites PASSED [ 70%]
tests/test_media_engine.py::test_cross_drive_atomic_deliver_and_cleanup_on_error PASSED [ 72%]
tests/test_media_engine.py::test_pipeline_success_moves_atomically_and_cleans_temp PASSED [ 73%]
tests/test_media_engine.py::test_pipeline_failure_cleans_temp_and_leaves_ew7_clean PASSED [ 74%]
tests/test_packaging.py::test_start_sidekick_bat_prioritizes_portable_runtime_and_quotes_paths PASSED [ 76%]
tests/test_packaging.py::test_update_sidekick_bat_preserves_data_and_creates_backup PASSED [ 77%]
tests/test_packaging.py::test_portable_bundle_includes_required_and_excludes_dev_artifacts PASSED [ 78%]
tests/test_packaging.py::test_packaging_fails_loudly_on_missing_binary_or_dependency PASSED [ 80%]
tests/test_packaging.py::test_upgrade_installation_overwrites_code_and_preserves_church_data PASSED [ 81%]
tests/test_setlist_engine.py::test_parse_messy_whatsapp_message_preserves_ghanaian_utf8_and_short_titles PASSED [ 82%]
tests/test_setlist_engine.py::test_parse_empty_input_raises_400 PASSED   [ 84%]
tests/test_setlist_engine.py::test_batch_execution_isolates_failures_routes_presets_and_avoids_duplicate_vault_writes PASSED [ 85%]
tests/test_slide_generator.py::test_tahoma_sizing_and_reference_normalization_parity PASSED [ 86%]
tests/test_slide_generator.py::test_slide_config_persistence_and_corrupt_recovery PASSED [ 88%]
tests/test_slide_generator.py::test_kjv_lookup_corrections_and_actionable_warnings PASSED [ 89%]
tests/test_slide_generator.py::test_blank_and_overflow_slide_warnings PASSED [ 90%]
tests/test_slide_generator.py::test_atomic_pptx_generation_collision_safety_and_readonly_reference PASSED [ 92%]
tests/test_slide_generator.py::test_template_upload_rejects_traversal_and_invalid_pptx PASSED [ 93%]
tests/test_ytdlp_updater.py::test_update_ytdlp_updated_and_refreshes_cached_version PASSED [ 94%]
tests/test_ytdlp_updater.py::test_update_ytdlp_up_to_date PASSED         [ 96%]
tests/test_ytdlp_updater.py::test_update_ytdlp_offline_cleans_partial_artifacts PASSED [ 97%]
tests/test_ytdlp_updater.py::test_update_ytdlp_refuses_409_during_active_download_or_batch PASSED [ 98%]
tests/test_ytdlp_updater.py::test_update_ytdlp_missing_binary_returns_503 PASSED [100%]

======================= 75 passed, 1 warning in 19.04s ========================
```
### Booth reliability review · 2026-12-17

**Status** • Source checks complete. Windows deployment and projection rehearsal pending. No Windows release tag.

| Area | Earlier behavior | Current decision |
| --- | --- | --- |
| Search and copy | Vault results waited for online requests. Clipboard had a stale-text fallback. | Enter searches locally. Online lookup is explicit. Copy requires a current successful format. |
| Group preparation | A fuzzy first result could become a finished song. | Vault-only default in the UI. Unique normalized titles for automatic selection. |
| Storage | Concurrent identity checks and output numbering could race. | Immediate SQLite write transactions, closed connections, serialized publication and confined paths. |
| Media and progress | Unbounded download wait and event retention. | Bounded jobs and replay, heartbeat and event IDs, watchdog and updater recovery. |
| Slides | A changed verse reference could retain unrelated text. | Invalidate stale previews and re-check references. Stage both decks before publishing. |
| Upgrade | Separate destructive replacement paths. | Verified clean release, staged update, retained sibling backups, immutable existing reference assets. |

**Checkpoint** • Implementation commit bccbf1171e3529e4fbccb4f5d04e1b18ff5ff31c based on 55b8e8f. The source snapshot matched the upstream Git tree before editing. No changes to the legacy reference tree. Church files are excluded from source control.

- Baseline on Linux Python 3.12.16 with pinned dependencies: 75 passed, one Starlette client deprecation warning. Added the supported test client dependency.
- Final source run of `python -m pytest -q -W error` returned 111 passed in 2.84s. Coverage rerun returned 111 passed in 8.36s. Statement coverage for app and scripts.package_portable was 87% (3,347 statements, 430 missed).
- Deno 2.9.9 check and lint passed for static/app.js. Ruff E9, F, I and UP035 checks passed. pip check passed.
- Chromium 158 with local Uvicorn and disposable storage: 48 views across four sizes, two themes and six surfaces, nine cache-disabled reloads, zero console errors, page errors, HTTP errors or external browser requests. Clipboard, Twi text export, search, offline batch, sample deck generation, changed KJV reference and Settings persistence exercised.
- System FFmpeg 7.1.6 and FFprobe processed a two-second synthetic clip at a path containing Ghanaian characters. Verified H.264/AAC copy and trim paths and MP3 output. Media provider and updater calls used fixtures in the automated suite.
- Nine packaging tests passed using stub executables and a fixture runtime. A real build stopped at the required binary check. No Windows executables were supplied. No actual Windows launcher, LAN device, EasyWorship or PowerPoint playback test was possible here.

**Remaining release gate** • Follow the Windows rehearsal in DEPLOYMENT_GUIDE.md. Check a clean USB copy, upgrade a disposable prior installation, compare data and reference checksums, confirm actual media pickup and view the output on the projector before switching booth versions.

### Independent Windows Audit, Defect Remediation & Desktop Tray Integration · 2026-12-17

**Status** • Windows source checks, real portable USB build (`dist/EW7-Sidekick/`), real `update_sidekick.bat` upgrade rehearsal, and real windowless `runtime\pythonw.exe` system tray / single-instance / graceful shutdown verification all PASSED. Physical church projection PC rehearsal (EasyWorship 7 watched-folder auto-pickup, PowerPoint projector check, live phone LAN test) remains pending on church hardware.

- **Confirmed Defects Fixed from `booth-reliability` (`636b3e3`):**
  1. `static/app.js` (`handleBrowseVault`): fixed `"Browse vault (undefined)"` regression caused by reading `songs.count` on an array response; now refreshes via `/api/lyrics/vault/count`.
  2. `tests/test_booth.py` (`test_no_storage_redirect`): fixed Windows `WinError 1314` symlink privilege failure by creating a real NTFS directory junction (`mklink /J`) on Windows (with sandbox fallback).
  3. `app/boundary.py`: fixed `POST`/`PUT`/`PATCH` body-size enforcement so empty-body or chunked requests without `Content-Length` are not falsely rejected with HTTP 413, while capping actual streamed body bytes at `MAX_BODY` (26 MiB).
  4. `app/config.py` (`export_folder`): hardened symlink/junction component checks and NTFS case-preserving path resolution.
  5. `app/services/media_engine.py` (`update_ytdlp`): added retry backoff when restoring `yt-dlp.exe` from recovery backup to survive transient Windows Defender file locks.
  6. `app/routers/settings.py` + `static/`: added localhost-only `GET /api/settings/lan-info` and Settings modal + tray visibility for LAN pairing credentials (previously console-only), plus Tab 1 zero-result `Search Online Lyrics` button and explicit `Resources\Videos` / `Resources\Audio` guidance.
  7. `scripts/package_portable.py`: enforced deterministic LF (`newline="\n"`) `SHA256SUMS` manifests, verified `runtime/pythonw.exe` and `static/sidekick.ico`, and bundled all desktop launchers.
  8. Reconciled contradictory release-status header in this document.
- **Windows Desktop Experience Implemented (`app/desktop.py` + `static/sidekick.ico`):**
  - Native Win32 `ctypes` system tray host running under `runtime\pythonw.exe` / `.venv\Scripts\pythonw.exe` with zero visible Command Prompt and zero extra pip/Node dependencies.
  - Dedicated multi-size application icon (`static/sidekick.ico`), single-instance Win32 Named Mutex (`Local\EW7MediaSidekick_SingleInstance`, duplicate rejected in ~140ms), fast readiness-gated browser open (`/favicon.ico`), optional `Start with Windows` (`HKCU\...\Run`), 1-click Desktop shortcut (`create_desktop_shortcut.bat`), rotating `/data/sidekick.log`, and graceful Win32 `WM_CLOSE` shutdown (`Exit Sidekick` tray menu & `stop_sidekick.bat`).
- **Real Windows Verification Evidence (Windows Python 3.12.10):**
  - `pytest -v -W error`: **120 passed, 0 failed, 0 warnings** (plus native Windows `HKCU\Run` registry roundtrip and real NTFS `mklink /J` junction test verified outside sandbox).
  - `bin\deno.exe check static\app.js` and `bin\deno.exe lint static\app.js`: **PASSED (0 errors)**.
  - Real portable `./bin/ffmpeg.exe` & `./bin/ffprobe.exe`: verified H.264/AAC fast copy + `loudnorm`, trimmed re-encode, and MP3 encoding on a Ghanaian UTF-8 filename (`Mɛkra_test.mp4`).
  - Real portable USB build (`scripts\package_portable.py` + `--verify dist\EW7-Sidekick`): **PASSED** with real `python.exe`/`pythonw.exe`, real `yt-dlp.exe` (`2026.12.12`), `deno.exe` (`2.9.9`), `ffmpeg.exe`, `ffprobe.exe`, `sidekick.ico`, and verified `SHA256SUMS`.
  - Real `update_sidekick.bat` upgrade rehearsal on a path with spaces (`Church Media\EW7 Sidekick`): **PASSED** (`UPGRADE_RC=0`, sibling `_BACKUP` created, `/data/` and `/reference_v1_1/` preserved byte-for-byte).
  - Real standalone portable `runtime\pythonw.exe -m app.desktop` E2E: **PASSED** (windowless boot, `/api/health` OK with `yt-dlp 2026.12.12`, duplicate launch blocked in 140ms, Ghanaian UTF-8 vault/export, offline Vault-only setlist SSE batch, offline KJV dual `.pptx` generation, `temp/` empty, graceful `stop_sidekick.bat` exit code 0).
  - Note: Interactive Chrome DevTools verification timed out awaiting the Chrome "Allow remote debugging?" dialog on this run; all live HTTP/SSE/static/CSP/workflow endpoints were verified end-to-end against the running portable server, and Deno static checks passed with zero errors.
