# Technical reference

## Process and storage

Run a single Uvicorn worker. FastAPI serves local static assets and synchronous work through the thread pool. Long downloads and sequential batches run on bounded background workers. Keep the process alive until jobs finish. Multiple independent servers sharing one installation are unsupported.

| Location | Purpose |
| --- | --- |
| app/main.py, app/boundary.py | Application lifespan, exception mapping, local host, streamed body limit, and LAN policy |
| app/desktop.py | Windowless `pythonw.exe` host, native Win32 `ctypes` system tray, single-instance named mutex, readiness-gated browser open, HKCU auto-startup, Desktop `.lnk` shortcut, rotating `/data/sidekick.log`, and `WM_CLOSE` graceful shutdown |
| app/routers, app/models.py | JSON and upload contracts. Read the local /openapi.json for exact schemas. |
| app/config.py, app/database.py | Validated config, per-operation SQLite connections, vault queries and writes |
| app/services | Lyrics, media, WhatsApp and IPHC domain logic |
| app/progress.py | In-memory job retention, SSE snapshots, resume and heartbeat |
| data | config.json, slide_config.json, corrections.txt, bible_cache.json, vault.db and companions, templates, scripture_prep, slide_designs, exports, export_history, dev_ew7 fallback |
| temp | Disposable per-job staging. Startup attempts removal of entries older than one hour. |
| reference_v1_1 | Immutable default PowerPoint and KJV JSON. The legacy Python file is source history only. |
| scripts/package_portable.py | Release assembly, SHA-256 verification, staged update and rollback |

No EasyWorship database integration exists. Do not use the internal Songs.db for migration, search, backup or diagnostics. Watched Resources subfolders and clipboard text are the integration boundary.

SQLite checks WAL availability at startup and uses a five-second busy timeout. Only initialization may create the vault. Each connection checks the local vault and its journal files for links. A missing vault during a session returns 503. Stop and restore a complete backup before restarting. A write takes BEGIN IMMEDIATE before comparing folded title and artist. Search normalizes diacritics and Ghanaian letters, ranks title and artist before body matches, and scores candidates in Python. This remains a full scan. Per-query caches hold up to 4,096 folded lines and 4,096 similarity results. A bounded result set preserves recency ties and computes revision hashes only for returned songs. There is no persistent search cache or schema migration. Setlist parsing scans titles and IDs once. Ambiguous titles need an operator selection. The worker rechecks the chosen revision before export. The title and artist are the upsert identity. There is no revision history.

Config writes use sibling temporary files and replacement. Malformed settings are backed up before recovery. Unsafe legacy export locations revert to the local default on load. Text exports and media use a shared process lock around collision numbering and publication. Cross-volume delivery copies to a hidden-name .ew7tmp beside the target before publication. Windows uses a non-replacing rename. POSIX uses a hard link and unlinks the staged file. A competing writer causes a numbered retry. Each file publishes atomically. PowerPoint publication uses the separate recovery protocol below. A vault save and text export are separate operations.

## Offline interface

The browser loads plain HTML, CSS, JavaScript and SVG assets from the local server. The two bundled Inter variable font subsets come from `@fontsource-variable/inter` 5.3.2. Keep the SIL Open Font License in static/fonts alongside both WOFF2 files. No Node installation or font installation is required. The landscape in the lyrics preview is an illustration. Clipboard, text exports and PowerPoint generation remain independent of browser styling.

The tab list switches to horizontal navigation below 1050 CSS pixels. The editor and slide preview stack below 836 pixels. Settings sections share one form. The server enforces booth-only changes even if client controls are bypassed.

## API map

All paths below start with /api. JSON is the default. Multipart endpoints expect a file field. Use the local schema for optional fields and response types. Browser requests are same-origin. Static docs UIs that require a CDN are disabled.

