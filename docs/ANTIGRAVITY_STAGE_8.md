# Stage 8 independent Windows review

### Follow-up after the independent audit · 26 December 2026

Use `stage-8-final-verification`, which includes the reviewed commit `a40e047`. Confirm its full SHA and matching green Windows run. Leave the earlier clean bundle intact. Use a fresh checkout and a new build destination. Keep the live installation closed only during a scheduled test window if the session lock requires it. Never bypass the lock.

1. Rebuild, verify and run the Windows smoke check against the new release. Capture the new manifest digest. Redirect the shortcut and upgrade output to logs and read them as UTF-8. Check exact spelling of `Mɛkra ɔ ŋ` and apostrophes.
2. In a disposable installation, verify a case-only replacement keeps one correct history record. Where the filesystem permits distinct Unicode names, save both `Office` and `Oﬃce` (using the ﬃ ligature) and check that each keeps its own theme and slide count after replacement and restart.
3. Verify the clean copy on a physical USB drive with another drive letter, rehearse the disposable update and rollback, then report the evidence before scheduling the church rehearsal. Keep the earlier release as a fallback. No merge or production upgrade is authorised by this brief.

The two private PDFs passed the source checks locally. Repeat them in Windows if the files are available there. Keep the files off GitHub.

### Original review brief · 21 December 2026

The original independent review used `stage-8-release-audit`, including the changes accumulated since `main`. Verify the exact commit you receive and record its SHA. Stage 7 ended at `8b77527`. The earlier Windows sign-off on `3977c29` predates the new workflows. The [quality log](build_roadmap_quality_gates.md) separates development evidence from checks still required.

**Decision requested** — report whether the branch is ready for a supervised church rehearsal. Leave the production installation, GitHub main and all live schedules unchanged. Use a separate review branch for fixes, with one regression test per confirmed defect. Do not merge or deploy during this review.

