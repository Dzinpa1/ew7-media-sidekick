# Volunteer guide

Start on the projection PC by double-clicking the **EW7 Media Sidekick** Desktop icon (or `start_sidekick.bat`). Sidekick starts quietly in the Windows system tray (no Command Prompt stays open) and opens your browser automatically once ready. Double-clicking the icon while Sidekick is already running simply reopens the browser tab. Right-click the tray icon to reopen the app, toggle **Start with Windows**, open the `data` folder, view `data\sidekick.log`, or **Exit Sidekick**. Choose **Booth help** (question mark) for offline instructions. The current task appears first. Use the sun or moon to switch themes. The browser remembers your choice when local storage is available.

On a wide screen, use the left sidebar. On a smaller screen, the four tabs move to the top. The gear opens **Settings**.

- **Folders** shows the actual media destinations, the EasyWorship folders and where exports go.
- **Preferences** controls song and media defaults and access from phones.
- **Media tools** shows which tools are installed. Update the downloader only between services.

## Lyrics Rescue

1. Enter a title, artist or chorus and press Enter. **Search vault** works without a connection. It accepts common typing variations. **Browse vault** shows up to 200 recently saved songs. The number on the button counts the whole vault.
2. Use the language filter to narrow the displayed results. Check the selected song and artist. A single result can fill an empty editor. If there is no match, paste the lyrics or choose **Search online**. Online results can contain mistakes. Check every line.
3. Enter a meaningful title. Songs with the same normalized title and artist share a record. Use different artist or choir names to keep distinct versions. Without a title, Sidekick uses the first suitable lyric line.
4. Pick two or four lines per slide. Leave an empty line where a new slide must begin. Hide section labels removes lines like [Chorus]. Turn off cleaning to keep all capitals and trailing punctuation.
5. Tap a Ghanaian letter above the lyrics to insert it at the cursor. Leave **Simplify ɛ, ɔ, ŋ** off unless the display font lacks those letters. Simplification affects projection text. The vault keeps the original words.
6. Select a slide to enlarge it. Step through with the arrows and press Escape to return. The scenery stays in Sidekick. Compare the words with the worship leader’s version. Use **Copy for EasyWorship**, then paste in the EasyWorship song editor with Ctrl + V. Check the breaks and save there.

**Unsaved** means your changes are still in the editor. **Save to Vault** keeps the original words. **Copy** also attempts a save after clipboard success. If the save fails, the clipboard may still be ready. **Export .txt** saves to the vault and writes UTF-8 text under the configured data folder. Existing filenames receive a number. If an export fails, check the vault before repeating it.

If copying is blocked, use Ctrl + C on the selected formatted text or your phone’s Copy command. Save the original lyrics separately.

If another operator changes a song, or a new draft matches a saved title and artist, Sidekick protects the saved version. **Copy** can still give you the projection text. Use **Save to vault** to compare the two versions. Choose **Keep editing** and change the title or artist to keep both. Choose **Replace saved song** only when you intend to overwrite the existing words.

| Key | Action |
| --- | --- |
| / outside a form field | Focus lyric search |
| Ctrl + Enter on Lyrics | Format and copy |
| Left, Right, Home, End on the tab bar or Up and Down on the sidebar | Move between workspaces |
| Escape | Close Settings, help or the enlarged preview |

## Video and audio

Open **Media destinations** before downloading. **Check folders** means a path is missing or unsuitable. The corresponding file will go to `data\dev_ew7\Videos` or `data\dev_ew7\Audio`. **Saved outside EasyWorship** means the file is on this PC. Open the indicated folder and import the file in EasyWorship. In Setlist Prep, **Import file** means the same thing. Check playback before continuing. Correcting the destination in Settings affects future downloads. Audio and video can have different destinations.

