# EasyWorship 7 Media Sidekick — Volunteer User Guide

This guide walks media booth volunteers through everyday Saturday prep and live Sunday service workflows across all 4 tabs.

---

## Getting Started & Understanding the Top Bar

1. Double-click **`start_sidekick.bat`** inside `C:\EW7-Sidekick\` (or use your Desktop shortcut).
2. Your browser opens automatically to **`http://127.0.0.1:8000`**.
3. Check the status badges in the top-right header:
   - **`EW7 Ready` (Green):** EasyWorship's `Resources\Videos` and `Resources\Audio` folders are connected and writable.
   - **`DEV MODE` (Yellow):** EasyWorship's configured folders were not found on this PC, so downloads safely go to `.\data\dev_ew7\`. On the church PC, open **Settings** to confirm your EasyWorship profile's `Resources\Videos` and `Resources\Audio` paths.
   - **`Folder Error` (Red):** The active output folder cannot be written to. Check folder permissions or path spelling in **Settings**.
   - **`yt-dlp <version>`, `FFmpeg`, `Deno` (Green):** All portable media binaries inside `/bin` are detected.
   - **Light / Dark Button:** Switch between low-glare Dark Booth mode (default) and bright Light mode for daytime prep. Your choice is remembered automatically.

---

## Tab 1 — Smart Lyrics Rescue & Offline Vault

Use Tab 1 whenever a worship leader calls a song live or you want to clean lyrics for EasyWorship 7.

### Finding Lyrics
1. Type a **song title**, **artist**, or even a **chorus line** (English, Twi, Ga, or Ewe) and click **Search Lyrics**.
2. Sidekick searches in this exact order:
   1. **Local Vault (`Local Vault` green badge):** Instant offline hits from `/data/vault.db`. Spelling variations and Ghanaian diacritics match automatically (e.g., searching `Mekra` finds `Mɛkra Nyi Awurade Ayɛ`).
   2. **LRCLIB (`LRCLIB` blue badge):** Fast online lyrics lookup for international worship and mainstream gospel.
   3. **Web Fallback (`Web` amber badge):** Runs automatically if LRCLIB has no matches.
3. Click **Browse Vault (N)** anytime to view all songs stored offline on the booth PC.

### Cleaning & Pasting Into EasyWorship 7
1. Click any search result — or click **New / Clear** and type/paste a local Ghanaian chorus directly into the **Raw Lyrics Editor** on the left.
2. Adjust the **Projection Hygiene** controls above the editor (live slide cards update automatically on the right):
   - **Strip `[Headers]` (ON):** Removes `[Verse 1]`, `[Chorus]`, `[Bridge]`, etc., while keeping stanza breaks clean.
   - **Slide Grouping (`2 lines` / `4 lines`):** Controls how many lines appear on each EasyWorship slide separated by blank lines (`\n\n`).
   - **Clean Caps & Punctuation (ON):** Converts shouting `ALL CAPS` lines to readable sentence case (preserving worship & Ghanaian proper nouns like `God`, `Lord`, `Jesus`, `Onyame`, `Nyankopɔn`, `Yesu`, `Kristo`, `Awurade`, `Hallelujah`, `Amen`) and trims trailing commas/periods.
   - **ASCII Fallback (`ɛ→e, ɔ→o, ŋ→n`):** Leave **OFF** to keep authentic Ghanaian UTF-8 characters. Turn **ON** only if your EasyWorship font shows missing-character boxes.
3. Click **Copy for EasyWorship**:
   - Copies the exact `\n\n` slide-formatted text to the clipboard (works on `127.0.0.1` and over church LAN HTTP).
   - Automatically saves the song into `/data/vault.db` so the booth never has to search for it again.
   - Switch to EasyWorship 7 → New Song → press **`Ctrl+V`**.
4. Optional buttons:
   - **Export `.txt`:** Saves a clean `.txt` file into `/data/exports/` and updates the Vault.
   - **Save to Vault:** Saves your edits without copying.

### Emergency Bridge ("Grab Lyric Video Instead")
If a search returns **0 results**, Sidekick displays a yellow **"Grab Lyric Video Instead"** button. Clicking it jumps straight to **Tab 2**, fills `<song> lyric video`, and starts a YouTube search immediately.

---

## Tab 2 — Video & Audio Dropper

Use Tab 2 to drop lyric videos, sermon bumpers, announcements, or MP3 backing tracks straight into EasyWorship 7 without leaving the browser.

1. **Dual Input Box:**
   - **Paste a direct link** (YouTube, etc.) → mode switches automatically to **`URL Mode • Direct media inspect`**. Click **Inspect URL**.
   - **Type a search query** (e.g., `Way Maker Sinach lyric video`) → mode stays **`Search Mode • Top 5 YouTube results`**. Click **Search YouTube** to see thumbnails, channels, and durations.
