# EasyWorship 7 Media Sidekick — Church Booth Quick-Start Guide

**Zero-install, offline-ready companion for EasyWorship 7.** Sidekick never touches EasyWorship's internal `Songs.db` — it drops clean H.264/AAC videos and MP3 audio directly into EasyWorship's watched folders and prepares blank-line (`\n\n`) lyrics and `.pptx` decks for instant projection.

---

## 1. First-Time Setup from USB (2 Minutes)
1. Copy the entire `EW7-Sidekick` folder from the USB drive onto the projection PC's local drive — recommended: **`C:\EW7-Sidekick\`** (or `D:\EW7-Sidekick\`).
   - *Tip: Running from a local drive is much faster than running directly off a USB stick during FFmpeg video processing.*
2. Right-click `start_sidekick.bat` → **Send to → Desktop (create shortcut)** for quick Sunday access.
3. No Python installation or external internet libraries are required — everything is bundled inside `runtime\` and `bin\`.

## 2. Launching & Checking Header Health Badges
1. Double-click **`start_sidekick.bat`**. A small terminal window opens and your browser opens automatically to **`http://127.0.0.1:8000`**.
2. Check the top-right status badges before service starts:
   - **Green `EW7 Ready`**: EasyWorship's `Resources\Videos` and `Resources\Audio` folders are connected and writable.
   - **Yellow `DEV MODE`**: EasyWorship's default folder paths were not found on this PC, so Sidekick safely routes downloads into `.\data\dev_ew7\`. Click **Settings** to point to your EasyWorship profile's `Resources\Videos` and `Resources\Audio` folders if needed.
   - **Green `yt-dlp <version>`, `FFmpeg`, `Deno`**: All portable media tools in `bin\` are ready.
   - Use the top-right **Light / Dark** toggle anytime to match booth lighting.

## 3. Sunday Booth Workflow (4 Tabs)
1. **Tab 1 — Lyrics Rescue:** Search saved songs offline first (`Local Vault`), then LRCLIB & web fallback. Edit or paste Ghanaian choruses (`ɛ`, `ɔ`, `ŋ`), toggle `ASCII Fallback` only if your EW7 font lacks Unicode glyphs, and click **Copy for EasyWorship** (auto-saves to `/data/vault.db` so the team never scrambles twice) then paste (`Ctrl+V`) into EasyWorship's Song Editor. If no lyrics exist, click **Grab Lyric Video Instead**.
2. **Tab 2 — Video & Audio Drop:** Paste a video URL or type a YouTube search query. Keep **720p Live Rescue (MP4)** for fast Sunday drops (forced H.264 + AAC + `loudnorm` audio leveling) or choose **1080p Prep** / **Audio Only (MP3)**. Finished files appear automatically inside EasyWorship's Media library.
3. **Tab 3 — Setlist Prep:** Paste Saturday night's raw WhatsApp setlist → click **Parse Setlist** → review/edit the confirmation checklist → click **Run Prep Batch**. Songs export to `/data/exports/` and save to your Vault; videos/MP3s drop straight into EasyWorship.
4. **Tab 4 — IPHC Slides:** Upload the weekly bulletin PDF (or paste order-of-service text), click **Preview Slides & Check Warnings** to verify offline KJV verses and typo rules (`/data/corrections.txt`), then click **Generate `.pptx` Deck** into `/data/exports/`.

## 4. Offline Sunday Reliability
- The entire interface, Local Lyrics Vault (`/data/vault.db`), and KJV Slide Generator work **100% offline** with zero internet connection.
- Only online lyric searches (LRCLIB/Web), YouTube downloads, and `yt-dlp` self-updates require internet.
- If YouTube changes break downloads, open **Settings → Engine Maintenance → Update yt-dlp Engine** (1 click, no Command Prompt needed).

## 5. Optional Tablet / Phone Access on Church Wi-Fi
- Open **Settings**, enable **Allow LAN Access (0.0.0.0)**, click **Save Settings**, and restart `start_sidekick.bat`.
- Worship leaders or sound operators on the same church Wi-Fi can open `http://<PROJECTION-PC-IP>:8000` (find the PC IP with `ipconfig` in Command Prompt).

## 6. Safe Future Updates (Never Lose Your Church Data!)
All church data lives strictly inside **`\data\`** (`vault.db`, `config.json`, `slide_config.json`, `corrections.txt`, `exports\`, `templates\`).
1. Close any running Sidekick window.
2. Plug in the updated USB drive and run **`update_sidekick.bat`** from the USB folder (e.g., enter `C:\EW7-Sidekick`).
3. The upgrader automatically creates a backup at **`C:\EW7-Sidekick_BACKUP`**, refreshes `app\`, `static\`, `bin\`, `runtime\`, and default templates, and **leaves your `\data\` folder 100% untouched**.