1. With internet available, paste a trusted public link or search YouTube. Inspect the title, channel and duration. Select **Choose** beside the correct result. This lets you review the file before downloading.
2. Choose 720p for quick preparation, 1080p for larger video or MP3 for audio. Available quality depends on the source. Enter optional trim times as minutes and seconds, for example `00:15` to `02:30`. End must follow start. Check the clip length and destination. **Use full track** clears both times. Choosing another recording resets the times.
3. Leave audio leveling on for consistent volume. Audition the result at the desk before unmuting the auditorium.
4. Select **Download media** once. Wait for **File saved** and confirm the actual file plays in EasyWorship. If progress disconnects, check the destination before retrying.

Choose **Cancel download** to stop a download or conversion. Wait for **Download cancelled** before retrying. If the file has already reached the destination, Sidekick reports the saved file and leaves it there. Closing a tab only disconnects progress.

## WhatsApp setlist

Paste one service at a time. To practise, choose **Use example** in an empty workspace. Choose **Review setlist**. Parsing removes common chat headers, repeated entries and greetings. Compare the list with the original. Add missing entries and correct any titles, item types, URLs or trim times. Use up to 60 items per batch.

1. **Vault only** starts checked and pauses media links. Use **Choose from vault** to compare the artist and opening words of different arrangements. If another operator changes your selection before processing, choose it again.
2. For online preparation, turn off **Vault only**, check the links you want and confirm the selected titles and links may go to external services. For two clips of the same recording, repeat the link on separate lines, each with one range such as `00:15-01:30`. Check each range before starting.
3. Choose **Prepare selected**. Sidekick works through the list in order. If you change the original message, review it again or undo your typing to return to the existing checklist.

Choose **Stop after current item** to finish the current entry and skip the remaining ones. Completed files stay available. A long video can take time to finish.

For a song needing review, choose a saved version or add it in Lyrics Rescue. Use a completed song’s copy or editor action. Completed rows stay available and become unchecked. **Select unfinished** includes all eligible unfinished rows, even ones skipped earlier. Check the selection before running again.

## IPHC slides

1. Practise with **Load sample**. For a service, upload a PDF with selectable text or paste the bulletin text and select **Preview slides**. A scanned photo needs a typed or pasted transcript. Use **Original IPHC design** or an approved template based on it. For custom designs, work on a copy. Embed the pictures, remove external links and embedded documents, and keep the original slide layouts. If the copy fails validation, select **Original IPHC design** to continue.
2. Read the date above **ORDER OF SERVICE** on the first page. Compare that with **Service date** in Sidekick. An event may run for several days. Its dates belong in the sermon details. If Sidekick is uncertain, confirm the suggested day or type the correct date and choose **Check edits**. Use a month name such as `13 December 2026` to avoid confusion.
3. Check **Service name** and **Presentation name**. The initial suggestions use the printed starting time and the title. For a second service on the same day, use a different name such as Evening or Youth. Check any session times printed in the title slide details separately.
4. Choose **Include in PowerPoint** sections. Only prayer points and confessions start selected when available. Add the sermon title, order of service, vision and mandate, prophetic declaration, announcements or individual hymns. Missing sections may have unrecognised headings. Compare the list and wording with the original. Changing the selection keeps edits in the current preview.
5. To prepare a hymn as an EasyWorship song, choose **Open in Lyrics** next to it. Check the words, repeats, spelling, language and slide breaks. When a single refrain is clearly marked, Sidekick repeats it at explicit refrain cues. **Save to vault** is optional. Copying also attempts a save. Switch back to Slides to continue. Editing a song in Lyrics does not change the PowerPoint slides.
6. Review the slide cards. Select a warning to find the field. Change a scripture reference and choose **Check edits** to refill it from the offline KJV. A long passage may follow the prayer on its own slide. A chapter alone, such as Isaiah 61, needs verse numbers for text. Confirm those with the service leader or leave the chapter as a reference only. Check every quoted passage and any old announcements.
7. Choose **Build PowerPoint**. Open every saved file in PowerPoint to inspect line breaks, sizes and contrast. With separate presentations enabled, optional sections go into a **Bulletin** presentation. The title and prayer points share a deck, and confessions have their own. Only selected groups produce files. Turn off separate presentations for one combined deck.