**Starting evidence** — [Windows CI on baebd7e](https://github.com/Dzinpa1/ew7-media-sidekick/actions/runs/50764382335) passed 303 tests with zero skips, Deno check and lint, the offline browser rehearsal and reference checks. Verify the current tip independently. Pay particular attention to downloads after a restart, real clipboard paste into EasyWorship, paired-device downloads, actual Windows media tools and the clean USB upgrade. The hosted tests use disposable data, fixture media and synthetic releases.

## Protect the booth

- Use a clean Windows 10 or 11 x64 test account or VM with an isolated working copy. Run automated tests away from real EasyWorship resource folders. Keep documents with private church information, credentials, media and test outputs out of Git and logs.
- Never inspect or modify EasyWorship's internal song database. Use blank-line clipboard formatting, watched media folders and the documented manual presentation and Scripture handoff. Keep EasyWorship in charge of projection and translation choice.
- Leave the original reference assets in place. Use synthetic church data and disposable output folders. Preserve every file under data, including SQLite companions, templates, scripture progress, design presets, export history, pending recovery records and previous presentations.
- Do not interrupt a live service or stop a real booth process. Isolate audience outputs. Use disposable files only for locks, interrupted publication, rollback and replacement tests.

## Reproduce the source checks

In a clean checkout, use Command Prompt with Python 3.12 x64. Supply the four trusted Windows media tools separately. Set PDF6 and PDF13 to the full private paths of the original 6 and 13 December 2026 IPHC bulletins. Keep Playwright in a separate test environment.

```bat
git status --short --branch
git rev-parse HEAD
git diff --check 8b77527 HEAD
git diff --exit-code 8b77527 HEAD -- data temp reference_v1_1
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m pytest -q -rs -W error
bin\deno.exe check static\app.js static\scripture.js static\designer.js static\exports.js
bin\deno.exe lint static\app.js static\scripture.js static\designer.js static\exports.js
.venv\Scripts\python.exe scripts\check_bulletins.py "%PDF6%" "%PDF13%"
set "BOOTH_PYTHON=%CD%\.venv\Scripts\python.exe"
py scripts\check_booth.py
git diff --exit-code HEAD -- reference_v1_1
```

Stop at failures and record the exact command, versions, output and reproduction steps. Check any Windows skips or simulated registry fallback explicitly. The browser fixture exercises the real progress endpoint with synthetic completed jobs. Also run an authorised real media test separately. Record the expected HTTP 409 in the isolated simultaneous-save test separately from ordinary console errors.

## Review the changed behavior

| Area | Evidence required |
| --- | --- |
| Startup | Try a cold boot, duplicate launch, occupied port, console launch and cancelled Windows sign-out. An unrelated local page must never open. Test the shortcut in a local and a OneDrive or redirected Desktop. Check Explorer restart, tray menu, sign-in startup, PID cleanup and graceful stop from the correct installation. |
| Shutdown | Try to exit while downloading, updating tools, saving lyrics, exporting a deck, transferring a presentation and running a batch. Confirm an idle exit works after completion or disconnect. A second installation must not stop the first. |
| Lyrics | Test ɛ, ɔ and ŋ in names and lyrics, apostrophes, cross-stanza search, several arrangements, slow storage, two simultaneous editors and clipboard fallback. Check that a blank line separates EasyWorship slides. Time a search in a representative synthetic vault. |
| Media | Check both watched folders, then remove one test destination. The other must still work. Check the local import warning in the individual and batch flows. Test MP3, trimmed video, odd dimensions, cover art, cancellation, interruption and cross-drive delivery. Confirm no partial visible files or leftover staging files. |
| Setlist | Check noisy WhatsApp text, duplicates, selection of a specific arrangement, offline-only mode, a changed song during preparation, stop after current item, reconnect and retry of unfinished items. |
| IPHC | Test both PDFs, editable dates, an ambiguous date, multiple same-day services and default prayer and confession decks. Confirm 20 references on 6 December, including all eight passages and 28 sermon verses for “ARE WE SAVED?”. Expect 15 occurrences and 14 unique references on 13 December. Section selection must not change scripture preparation. |
| Designer and exports | Check text editing in desktop PowerPoint, presets, images, overflow, global and individual styles, undo, redo and full-screen preview. Open each version after restart. Test Save As, cancellation, replacement while locked, recovery and download byte equality. Check invalid templates leave the original available. |
| Interface and LAN | Hard reload with Wi-Fi off, clear cache, test both themes, narrow split-screen, keyboard and phone widths. Require zero external requests and no unexpected errors. On a trusted isolated LAN, check pairing and denial of remote settings changes, replacement and desktop actions. |

## Release and hardware gates

1. Follow the [deployment guide](DEPLOYMENT_GUIDE.md) to build from a clean environment. Run `--verify` and `--smoke` on the trusted fresh build. Verify a USB copy again on a different drive letter. Record the version and manifest digest. Keep that release unlaunched.
2. Install a second copy on a writable path with spaces and Ghanaian characters. Test windowless launch, a local shortcut and console mode without system Python or Node on the target. Confirm the session lock prevents updating an active installation.
3. Record relative file names and SHA-256 digests for the disposable target's data and reference trees while stopped. Run the release updater against that target. Compare every digest **before starting the upgraded app**. Check backup retention. Rehearse a failed swap and rollback separately. A tampered file, root extra, linked entry or redirected target must stop verification or upgrade before replacement.
4. Keep physical checks separate. Use the [offline rehearsal sheet](EW7_REHEARSAL.html) with a disposable EasyWorship schedule. Verify actual watched-folder pickup, NIV and alternative translations, PowerPoint playback, projector line breaks, sound and a real paired phone. Record unavailable hardware checks as pending.

## Return the evidence

Provide a concise decision, exact commit and Windows versions, test totals including skips, command results, release manifest digest, before-and-after data comparisons and a list of remaining physical checks. For each defect include impact, reproduction steps, fix commit if any and the rerun result. Hold release for any data loss, incorrect projection content, wrong destination, unintended remote access, unexplained error or unverified upgrade safety.
