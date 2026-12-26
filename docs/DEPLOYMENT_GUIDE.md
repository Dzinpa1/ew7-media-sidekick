# USB deployment and recovery

## Prepare a release on the Windows development PC

Use a clean 64-bit Python 3.12 virtual environment built from the pinned requirements in the source repository. Keep unrelated tools and credentials out of this environment. The packager copies its site-packages by default. The target is 64-bit Windows 10 or 11. No Python or Node installation is needed on the projection PC.

1. Run the source setup and tests in the [README](../README.md). Put trusted Windows builds of yt-dlp, Deno, FFmpeg and FFprobe in `bin`. Verify provenance and redistribution terms for binaries, templates and Bible data before distribution.
2. Run the following from the repository root. The default build fetches the official Python 3.12.10 embeddable amd64 archive once into `.build_cache`. For an offline build supply an independently verified local archive using `--embed-zip "D:\Packages\python-3.12.10-embed-amd64.zip"`.
3. Copy the entire resulting folder to USB. Run the verification command against the USB path. Keep that copy **unlaunched**. Rehearse with a second copy.

```bat
.venv\Scripts\python.exe scripts\package_portable.py
.venv\Scripts\python.exe scripts\package_portable.py --verify "dist\EW7-Sidekick" --smoke
.venv\Scripts\python.exe scripts\package_portable.py --verify "E:\EW7-Sidekick"
```

Use `--verify` alone for a file check. The additional `--smoke` flag runs code from the release. Use it only with a trusted Windows build. It imports the application with the embedded Python, checks SQLite in memory, runs all four tools with version arguments and checks the clean bundle again. A missing DLL, incompatible Python module or tool launch failure blocks release. A successful smoke check still requires a playback rehearsal.

On Windows, verify that shortcut creation works with the actual account and installation paths. Open redirected command output as UTF-8. Check a path containing `ɛ`, `ɔ`, `ŋ` and an apostrophe in a disposable copy. Confirm that the shortcut launches the intended installation.

Use a dedicated release directory. Verification rejects unexpected root entries, linked files, redirected folders and missing runtime packages. If a previous bundle fails the stricter checks, build into a new empty folder. Keep the old release and church files intact.

A clean release includes a portable Python runtime (`python.exe` + `pythonw.exe`), four executables (`yt-dlp.exe`, `deno.exe`, `ffmpeg.exe`, `ffprobe.exe`), application, local UI + `sidekick.ico`, two reference assets, the guides, desktop launchers (`start_sidekick.bat`, `create_desktop_shortcut.bat`, `stop_sidekick.bat`, `start_sidekick_console.bat`), updater, `VERSION.txt`, and `SHA256SUMS`. Data and temp must be empty. The manifest detects accidental changes and transfer errors. It cannot authenticate the publisher. Use trusted media. A bundle from a previous format may lack a manifest. Choose a new output folder instead of building over it.

## Install and rehearse

