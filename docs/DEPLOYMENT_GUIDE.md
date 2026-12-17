# USB deployment and recovery

## Prepare a release on the Windows development PC

Use a clean 64-bit Python 3.12 virtual environment built from the pinned requirements in the source repository. Keep unrelated tools and credentials out of this environment. The packager copies its site-packages by default. The target is 64-bit Windows 10 or 11. No Python or Node installation is needed on the projection PC.

1. Run the source setup and tests in the [README](../README.md). Put trusted Windows builds of yt-dlp, Deno, FFmpeg and FFprobe in `bin`. Verify provenance and redistribution terms for binaries, templates and Bible data before distribution.
2. Run the following from the repository root. The default build fetches the official Python 3.12.10 embeddable amd64 archive once into `.build_cache`. For an offline build supply an independently verified local archive using `--embed-zip "D:\Packages\python-3.12.10-embed-amd64.zip"`.
3. Copy the entire resulting folder to USB. Run the verification command against the USB path. Keep that copy **unlaunched**. Rehearse with a second copy.

```bat
.venv\Scripts\python.exe scripts\package_portable.py
.venv\Scripts\python.exe scripts\package_portable.py --verify "dist\EW7-Sidekick"
.venv\Scripts\python.exe scripts\package_portable.py --verify "E:\EW7-Sidekick"
```

A clean release includes a runtime, four executables, application, local UI, two reference assets, the guides, launchers, updater, VERSION.txt and SHA256SUMS. Data and temp must be empty. The manifest detects accidental changes and transfer errors. It cannot authenticate the publisher. Use trusted media. A bundle from a previous format may lack a manifest. Choose a new output folder instead of building over it.

## Install and rehearse

1. Copy the complete clean folder to a writable local path, for example `C:\Church Media\EW7-Sidekick`. Avoid shared, synced and read-only folders. Use a short path to leave space for generated filenames.
2. Run `start_sidekick.bat` as the ordinary booth user. Leave the console open. Browse to [the local page](http://127.0.0.1:8000).
3. Find the active EasyWorship profile’s Resources directory. In Settings enter its existing subfolders ending in `Resources\Videos` and `Resources\Audio`. Check both active paths and tool status. Keep exports at `./data/exports` or another dedicated relative folder inside data.
4. With internet available, prepare a short permitted video and MP3. Check playback and sound in EasyWorship. Disconnect internet, hard reload with Ctrl + Shift + R and confirm search, Twi paste, setlist and PowerPoint generation. Verify the actual projected output.
5. Keep the working installation and a separate backup through the next rehearsal. Do not switch releases during a service.

## Optional phone and tablet access

Enable LAN in Settings on the booth PC only on a trusted isolated private network. Stop and restart the server. Allow the firewall exception on the private network only. Use the PC’s private IPv4 address from `ipconfig` with port 8000 on the phone, for example `http://192.168.1.20:8000`. Sign in as `booth` with the password printed in the console. It changes on restart. The browser may cache an old login. Close the private browsing session or sign in again.

HTTP is unencrypted. Paired operators can read and save songs, change slide defaults and trigger jobs. Keep credentials and the console private. Never expose the port to the internet or public Wi-Fi. Disable LAN and restart when finished.

## Back up, upgrade and recover

Wait for downloads and batches to finish. Press Ctrl + C in the console and wait for the process to exit. Back up **all** of `data` to a separate secure device, including any vault journal, WAL and SHM files, custom templates and exports. Verify the copy. An application backup covers code only.

From the clean USB release run `update_sidekick.bat` and enter the existing installation path. Alternatively use one of the following commands on a trusted Windows PC with the target accessible locally.

```bat
"E:\EW7-Sidekick\update_sidekick.bat" "C:\Church Media\EW7-Sidekick"
.venv\Scripts\python.exe scripts\package_portable.py --source-bundle "E:\EW7-Sidekick" --upgrade "C:\Church Media\EW7-Sidekick"
```

The updater stages and verifies files beside the installation before replacing code. Allow space for the new release and the previous version. Existing reference files must match the release and stay in place. Missing or differing files inside an existing reference folder require a fresh installation alongside the old one. The updater leaves data untouched and prints the sibling backup path. Previous backups are retained.

**Rollback** after a completed upgrade by stopping Sidekick and restoring the previous code folders (app, static, bin, runtime, docs) and top-level files from the indicated backup. Keep the unchanged reference folder and current data in place. Restore code folders as complete units. Rehearse again. If rollback reports a failure, keep both directories and use your last known working installation. For a data restore, stop Sidekick and restore one complete matching backup to an empty data folder. Never mix vault files from different dates.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| Browser cannot connect | Check the console for an existing server, missing runtime or port 8000 conflict. Open the local address after startup. |
| DEV MODE or missing media | Verify both folder names and write permissions. Inspect the displayed fallback paths. Files already saved there stay there. |
| Media tools missing | Check the four executables and any antivirus quarantine. Restore from a trusted release. |
| Online search or download fails | Confirm internet access and a public link. Between services try Settings → Update yt-dlp Engine when idle. HTTP 409 means another job or update is running. |
| Vault unavailable or export fails | Check free space and local write permissions. Close duplicate instances and open decks. Preserve the entire data folder before recovery. |
| Missing KJV text or blank PDF | Check the reference and verse range. Paste text from scanned documents manually. Select the default template if a custom one fails. |
| USB verification fails | Recopy the untouched release. A launch can populate data and generate caches. Never clear a working installation to pass verification. |