2. **Choose Output Settings:**
   - **720p Live Rescue (MP4)** *(Default)*: Fast download for Sunday rescues, guaranteed H.264 + AAC so EasyWorship never shows a black screen.
   - **1080p Prep (MP4):** Higher resolution H.264 + AAC for Saturday rehearsal prep.
   - **Audio Only (MP3):** Drops a clean `.mp3` directly into EasyWorship's `Resources\Audio` folder.
   - **Trim Start / End (Optional):** Enter `MM:SS` or `HH:MM:SS` (e.g., `00:15` to `04:30`) to clip intros/outros before dropping.
   - **Level Audio (`loudnorm`):** Keep checked to normalize volume and prevent sudden auditorium spikes.
3. Click **Drop** (on a search card) or **Drop to EasyWorship** (on the inspected card).
4. Watch the live progress bar (`Searching` → `Downloading` → `Optimizing for EW7` → **`Ready in EasyWorship!`**).
   - Files are processed inside `/temp` and moved atomically into EasyWorship only when 100% finished.
   - Existing files are never overwritten — duplicates are saved safely as `Title (2).mp4`.

---

## Tab 3 — WhatsApp Setlist Batch Prep

Use Tab 3 on Saturday night when the worship leader sends the Sunday setlist in WhatsApp.

1. Copy the raw WhatsApp message (timestamps, sender names, emojis, song titles, and YouTube links — no manual cleanup needed).
2. Paste it into **1. Paste Raw WhatsApp Message** and click **Parse Setlist**.
   - Parsing is **100% offline** — nothing downloads yet.
3. Review **2. Confirmation Checklist**:
   - Uncheck any item you don't need, edit titles/URLs inline, or click `×` to delete stray lines.
   - Songs show **`In Local Vault`** (green) or **`Will Fetch Online`** (blue).
   - Switch any row between `Song (Lyrics)`, `Video 720p (MP4)`, `Video 1080p (MP4)`, or `Audio Only (MP3)`, and add optional Start/End trim times on media rows.
4. Click **Run Prep Batch**:
   - Checked items run **one by one** to keep the booth PC responsive.
   - If one song misses or a video link is dead, Sidekick flags that row (`Needs Review` or `Failed`) and **continues processing the rest of the setlist**.
5. After the batch finishes:
   - Completed songs offer 1-click **Open in Lyrics Editor** (Tab 1) and **Copy for EasyWorship**.
   - Missed songs (`Needs Review`) offer 1-click **Grab Lyric Video** (Tab 2).

---

## Tab 4 — IPHC Order-of-Service Slide Generator

Use Tab 4 to convert the weekly bulletin PDF (or pasted prayer points & confessions) into styled `.pptx` decks ready for EasyWorship 7.

1. **Load Content:**
   - Click **Upload Bulletin PDF** to extract Sermon Title, Prayer Points + Bible references, and Confessions automatically; **OR**
   - Paste or edit text directly in the **Order-of-Service** box (click **Load Sample** to see the expected format).
2. Confirm the **Deck Base Name** and **PowerPoint Template (`.pptx`)** (defaults to `IPHC_Prayer_Points_6_Slides_New Template.pptx`; click **Upload `.pptx`** to add custom templates to `/data/templates/`).
3. Click **Preview Slides & Check Warnings**:
   - Offline KJV scripture verses are automatically resolved from `kjv_bible.json` (no internet needed).
   - Check the **Pre-Build Warnings** banner for missing verses, unmatched `corrections.txt` rules, blank slides, or text overflow.
   - Fix any typo, scripture reference, or verse text directly inside the **Slide-by-Slide Preview Cards**, then click **Re-Check Edits**.
4. Click **Generate `.pptx` Deck**:
   - Outputs `<Name>_Prayer_Points.pptx` and `<Name>_Confessions.pptx` (or one combined deck if Split Decks is unchecked) into `/data/exports/`.
5. Expand **3. Slide Rules, Typography & `corrections.txt`** anytime to tune max characters per confession slide, colors, font size bounds (`/data/slide_config.json`), or persistent bulletin typo rules (`wrong text => right text` in `/data/corrections.txt`).

---

## Settings & 1-Click `yt-dlp` Maintenance

Click **Settings** in the top bar to:
- Update EasyWorship 7 `Videos` and `Audio` folder paths.
- Set default slide grouping (`2` or `4` lines), default video preset (`720p` / `1080p` / `mp3`), `loudnorm`, `ASCII Fallback`, and `Allow LAN Access (0.0.0.0)`.
- Click **Update yt-dlp Engine** whenever YouTube changes break video downloads. Sidekick safely blocks updates if a download or setlist batch is currently active, runs `./bin/yt-dlp.exe -U`, and refreshes the header version badge automatically.