The default folder for 13 December 2026 is `data\exports\2026-12-13\`. A typical filename is `2026-12-13_Morning_Fresh Oil 2026_Prayer_Points.pptx`. Check the filename before adding the presentation to the schedule.

### Service history

Open **IPHC Slides → Service history** at any time. The bulletin can be closed. Search by theme, service name or filename. Use the date picker for a specific service day. For example, select 6 December 2026 and search for **saved** to find the service and KJV presentations for **Are We Saved?**. Clear the filters to see everything again. Check the full filename and version before projection.

| Action | What it does |
| --- | --- |
| Open PowerPoint | Opens the selected file in desktop PowerPoint on the Windows booth PC. Review slide breaks and fonts there. |
| Open folder | Opens the containing folder on the Windows booth PC. Drag the correct presentation into a rehearsal schedule. |
| Save As | Creates a named copy beside the original on the booth PC. Enter a filename without a drive or folder. Sidekick supplies the extension. |
| Download | Saves a copy through this device’s browser. Your browser controls where it goes. Keep downloaded church files on authorised devices only. |

When a name is taken, check the list of affected files. **New version** keeps the originals and assigns one available number such as `(2)` to the whole new set. **Cancel** or Escape leaves all files alone. **Replace** on the booth PC overwrites the listed files, including manual PowerPoint edits. It has no undo. Close any open presentations first. If someone changed a file while you were deciding, refresh history before retrying.

History shows PowerPoint files in the current export folder and its dated subfolders, newest changes first. Older files may have only a filename. If a file moved or the connection dropped, choose **Refresh** and check what was actually saved. If the export folder changed, check **Settings → Folders** on the booth PC. Changing folders does not move earlier files. History cannot recover a deleted file or recreate the original bulletin.

### Example pasted bulletin

```text
13th December 2026 / 8:30AM-11:30AM
ORDER OF SERVICE
➢ Opening prayer
➢ Sermon

SERMON OF THE WEEK
Title: A Grateful Heart

PRAYER POINTS FOR THE WEEK
1. Give thanks for the church. (Ps. 100:4)