| Method and suffix | Behavior |
| --- | --- |
| GET /ready | Empty 204 with X-Sidekick-Ready set to ew7-v1 after startup. The desktop checks this marker on loopback. It distinguishes unrelated listeners and provides no authentication. |
| GET /health, GET /settings, GET /settings/lan-info | Effective paths, development fallback and media readiness, saved defaults with a can_manage flag, or localhost-only active LAN URLs & session password |
| POST /settings, POST /settings/update-ytdlp | Local administrator actions. Binding changes require restart. The updater holds an exclusive gate, uses a recovery copy and checks the version. |
| GET /lyrics/vault, /lyrics/vault/count | Recent 200 or up to 50 filtered with q. The count endpoint returns the full total. |
| GET /lyrics/search?q= | Explicit online request with local results, LRCLIB, then DDGS on a miss. Providers can fail independently of the vault. |
| POST /lyrics/vault, /lyrics/format, /lyrics/export | Upsert original text, format only, or upsert and deliver UTF-8 text with two LF characters between slides |
| GET /media/search?q=, POST /media/inspect | Top five YouTube results or public link metadata. The browser uses local graphics and shows the selected recording before download. |
| POST /media/download | Validate link, trim and preset. Return job_id. |
| POST /setlist/parse, /setlist/run | Offline checklist or run checked items sequentially. Send vault_only=true for offline mode. The browser defaults to true, the API default remains false for older clients. |
| POST /media/cancel/{job_id}, /setlist/cancel/{job_id} | Request a stop. A 202 acknowledges the request. Check the final snapshot for the outcome. A finished job returns 409. A batch stops after the current item. |
| GET /media/progress/{job_id}, /setlist/progress/{job_id} | SSE snapshots. Use local_fallback on a finished download or setlist item to identify manual import. The legacy media success status alone does not establish pickup. Close on saved file, Error, Cancelled or batch done. A resumed stream replays the terminal snapshot even when its ID matches the cursor. |
| GET /slides/exports | Filter by `q` and ISO `day`. Page by zero-based `offset` in batches of 40. Returns newest changes first. |
| GET /slides/exports/{key}/download | Validate the selected local file and stream a PPTX attachment with a UTF-8 name |
| POST /slides/exports/{key}/copy | Save a named copy beside the source using `name` and the conflict options below |
| POST /slides/exports/{key}/open | Local Windows requests only. Set `target=powerpoint` or `target=folder`. The client supplies no command or path. |
| GET or POST /slides/config, /slides/corrections | Read or replace slide settings or correction text |
| GET /slides/templates, POST /slides/templates/upload | List or validate and save a custom PPTX under data/templates |
| POST /slides/designer/layout | Build the selected template’s preview geometry for up to 250 slide items |
| GET or POST /slides/designer/presets | List designs or create a named preset without replacing an existing one |
| POST /slides/designer/images/{kind}, GET /slides/designer/images/{kind}/{key} | Store or retrieve a normalised background or logo |
| POST /slides/designer/scriptures | Preview or build KJV passage decks from reviewed checklist indices |
| POST /slides/scriptures, /slides/scriptures/lookup | Read or update a bulletin checklist, or preview one offline KJV passage |
| POST /slides/parse-pdf, /slides/preview, /slides/generate | Parse a text PDF, check supplied text or edited slides, or build combined or split decks |

### Protecting an operator’s work

- Vault records carry a `revision` derived from the ID, title, artist, language and original words. Browser saves and exports send `expected_revision`. An empty string protects a new draft from overwriting different content. A matching revision permits replacement. Identical content succeeds without rewriting the record. SQLite checks this within the write transaction. A stale replacement returns HTTP 409 with `detail` and `current`. Review the current song before retrying with its revision. Legacy clients omitting this field or sending null retain unconditional upsert behavior. This adds no schema migration or version history.
- A setlist selection pairs `vault_song_id` and `chosen_revision`. Processing verifies the saved title and revision before using that arrangement. A mismatch requires review. The parser distinguishes clips by URL and time range. Each line can carry one range. The browser retains completed rows during retries in the current checklist.
- PDF preview accepts the selected `template_path` as a multipart form field alongside the PDF. Check edits after changing a reference or the date. The previous preview is held in browser memory while editing the source text. Reloading discards it.

