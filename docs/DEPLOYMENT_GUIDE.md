# EasyWorship 7 Media Sidekick — USB Deployment, Upgrade & Backup Guide

This guide covers packaging a self-contained portable Windows release on a development laptop, deploying it via USB to the church projection PC, keeping `/data/` safe during future updates, and troubleshooting common booth issues.

---

## 1. Building the Portable USB Bundle (Dev Laptop)

### Prerequisites
- Python 3.12 virtual environment set up (`.venv\Scripts\pip.exe install -r requirements.txt`).
- All 4 portable Windows binaries present and non-empty in `bin/`:
  - `bin\yt-dlp.exe`
  - `bin\deno.exe` (v2.3.0+)
  - `bin\ffmpeg.exe`
  - `bin\ffprobe.exe`
- Read-only default slide assets in `reference_v1_1/`:
  - `reference_v1_1\IPHC_Prayer_Points_6_Slides_New Template.pptx`
  - `reference_v1_1\kjv_bible.json`

### Build Command
```powershell
.venv\Scripts\python.exe scripts\package_portable.py
```

What this produces at **`dist\EW7-Sidekick\`**:
- `runtime\` — Standalone Windows Embeddable Python `3.12.10` + patched `python312._pth` + verified runtime `Lib\site-packages\` (cached download stored in `.build_cache\` for fast offline rebuilds).
- `app\`, `static\`, `bin\`, `reference_v1_1\` (read-only template + KJV Bible JSON).
- `start_sidekick.bat`, `update_sidekick.bat`, `README.md`, `README_CHURCH_BOOTH.md`, `VERSION.txt`, `docs\USER_GUIDE.md`, `docs\DEPLOYMENT_GUIDE.md`.
- Clean, empty `data\` and `temp\` directories.
- **Strictly excluded:** `.git\`, `.venv\`, `tests\`, `__pycache__\`, `.pytest_cache\`, and all dev `/data/` files (`vault.db*`, `config.json`, `dev_ew7\`, `exports\`, etc.).

> **Optional flags:**
> - `--embed-zip <path>` — Use a local `python-3.12.10-embed-amd64.zip` completely offline.
> - `--pip-install` — Install packages into `runtime\Lib\site-packages\` via `pip install --target` instead of staging from `.venv`.
> - `--output <dir>` — Build to a custom output folder.

---

## 2. First-Time Installation on the Church Projection PC

1. Copy **`dist\EW7-Sidekick`** from your dev laptop onto a USB flash drive.
2. Plug the USB drive into the church projection desktop (Windows 10/11, 64-bit).
3. Copy the entire `EW7-Sidekick` folder from the USB drive onto a local drive — recommended: **`C:\EW7-Sidekick\`** (or `D:\EW7-Sidekick\`).
   - *Avoid running directly off a slow USB stick during live services; local SSD/HDD makes FFmpeg processing significantly faster.*
4. Create a Desktop shortcut to **`C:\EW7-Sidekick\start_sidekick.bat`**.
5. Double-click `start_sidekick.bat`. No Python installation or admin installer is needed.
6. Verify the top header badges:
   - **`EW7 Ready` (Green)** without `DEV MODE` confirms EasyWorship 7's `Resources\Videos` and `Resources\Audio` folders were detected automatically.
   - If **`DEV MODE` (Yellow)** appears on the church PC, open **Settings**, paste your EasyWorship 7 profile's exact `Resources\Videos` and `Resources\Audio` paths (commonly under `C:\Users\Public\Documents\Softouch\EasyWorship\<Profile>\v7\Resources\...`), and click **Save Settings**.

---

## 3. Optional LAN Access (Tablet / Sound Booth Control)

1. Open **Settings** inside Sidekick.
2. Check **Allow LAN Access (`0.0.0.0`)** and click **Save Settings**.
3. Close the Sidekick terminal window and re-launch `start_sidekick.bat`.
4. If Windows Defender Firewall prompts on first LAN launch, allow access on **Private networks** only.
5. Find the projection PC's local IP address by running `ipconfig` in Command Prompt (look for `IPv4 Address`, e.g., `192.168.1.42`).
6. Open `http://192.168.1.42:8000` on any worship leader's tablet or phone connected to the same church Wi-Fi.