CONFESSIONS FOR THE WEEK
We will give thanks together.
```

Save typography, template selection or correction rules before making detailed preview edits. A rule uses one line such as `Chur ch => Church`. Preview again after saving. Changing the bulletin text hides the old preview and blocks building. To undo this change, use **Restore previous bulletin and slide edits** before previewing another bulletin. A new preview replaces those edits. Changing the template or saved rules also requires a fresh preview. Save work before reloading the browser.

## Scripture preparation

1. Open **IPHC Slides**. Upload a selectable-text PDF and choose **Prepare**. For pasted text, choose **Find scriptures**. You can leave all PowerPoint sections off. The checklist scans the full bulletin, including the sermon, prayers, confessions and announcements.
2. Compare the list with the printed bulletin. Under **All sources**, choose **Sermon** to rehearse that section. **Unique only** shows the first occurrence in the current view. A repeat count covers the entire bulletin. The top progress bar counts distinct passages across all sources.
3. Select a reference to read the offline KJV preview. Check any warning with the speaker. For a whole chapter such as Isaiah 61, ask which verses are intended. Use **Edit** to correct one occurrence or **Remove** to drop it. Use **+ Add reference** for a missed passage. Enter one passage at a time, for example `Rom. 6:6–14`. These changes affect only the checklist. Correct slide text separately.
4. In EasyWorship, open **Scriptures**, choose NIV or another installed translation requested by the speaker and set the search box to reference mode. Choose **Copy** beside a row or **Copy reference** in Sidekick. Paste on the same device with **Ctrl + V**. Only the reference is copied. If copying is blocked, copy the selected text manually. On a different device, or if paste fails, type the reference in EasyWorship. Check that the search box shows the new reference before continuing.
5. Verify the translation and highlighted range in EasyWorship. Check both ends of a range across chapters. For rehearsal, turn **Live** off. Drag the highlighted verses into the schedule and check the new item. Double-clicking with Live on can project the passage. If the selection is wrong, stop before dragging. If unsure whether the drop worked, inspect the schedule before retrying. Choose **Mark prepared** in Sidekick to advance to the next unfinished passage in this view. **Undo prepared** clears that mark for every exact repeat. Sidekick cannot see the schedule or project a verse for you.
6. During worship, keep **Live assistant** beside EasyWorship. Use the passage menu or the arrows to move through the current view. Left and right arrow keys work while a button in the assistant has focus. Press Escape to close it. Return to **All sources** and clear **Unique only** for every occurrence in bulletin order.

**Resume or start another service.** Reopen the same bulletin to recover saved corrections and marks on the booth PC. Changing its text can start a separate checklist. Use **Refresh** to see another operator’s changes. If a save conflicts, close the editor or assistant, refresh, check the latest list and retry the change. For a new schedule using the same bulletin, agree with the other operators before choosing **Reset progress**. This clears all marks for that bulletin and keeps the corrections.

**Using a KJV backup in EasyWorship.** Keep the PowerPoint file on the booth PC. With Live off, drag it from File Explorer into a rehearsal schedule. Check playback in rehearsal after saving and reopening the schedule. If you see only thumbnails or a warning, check desktop PowerPoint and the original file location. Changing the Bible selection in EasyWorship cannot change the words in an exported presentation.

## Slide designer

For the usual IPHC look, build the presentation with the original template. To customise it, check the text in **Review slides**, choose **Check edits** if needed, then open **Slide designer**.

1. Choose **All slides** to change the selected slides together. Use the thumbnail strip or arrows to find a slide, then choose **This slide** for an exception. A global change to a single property, such as colour, keeps other properties. Applying a preset replaces the design of every slide in the chosen scope.
2. Set the font, size in points, colour, bold, italic, underline, alignment and line spacing. The size field shows the template’s main text size as a hint. A typed size applies to all text on the affected slides. Clear it to recover the template’s different heading and body sizes.
3. Choose a solid background or a local PNG or JPEG. Images are centred and cropped to widescreen. Choose **Add logo** for a separate picture, then set its corner and size. Transparent PNG works well. Use still images up to 8 MB and 16 megapixels.
4. Use **Check slides** when a warning appears. Inspect small type, text spilling out of its box, logos over the words and low contrast. For photos, check contrast by eye. Use the expand button to rehearse full screen. Use left and right arrows to navigate and Escape to leave the preview. Sidekick does not send these slides to EasyWorship.
5. Use **Undo** or **Redo** during this session. Ctrl+Z and Ctrl+Y work outside text and selection controls. **Original** restores the background. **Restore template** removes all design changes in the selected scope.
6. **Save preset** stores the displayed slide’s formatting and images under a new name on the booth PC. The preset contains no bulletin wording. Choose **Apply design** to return to the review, then **Build PowerPoint** to create the files. You can edit the text and logo in PowerPoint.

A browser reload or a fresh bulletin preview clears current slide edits. Save a preset to reuse a style. PowerPoint can substitute fonts or wrap words differently from the browser. Check the actual presentation on the booth PC.

### KJV scripture presentations

Open **Prepare** and correct the checklist first. For the sermon alone, choose **Sermon**. Use **Unique only** to skip repeated passages. Choose **KJV PowerPoint**. The current passage starts selected. Check individual passages or use **Select view** to include all valid entries shown. The arrows change export order only. Check both the written date and the service name, especially when preparing a second service.

Choose **One combined presentation** or **One presentation per passage**, then **Design slides**. Each verse has its own editable slide with its reference and KJV label. A whole chapter includes every verse after confirmation. Use up to 40 passages and 250 slides at a time. Split longer selections. Choose **Save PowerPoint** to write to the dated export folder on the booth PC.

If another operator changes the checklist, close the designer and passage picker, refresh the checklist and check the selection again. Exporting preserves the preparation marks. Choose the requested translation in EasyWorship for regular projection.

## Using a phone

Ask the booth operator for the private LAN address and current sign-in (visible on the booth PC in **Settings → Preferences** and in the system tray menu under **Show LAN Login...**). Exports and downloads land on the booth PC. Copy uses your phone’s clipboard. Open the saved song on the PC to paste into EasyWorship. Only the booth PC can change general Settings or update yt-dlp.