Expect 400 for workflow errors, 401 for unpaired LAN clients, 403 for origin or administration restrictions, 404 for an unknown job, 409 for stale song edits, capacity or maintenance conflicts, 413 for oversized uploads, 422 for validation, 423 for deck delivery issues, 503 for unavailable tools or storage and 504 for tool timeout. Check the response content type before parsing. The updater can return a structured offline or error result with HTTP 200.

## Designer and scripture decks

- `compose_slide` clones and fills the same prototype for layout and publication. The browser overlays sparse `SlideItem.design` values on the base geometry in points. The writer applies the corresponding properties to editable text runs, paragraph alignment, line spacing, slide fill and a separate logo picture. Missing values inherit the prototype. The selected original remains read-only.
- The preview targets the supplied 16:9 IPHC prototypes. Custom template art, master effects, text shadows, theme fonts and exact wrapping can differ. Browser checks estimate overflow, logo overlap and contrast against solid fills. Edited slide rechecks include a server-side Tahoma height estimate. Confirm final output in PowerPoint.
- Images are decoded with Pillow, normalised and re-encoded as a 1600 × 900 JPEG background or a 512 × 512 transparent-padded PNG logo. Uploads are limited to 8 MiB, 16 megapixels and one frame. Identical normalised content shares a SHA-256 key. Local image retrieval checks the key and content. Names and asset keys never select arbitrary file paths.
- Designer uploads and saved presets persist under `data/slide_designs`. Images are saved on upload, even when the operator later cancels the design. Preserve this entire folder on backup and upgrade. Presets are shared, limited to 100 names, protected by a process lock and written atomically. Name conflicts return 409. Undo and redo keep up to 60 edits in the open designer.
- Scripture requests carry `raw_text`, the checklist `revision`, ordered zero-based `indices` and optional `template_path`. Mode `preview` returns one slide per verse. Modes `combined` and `individual` take a valid service date, optional service name and one design per verse. The server checks the checklist revision again and resolves KJV from local data. Repeated occurrences may be selected separately. Duplicate indices are rejected. No readiness marks are changed.
## Presentation storage and recovery

Service and KJV builds and Save As use one publisher. Requests default to `on_conflict=version` for older clients. The interface sends `ask`. On collision the response has no files and returns the conflicting names and a confirmation value. Cancellation ends here. A second request with `version` selects a free suffix for the whole set. Local `replace` requires the confirmation from the same destination set. The server checks existing content and file identity, rejects stale choices with 409 and checks for Office lock files. A paired LAN client can create and download copies but receives no replacement confirmation or desktop actions. Desktop PowerPoint is resolved through Windows App Paths and started with separate arguments. Explorer opens only the validated containing directory.

A new file gets its own case-preserving catalog key. On replacement, the catalog removes obsolete case variants only when their exact directory entries have disappeared. Comparing folded names alone can conflate independent documents. Existing files that lost metadata in a prior build remain available by filename.

The server enumerates the configured output folder and immediate ISO date directories. It excludes Office lock files, redirected entries and hard links. An opaque key reflects the full location and file metadata. Lookups resolve against the current files and check PowerPoint package entries. Downloads compare the open stream against a second handle to the same file and recheck the path against the history key before sending bytes. Mixing file descriptor and path metadata rejected valid presentations on Windows. A moved or edited file may require a refresh. The catalog adds service, theme and slide counts to the physical list. Count information is suppressed when size or modification time changes. Keep only trusted presentations in this folder. Package checks do not establish document safety.

The publisher serializes operations in one server process. It stages all decks, makes recovery copies of originals and writes a pending record under `data/export_history` in a directory keyed by the configured relative folder. A new file cannot overwrite a competing file. Replacement uses a same-volume atomic rename per file. The catalog’s batch ID marks the whole set committed. A restart or the next operation checks the pending record. Uncommitted publication is rolled back against file identities and content digests. A committed set is retained and temporary copies are removed. Uncertain recovery blocks export access and preserves the evidence. Lyrics and media remain independent.

