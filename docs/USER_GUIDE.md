# Volunteer guide

Start on the projection PC by double-clicking the **EW7 Media Sidekick** Desktop icon (or `start_sidekick.bat`). Sidekick starts quietly in the Windows system tray (no Command Prompt stays open) and opens your browser automatically once ready. Double-clicking the icon while Sidekick is already running simply reopens the browser tab. Right-click the tray icon to reopen the app, toggle **Start with Windows**, open the `data` folder, view `data\sidekick.log`, or **Exit Sidekick**. Choose **Booth help** (question mark) for offline instructions. The current task appears first. Use the sun or moon to switch themes. The browser remembers your choice when local storage is available.

On a wide screen, use the left sidebar. On a smaller screen, the four tabs move to the top. The gear opens **Settings**.

- **Folders** shows the actual media destinations, the EasyWorship folders and where exports go.
- **Preferences** controls song and media defaults and access from phones.
- **Media tools** shows which tools are installed. Update the downloader only between services.

## Lyrics Rescue

1. Enter a title, artist or chorus and press Enter. **Search vault** works without a connection. It accepts common typing variations. **Browse vault** shows up to 200 recently saved songs. The number on the button counts the whole vault.
2. Check the selected song and artist. A single result can fill an empty editor. If there is no match, paste the lyrics or choose **Search online**. Online results can contain mistakes. Check every line.
3. Enter a meaningful title. Songs with the same normalized title and artist share a record. Use different artist or choir names to keep distinct versions. Without a title, Sidekick uses the first suitable lyric line.
4. Pick two or four lines per slide. Leave an empty line where a new slide must begin. Hide section labels removes lines like [Chorus]. Turn off cleaning to keep all capitals and trailing punctuation.
5. Tap a Ghanaian letter above the lyrics to insert it at the cursor. Leave **Simplify ɛ, ɔ, ŋ** off unless the display font lacks those letters. Simplification affects projection text. The vault keeps the original words.
6. Select a slide to enlarge it. Step through with the arrows and press Escape to return. The scenery stays in Sidekick. Compare the words with the worship leader’s version. Use **Copy for EasyWorship**, then paste in the EasyWorship song editor with Ctrl + V. Check the breaks and save there.

**Save to Vault** keeps the original words. **Copy** also attempts a save after clipboard success. If the save fails, the clipboard may still be ready. **Export .txt** saves to the vault and writes UTF-8 text under the configured data folder. Existing filenames receive a number. If an export fails, check the vault before repeating it.

| Key | Action |
| --- | --- |
| / outside a form field | Focus lyric search |
| Ctrl + Enter on Lyrics | Format and copy |
| Left, Right, Home, End on the tab bar or Up and Down on the sidebar | Move between workspaces |
| Escape | Close Settings, help or the enlarged preview |

## Video and audio

Open **Media destinations** before downloading. **Check folders** means a path is missing or unsuitable. The corresponding file will go to `data\dev_ew7\Videos` or `data\dev_ew7\Audio`. Correct the paths in Settings before relying on automatic pickup.

1. With internet available, paste a trusted public link or search YouTube. Inspect the title, channel and duration. Select the right result.
2. Choose 720p for quick preparation, 1080p for larger video or MP3 for audio. Available quality depends on the source. Enter optional trim times as minutes and seconds, for example `00:15` to `02:30`. End must follow start.
3. Leave audio leveling on for consistent volume. Audition the result at the desk before unmuting the auditorium.
4. Select **Download media** once. Wait for **File saved** and confirm the actual file plays in EasyWorship. If progress disconnects, check the destination before retrying.

Choose **Cancel download** to stop a download or conversion. Wait for **Download cancelled** before retrying. If the file has already reached the destination, Sidekick reports the saved file and leaves it there. Closing a tab only disconnects progress.

## WhatsApp setlist

Paste one service at a time. To practise, choose **Use example** in an empty workspace. Choose **Review setlist**. Parsing removes common chat headers, repeated entries and greetings. Compare the list with the original. Add missing entries and correct any titles, item types, URLs or trim times. Use up to 60 items per batch.

**Vault only** starts checked. Uncheck media links for offline use. For online preparation turn Vault only off and confirm the chosen titles and links can be sent to external services. Run the checked items once. Sidekick works through them in order. A failed row does not cancel the next.

Choose **Stop after current item** to finish the current entry and skip the remaining ones. Completed files stay available. A long video can take time to finish.

Check **Needs Review** manually in Lyrics Rescue. Ambiguous titles and fuzzy matches need an operator decision. Use a completed song’s copy or editor action. Uncheck successful rows before retrying others.

## IPHC slides

1. Use **Load Sample** in an empty workspace to learn the format. For a service use a selectable-text PDF or paste text with the headings below.
2. Choose **Original IPHC design** or upload a trusted .pptx based on it. A generic presentation may lack required slide styles.
3. Select **Preview slides**. Check the title, date, point order, KJV text and overflow warnings. If a reference changes, Sidekick clears its old verse. **Check edits** looks up the new verse. Verify missing passages manually.
4. Use **Build PowerPoint**. By default the title and prayer points go into one deck and confessions into another. Open the reported files in PowerPoint to inspect line breaks and contrast.

```text
SERMON OF THE WEEK
Title: A Grateful Heart

PRAYER POINTS FOR THE WEEK
1. Give thanks for the church. (Ps. 100:4)

CONFESSIONS FOR THE WEEK
We will give thanks together.
```

Save typography, template selection or correction rules before making detailed preview edits. A rule uses one line such as `Chur ch => Church`. Preview again after saving. Changes to the bulletin, template or saved rules invalidate the previous preview. Save work before reloading the browser.

## Using a phone

Ask the booth operator for the private LAN address and current sign-in (visible on the booth PC in **Settings → Preferences** and in the system tray menu under **Show LAN Login...**). Exports and downloads land on the booth PC. Copy uses your phone’s clipboard. Open the saved song on the PC to paste into EasyWorship. Only the booth PC can change general Settings or update yt-dlp.
