# EasyWorship 7 Media Sidekick

Prepare songs, media and IPHC service decks on a Windows 10 or 11 projection PC. One local Python process serves the interface at [127.0.0.1:8000](http://127.0.0.1:8000). Volunteers use a browser. The portable release includes its own Python runtime and media tools.

**Already have the USB release?** Start with [the booth card](README_CHURCH_BOOTH.md). Copy the complete `EW7-Sidekick` release folder to a writable local folder (e.g., `C:\EW7-Sidekick`), double-click `start_sidekick.bat` (or run `create_desktop_shortcut.bat` once for a dedicated Desktop icon), and manage Sidekick from the Windows system tray with no visible Command Prompt window. A GitHub source ZIP lacks the portable Python runtime and Windows media executables.

| Task | Available without Wi-Fi | Requires internet |
| --- | --- | --- |
| Lyrics Rescue | Search by title, artist or chorus. Compare conflicting edits, copy or export with blank lines between slides. | Explicit online search through LRCLIB and web fallback |
| Video & audio | Check destinations and tool status | Search, inspect, download, trim and level online media |
| Setlist prep | Review a WhatsApp message, choose saved arrangements and retry unfinished rows | Fetch missing titles or download checked links |
| IPHC slides | Prepare scriptures for EasyWorship with offline KJV previews, review hymns in Lyrics Rescue and build dated, editable decks | None |

## Weekly bulletins

In **IPHC Slides**, upload a selectable-text PDF or paste the bulletin. Check the service date against the line above **Order of Service**. The app keeps event dates separate. PowerPoint starts with prayer points and confessions. Add other sections as needed, review warnings and build the presentations. Dated exports stay inside the configured church data folder. See the [volunteer walkthrough](docs/USER_GUIDE.md#iphc-slides) for a second service or a missing date.

**Preparing only scriptures?** Choose **Prepare** after uploading the PDF, or **Find scriptures** for pasted text. The [scripture checklist](docs/USER_GUIDE.md#scripture-preparation) covers the full bulletin even when every PowerPoint section is off. Copy the reference to EasyWorship, choose an installed translation there and check the selection before adding it to the schedule.

**Designing slides?** After checking the slides, open [Slide designer](docs/USER_GUIDE.md#slide-designer) to preview the original IPHC layout, style the whole selection or adjust one slide and save a reusable preset. Under **Prepare → KJV PowerPoint** you can also save selected passages in a combined presentation or as separate files. These optional exports leave the EasyWorship checklist unchanged.

**Need a previous presentation?** Open **IPHC Slides → [Service history](docs/USER_GUIDE.md#service-history)** and search by date, theme, service or filename. Open a file or its folder on the Windows booth PC, save a named copy or download to this device. Choose **New version** on repeat builds to keep the previous files.

## Before a service

- Open **Settings → Folders** on the booth PC. **Check folders** means some media may save outside EasyWorship. Confirm both paths under **Video & Audio → Media destinations**.
- Rehearse with the WAN disconnected. Search a saved song, paste it into a test song, check Twi characters and open a generated deck.
- Keep a backup of the entire `data` folder taken after the server stops. Upgrade only from a clean release.

Sidekick has no access requirement for EasyWorship's internal song database. Integration uses clipboard text and the active profile's watched media folders. Keep originals in `reference_v1_1` unchanged. Use only material the church has permission to project.

On a wide display, switch workspaces from the left sidebar. Smaller displays use a tab bar at the top. **Booth help** opens offline instructions for the current workspace. Switch between light and dark with the sun or moon.

## Guides

- [Volunteer workflows and shortcuts](docs/USER_GUIDE.md)
- [USB build, installation, update, recovery and troubleshooting](docs/DEPLOYMENT_GUIDE.md)
- [EasyWorship handoff decision](docs/TECHNICAL_REFERENCE.md#easyworship-7-handoff) and [offline Windows rehearsal](docs/EW7_REHEARSAL.html). Open the saved HTML file in a browser.
- [Architecture, API contracts and QA](docs/TECHNICAL_REFERENCE.md)

## Develop from source

Use 64-bit Windows Python 3.12 and a fresh virtual environment. From the repository root in Command Prompt run

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q -W error
start_sidekick.bat
```

Need console output for debugging? Run `start_sidekick_console.bat`. To stop a running tray instance cleanly from the command line, run `stop_sidekick.bat`.

Supply trusted Windows builds of `yt-dlp.exe`, `deno.exe`, `ffmpeg.exe` and `ffprobe.exe` under `bin` for media and packaging. The vault and slides work without them. Check JavaScript with `bin\deno.exe check static\app.js static\scripture.js static\designer.js static\exports.js`. No Node build or external UI assets are required. Run one server per installation.

Before switching booth versions, complete the [Windows rehearsal and recovery checks](docs/DEPLOYMENT_GUIDE.md). The source tree also includes the Stage 8 independent review brief in `docs/ANTIGRAVITY_STAGE_8.md` and the evidence log in `docs/build_roadmap_quality_gates.md`. A previous Windows rehearsal covers only the commit tested.