Run one server per installation. Avoid concurrent external edits during publication. Another program may see individual files before the batch completes. The tests simulate process termination. Storage failure, antivirus locks and sudden hardware power loss still require a verified backup. Always preserve the exports and their matching history directory together.

## Scripture preparation

- `POST /api/slides/scriptures` takes `raw_text` (up to 100,000 characters). The default `scan` action reads the full text independently of slide groups. It returns `revision`, ordered `entries`, `unique` and `prepared` totals. Each entry carries a source, page, original and current reference, verse count, validity, note, repeat count and prepared flag. Manually added entries have page zero.
- The scanner uses section headings and form feeds, then matches full or abbreviated book names, numbered books, lists, verse ranges and cross-chapter ranges. Exact normalised references share progress. Overlapping ranges remain separate. Unrecognised spellings, unusual columns and ambiguous headings need operator review. Chapter-only citations are flagged. No OCR is performed.
- Resend the same text and current revision to change the checklist. Use `action` values `add` with `reference`, `edit` with `index` and `reference`, `remove` with `index`, `mark` with `index` and `prepared`, or `reset` to clear all marks. Indices are zero-based in the full response. There is a 500-entry limit. A stale write returns HTTP 409. Rescan before retrying.
- The first change writes edits, additions and marked references atomically to `data/scripture_prep/<digest>.json`. The SHA-256 digest uses line-ending-normalised bulletin text and its original reference sequence. The file omits the full bulletin and KJV text. Different service names using identical text share a checklist. A process lock covers revision checking and updates. Run one server per installation.
- `POST /api/slides/scriptures/lookup` accepts one `reference` such as `Romans 6:6-14` and returns numbered KJV verses from the local Bible. A preview is limited to 200 verses. The clipboard contains the reference only. The operator controls translation, schedule and projection in EasyWorship. See the optional [EasyWorship Scriptures guide](https://support.easyworship.com/support/solutions/articles/24000020401-scriptures).

## EasyWorship 7 handoff

**Stage 6B decision, 20 December 2026.** Keep reference copying and operator-controlled scheduling. Do not ship automatic insertion or projection. No supported interface for creating and confirming native Scripture items was identified in the materials reviewed. This is a release decision limited to the documented capabilities below. Installed-build testing remains open.

| Route reviewed | Evidence and decision |
| --- | --- |
| Native Scripture search | The [Scriptures guide](https://support.easyworship.com/support/solutions/articles/24000020401-scriptures) documents selecting the Bible, typing a reference and dragging the selection into the schedule. [Range selection](https://help.easyworship.com/AddingScripturetotheSchedule.html) includes a warning about double-clicking with Live on. Keep the operator in control. Verify paste separately on each Windows build. |
| Remote and control surfaces | [EasyWorship Remote](https://support.easyworship.com/support/solutions/articles/24000028054-using-the-easyworship-remote-app), [Stream Deck](https://support.easyworship.com/support/solutions/articles/24000072291-stream-deck-plug-in), [Bitfocus Companion](https://support.easyworship.com/support/solutions/articles/24000076099-bitfocus-companion-plug-in) and [MIDI](https://help.easyworship.com/MidiControl.html) cover show control. The [Companion action list reviewed](https://github.com/bitfocus/companion-module-softouch-easyworship/blob/5e1475b5efacc92acdf1ac914451f3c5dfa3aaf1/src/actions.js) provides navigation and playback. No action there selects a translation, searches for a verse and confirms creation of a schedule item. Leave remote control disabled unless independently needed. |
| Keyboard or mouse simulation | [EasyWorship 7 shortcuts](https://support.easyworship.com/support/solutions/articles/24000020383-shortcut-keys-for-easyworship-7) depend on focus and can control live output. Sending keys or clicking coordinates cannot reliably establish the target, verify selection, cancel or distinguish a slow insertion from a failed one. No global shortcuts, macros or unattended retries. |
| PowerPoint | The [quick start guide](https://support.easyworship.com/support/solutions/articles/24000020385-quick-start-guide) covers dragging a local file into a schedule or browsing through Add Item. [Library import](https://support.easyworship.com/support/solutions/articles/24000029975-how-to-add-a-powerpoint-presentation) is optional. Check [desktop PowerPoint availability](https://support.easyworship.com/support/solutions/articles/6000109543-exclamation-mark-on-powerpoint-presentation) and actual playback on the target machine. The exported KJV text stays fixed when the operator changes the Bible in EasyWorship. |
| Direct file or protocol access | Exclude access to EasyWorship databases, rewriting schedule files and private remote protocols. Sidekick never fetches installed translation text. Manage [licensed Bibles](https://support.easyworship.com/support/solutions/articles/24000020384-purchasing-installing-bibles) in EasyWorship. |

**Failure boundaries.** Copy changes the device clipboard. Closing the assistant leaves that clipboard intact. A successful copy says nothing about the receiving window. The operator checks the actual edition, endpoints and schedule item before marking prepared. If the destination is unclear, stop, inspect the scratch schedule and avoid a duplicate drop. Undo prepared only changes Sidekick progress. A phone clipboard may be separate from the projection PC.

**Windows evidence.** Open the saved [offline rehearsal sheet](EW7_REHEARSAL.html) in a browser on the test PC. Its example deliberately mixes valid and invalid references. Print or copy the completed record before closing. Keep results with the test data. All Windows cases begin untested. The sheet runs independently of Sidekick, sends no commands and requires no network. The documentation links above are for maintainers only.

**Reconsider automation** only if a supported offline interface can target a specified draft schedule, identify the requested edition, return the exact selected range, await operator approval and confirm insertion with an item identifier. Require safe cancellation before insertion and reliable reconciliation after a timeout. Prove that focus changes, duplicate requests, unavailable Bibles, restart and loss of the target schedule cannot trigger live output or duplicate items on the target build. Any broader integration also requires approval to change the companion-only boundary.

## Bulletin extraction and review

- `app/services/bulletin.py` holds per-upload text coordinates, calendar validation and section boundaries. The first page is searched above the **Order of Service** heading in the same column. Text runs include split digits and raised ordinal suffixes. Pages in the raw response are separated by a form feed. The filename and system clock are never date sources. Other layouts can require manual review. There is no OCR.
- Preview returns `service_date` with ISO day, display text, time, confidence and evidence. A plausible fallback needs confirmation. A missing or invalid date blocks the browser build until edited and checked. A manual recheck sends `service_date_text` even when the title is unchecked. Numeric slash dates use day/month/year. The service label and deck name describe output files. The operator controls the projected event details.
- The preview includes the editable sermon title. Only prayer points and confessions start checked. Generation from raw text alone omits the title. An explicit `slides` list defines the requested selection. Optional `sections` contain editable `reading` slides and hymn words where present. The browser sends only selected items for recheck and generation. Hidden groups remain in browser memory. A `passage` continuation belongs to its prayer. Both new types use cloned text shapes from the confession style. No new template prototypes are required.
- Inline references remain in context. Combined prayer citations resolve individually against the local KJV. Lists use semicolons or commas between book names. A chapter without verses stays visible with a warning. Read the original before accepting missing references or expanding repeats.
- The browser sends `service_date` as YYYY-MM-DD and a separate `service_name` for generation. The server validates the day against any title slide, checks the dated folder for redirection, sanitises filenames and publishes without overwrite. Legacy API calls omitting the day retain the flat output directory. The browser confirmation step is a workflow control. Direct API callers must review the preview themselves.
- The date and section rules target selectable-text IPHC bulletins. Keep the private originals outside Git. To repeat the acceptance check from the repository root, run `py scripts\check_bulletins.py "path to 6 December.pdf" "path to 13 December.pdf"` using the two 2026 issues. It checks the actual layout, content boundaries, KJV lookup, warnings, separate services, editable text and staging cleanup inside a temporary directory. Synthetic cases run in pytest.

## Launch and shutdown checks

Desktop discovery uses the Windows Known Folder API. Shortcut creation uses IShellLinkW and IPersistFile with a staged file beside the destination. The shortcut targets pythonw with the installation as its working directory. Redirected output from the desktop and packaging commands uses UTF-8, including when the inherited Windows pipe uses CP1252.

The desktop and console share a Windows session mutex with the command-line updater. Duplicate desktop launch waits for the Sidekick readiness header. The console opens its browser only after its server has bound successfully. The stop command checks the tray window owner against the local PID file before requesting an idle stop. A stale PID never authorises process termination. The tray checks active writes, presentation transfers, background jobs and tool updates. Long-lived progress subscriptions do not block an idle exit. Windows shutdown and forced termination can still interrupt work.

Use direct media directories. A missing or redirected resource folder uses the corresponding local fallback. An existing unwritable folder is an error. FFprobe restricts input protocols to local files and pipes and ignores cover art when choosing a codec. Video transcodes pad odd dimensions to even values for 4:2:0 output.

Uploaded templates must be self-contained. The service rejects duplicate archive parts, external relationships, embedded documents and known active parts. Keep using trusted templates. These checks cannot establish that an arbitrary Office document is safe. The original IPHC file remains read-only.

## Runtime limits and trust

- Two direct download jobs and one batch can run at once. The registry retains up to 24 media jobs and three batches including active work. Each retains at most 64 media snapshots or three batch snapshots. Reconnect with Last-Event-ID. Snapshots contain current state, so older events may be skipped. Restart clears progress.
- Search and inspection have 45-second deadlines. Download has a 15-minute watchdog. FFprobe has 20 seconds and FFmpeg 10 minutes. An untrimmed H.264 stream can use video copy. Trimming or incompatible video uses libx264 and yuv420p. AAC can be copied without trimming or leveling. MP3 uses libmp3lame.
- Keep approved media sources, PDFs and templates under operator control. Rejecting malformed and private literal addresses does not isolate DNS resolution, remote redirects or external media helpers. Apply network restrictions at the PC boundary. HTTP Basic over a trusted private LAN provides pairing without transport encryption. Disable proxy-header trust. Run as an ordinary user.
- Uploads are limited to 25 MiB and PDFs to 50 pages. Template validation checks archive size and all five prototypes. Layout uses Tahoma width estimates and template XML. Warnings cannot guarantee projected fit. A custom template should preserve the default slide shapes and styles.
- A release manifest is an integrity check. It is not a signature. The updater verifies a clean source, stages replacement files and uses sibling directory renames. Power loss and persistent locks may require manual recovery.

## Developer verification

Run from the repository root. Install Playwright with Chromium in a separate developer environment. Set BOOTH_PYTHON to the absolute path of the project Python executable when using a separate test runner. CHROMIUM_PATH optionally selects an existing Chromium executable. Keep these tools out of the release environment.

```bat
.venv\Scripts\python.exe -m pytest -q -W error
bin\deno.exe check static\app.js static\scripture.js static\designer.js static\exports.js
bin\deno.exe lint static\app.js static\scripture.js static\designer.js static\exports.js
set "BOOTH_PYTHON=%CD%\.venv\Scripts\python.exe"
py scripts\check_booth.py
```

Run on a disposable account. The browser writes test data to the system clipboard, checks the exact LF input and accepts native CRLF on read-back. The browser run uses a disposable data directory, disables HTTP caching and blocks requests outside its temporary loopback server. It exercises dark and light themes, all four tabs, help, all three settings categories, enlarged lyrics, clipboard fallback, vault lookup, setlist retries, scripture preparation, live passage navigation, slide recovery, design presets, undo and redo, full-screen navigation offline deck generation, conflict cancellation, versioning, replacement, copying, downloads and history filtering. Media selection and trim checks use a local fixture. The test server sends normal and fallback completions through the progress endpoint without starting a provider download. A separate simultaneous-save check expects one HTTP 409 and allows only its corresponding console diagnostic. Check the [deployment guide](DEPLOYMENT_GUIDE.md) for the Windows hardware rehearsal. A green test run alone cannot confirm driver, network, antivirus or live EasyWorship behavior.