---

## 4. Safe Future Upgrades (Preserving `/data/`)

Never manually delete or overwrite the entire `C:\EW7-Sidekick` folder — that would wipe the church's saved lyrics vault and settings.

### Option A — One-Click USB Upgrader (Recommended on Church PC)
1. Close any running Sidekick terminal window on the church PC.
2. Plug in the USB drive containing the new `EW7-Sidekick` bundle.
3. Double-click **`update_sidekick.bat`** from the USB folder (or run `update_sidekick.bat "C:\EW7-Sidekick"` from Command Prompt).
4. The script automatically:
   - Backs up the existing code/runtime/binaries to **`C:\EW7-Sidekick_BACKUP`**.
   - Updates `app\`, `static\`, `bin\`, `runtime\`, `reference_v1_1\`, `docs\`, and root scripts/guides.
   - **Leaves `C:\EW7-Sidekick\data\` 100% untouched.**

### Option B — CLI Upgrade from Dev PC
```powershell
.venv\Scripts\python.exe scripts\package_portable.py --upgrade "C:\EW7-Sidekick"
```

### Rollback Procedure
If an upgrade ever misbehaves before service:
1. Close Sidekick.
2. Copy `app\`, `static\`, `bin\`, `runtime\`, `reference_v1_1\`, and `start_sidekick.bat` back from `C:\EW7-Sidekick_BACKUP` into `C:\EW7-Sidekick` (leaving `data\` untouched).
3. Launch `start_sidekick.bat`.

---

## 5. Backing Up & Restoring Church `/data/`

All church-specific persistent state lives inside a single folder: **`C:\EW7-Sidekick\data\`**:
- `vault.db` (+ `vault.db-wal` / `vault.db-shm` while open) — All saved Twi, Ga, Ewe, and English lyrics.
- `config.json` — EasyWorship folder paths & booth defaults.
- `slide_config.json` — Slide generator colors, font ranges, max chars, template choice.
- `corrections.txt` — Bulletin typo replacement rules.
- `bible_cache.json` — Cached offline KJV lookups.
- `templates\` — Custom `.pptx` slide templates.
- `exports\` — Exported `.txt` lyrics and generated `.pptx` decks.

**Monthly Backup Routine:**
1. Close Sidekick cleanly (so SQLite flushes `vault.db-wal` into `vault.db`).
2. Copy the entire `C:\EW7-Sidekick\data\` folder onto a backup USB stick or church cloud drive.
3. **To Restore:** Close Sidekick on the target PC, copy your saved `data\` folder into `C:\EW7-Sidekick\data\`, and restart `start_sidekick.bat`.

---

## 6. Troubleshooting

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| **Yellow `DEV MODE` badge on church PC** | EasyWorship uses a custom profile name instead of `Default`. | Open **Settings** → set exact `Resources\Videos` and `Resources\Audio` paths → **Save Settings**. |
| **YouTube downloads suddenly fail** | YouTube changed anti-bot extraction. | Open **Settings → Engine Maintenance → Update yt-dlp Engine** (requires internet; ensure no download is running). |
| **Port 8000 already in use (`WinError 10048`)** | Another Sidekick window is already running. | Close the existing Sidekick terminal window or check Task Manager for `python.exe`, then re-run `start_sidekick.bat`. |
| **Cannot save `.pptx` (HTTP 423)** | The generated `.pptx` is currently open/locked in PowerPoint or EasyWorship. | Close the file in PowerPoint/EasyWorship (or use a new Deck Base Name) and click **Generate `.pptx` Deck** again. |
| **Embeddable Python fails to start with missing DLL** | Missing Microsoft Visual C++ Redistributable on older Windows 10 image. | Install the official Microsoft VC++ 2015–2022 Redistributable (x64) once. |
| **Church Wi-Fi is down on Sunday** | Normal offline booth condition. | UI, Tab 1 Local Vault, and Tab 4 KJV Slide Generator all work 100% offline with zero errors. |