1. Copy the complete clean folder to a writable local path, for example `C:\Church Media\EW7-Sidekick`. Avoid shared, synced and read-only folders. Use a short path to leave space for generated filenames.
2. Run `create_desktop_shortcut.bat` once to place a dedicated **EW7 Media Sidekick** icon on the Desktop, then launch it (or run `start_sidekick.bat`) as the ordinary booth user. Sidekick starts silently in the Windows system tray (no visible Command Prompt) and opens [the local page](http://127.0.0.1:8000) automatically once the local server is ready. Optionally right-click the tray icon and enable **Start with Windows** so Sidekick starts quietly in the tray when Windows boots. Use `start_sidekick_console.bat` only if you want a live diagnostic console window.
3. Find the active EasyWorship profile’s Resources directory. In **Settings → Folders** enter its existing subfolders ending in `Resources\Videos` and `Resources\Audio`. Check both active paths. Open **Media tools** to check tool status. Keep exports at `./data/exports` or another dedicated relative folder inside data.
4. With internet available, prepare a short permitted video and MP3. Check playback and sound in EasyWorship. Disconnect internet, hard reload with Ctrl + Shift + R and confirm search, Twi paste, setlist and PowerPoint generation. Verify the actual projected output.
5. Check a trimmed clip against the expected start, length and volume. Repeat with **Use full track**. With the internet disconnected, review a setlist with a media link and two similar song titles. Confirm the link stays paused, choose the correct saved arrangement and verify the exported words.
6. Use the current bulletin. Confirm the service date and all scripture text with the service leader. Test a morning and evening build in the same date folder. Include a hymn and announcement. Confirm the titles, KJV continuation slides and service names. In PowerPoint, check every deck for clipping, line breaks and font substitutions on the projection PC. Repeat the hymn handoff on a phone if LAN access is enabled.
7. Open the saved [Windows rehearsal sheet](EW7_REHEARSAL.html) locally with Wi-Fi off. Use a test copy with its own empty data folder and a disposable EasyWorship schedule. Isolate the audience outputs before testing. Check search, translation, cancellation, repeat handling and PowerPoint playback. Save the results before closing the sheet. Leave existing bulletin progress alone. Confirm the final display separately in a supervised rehearsal.
8. Rehearse the designer on the projection PC. Try an image and transparent logo, change one slide, then compare full-screen preview with the editable file in Windows PowerPoint. Verify the font is installed. Check long verses, text contrast, logo clearance, Twi characters, line wrapping and both KJV export modes. Restart and reuse a preset. Confirm the original IPHC template still works.
9. In a disposable installation, open **Service history** and filter by date and theme. Test **Open PowerPoint** and **Open folder** with a path containing spaces and Twi characters. Verify a download on an authorised device and use **Save As** to keep a separate named copy. Rebuild and cancel, then create a numbered version. Check that the previous decks are unchanged. Test **Replace** on a closed, disposable file only. Reopen after restarting Sidekick.
10. Keep the working installation and a separate backup through the next rehearsal. Do not switch releases during a service.

## Optional phone and tablet access

Enable phone access in **Settings → Preferences** on the booth PC only on a trusted isolated private network. Exit Sidekick from the system tray and start it again. Allow the firewall exception on the private network only. View the booth PC's LAN URL and current session login (`booth` + temporary password) on the booth PC inside **Settings → Preferences** or via the tray menu **Show LAN Login...**. It changes on restart. The browser may cache an old login. Close the private browsing session or sign in again.

HTTP is unencrypted. Paired operators can read and save songs, change shared scripture checklists and slide defaults, trigger jobs and search, download and copy presentations. Keep the export folder dedicated to material these operators may access. Only the booth PC may replace files or launch desktop programs. Keep credentials and the console private. Never expose the port to the internet or public Wi-Fi. Disable LAN and restart when finished.

## Back up, upgrade and recover

Wait for downloads and batches to finish. Right-click the Sidekick icon in the Windows system tray and choose **Exit Sidekick** (or run `stop_sidekick.bat`) and wait for it to exit cleanly. If the stop command cannot confirm shutdown, check the tray and wait for active work to finish. The stop command never forces a process to exit using a saved process number. Confirm the tray icon has disappeared before copying files.

Back up **all** of `data` to a separate secure device, including any vault journal, WAL and SHM files, custom templates, exports, the matching `data\export_history` folder, presets and uploaded images in `data\slide_designs`, and saved scripture checklists in `data\scripture_prep`. Verify the copy. If a checklist cannot be read, preserve the damaged file, stop the server and restore the matching file from a known good backup. Reopen the same bulletin and verify the marks against the current schedule. An application backup covers code only.

From the clean USB release run `update_sidekick.bat` and enter the existing installation path. Alternatively use one of the following commands on a trusted Windows PC with the target accessible locally.

```bat
"E:\EW7-Sidekick\update_sidekick.bat" "C:\Church Media\EW7-Sidekick"
.venv\Scripts\python.exe scripts\package_portable.py --source-bundle "E:\EW7-Sidekick" --upgrade "C:\Church Media\EW7-Sidekick"
```

The Windows updater acquires the same session lock as the desktop and console before staging. Exit all Sidekick windows and tray instances first. Run the stop script from the installation that is actually running. The updater stages and verifies files beside the installation before replacing code. Allow space for the new release and the previous version. Existing reference files must match the release and stay in place. Missing or differing files inside an existing reference folder require a fresh installation alongside the old one. The updater leaves data untouched and prints the sibling backup path. Previous backups are retained.

**Rollback** after a completed upgrade by stopping Sidekick and restoring the previous code folders (app, static, bin, runtime, docs) and top-level files from the indicated backup. Keep the unchanged reference folder and current data in place. Restore code folders as complete units. Rehearse again. If rollback reports a failure, keep both directories and use your last known working installation. For a data restore, stop Sidekick and restore one complete matching backup to an empty data folder. Never mix vault files from different dates.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| Desktop shortcut missing or outdated | Run `create_desktop_shortcut.bat` from the current installation as the booth user. Windows supplies the Desktop location, including OneDrive or a redirected folder. If it is unavailable, use `start_sidekick.bat` directly and retry when the folder is writable. Keep OneDrive settings unchanged. Recreate the shortcut after moving the installation or changing drives. |
| Browser cannot connect | Check the system tray icon, `data\sidekick.log`, or run `start_sidekick_console.bat` to inspect startup errors or port 8000 conflicts. |
| Check folders or missing media | Verify both folder names and write permissions. Select direct local media paths without junctions. Inspect the displayed fallback paths. Files already saved there stay there. |
| Media update could not restore the previous version | Stop Sidekick. Preserve the named recovery copy in the bin folder. Restore the media tool from a verified release or the known working backup, then confirm its version in Settings before the next download. |
| Media tools missing | Check the four executables and any antivirus quarantine. Restore from a trusted release. |
| Online search or download fails | Confirm internet access and a public link. Between services try **Settings → Media tools → Update downloader** when idle. HTTP 409 means another job or update is running. |
| Presentation missing | Clear history filters, refresh and check the configured export folder. Keep the original files on the booth PC. Earlier presentations may be searchable only by filename. |
| Desktop buttons unavailable | Use the local Sidekick page on Windows. If PowerPoint fails to start, open the file from its folder and check desktop Office registration. |
| Interrupted build or recovery warning | Close open decks. Restart Sidekick and check history before rebuilding. Keep the entire data folder, including the matching catalog, recovery record and backups. If the warning persists, stop the app and preserve a copy before restoring a known-good backup. Never delete a pending recovery record by hand. |
| Vault unavailable or export fails | Check free space and local write permissions. Close duplicate instances and open decks. Preserve the entire data folder before recovery. |
| Missing KJV text or blank PDF | Check the reference and verse range. Paste text from scanned documents manually. Select the default template if a custom one fails. |
| USB verification fails | Recopy the untouched release. A launch can populate data and generate caches. Never clear a working installation to pass verification. |
