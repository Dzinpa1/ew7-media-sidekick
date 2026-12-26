"""Developer-only Chromium checks against an isolated temporary booth."""

import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check_media(page, base):
    page.click("#tab-btn-media")
    results = [{"title": "Aseda", "duration": 185, "duration_text": "3:05",
                "channel": "Choir", "url": "https://example.org/song"}]
    pattern = base + "/api/media/search?*"
    page.route(pattern, lambda route: route.fulfill(json={"results": results}))
    page.fill("#media-query-input", "Aseda")
    page.click("#btn-media-lookup")
    page.click(".result-card button")
    page.select_option("#media-preset", "mp3")
    expect(page.locator("#selected-media-filename")).to_have_text("Aseda.mp3")
    expect(page.locator("#media-route")).to_contain_text("Audio")
    for start, end, warning in [
        ("00:75", "", "minutes and seconds"),
        ("00:30", "00:20", "later"),
        ("03:05", "", "before"),
        ("01:00", "04:00", "exceeds"),
    ]:
        page.fill("#media-start", start)
        page.fill("#media-end", end)
        page.click("#btn-media-drop")
        expect(page.locator("#trim-status")).to_contain_text(warning)
        expect(page.locator("#media-progress-card")).not_to_be_visible()
    page.fill("#media-start", "00:10.500")
    page.fill("#media-end", "01:45")
    expect(page.locator("#trim-status")).to_have_text("Clip length 1:34.500")
    page.click("#reset-trim")
    expect(page.locator("#trim-bar")).not_to_be_visible()
    expect(page.locator("#trim-status")).to_have_text("")
    for field in ("#media-start", "#media-end"):
        expect(page.locator(field)).to_have_attribute("aria-invalid", "false")
    # The disposable server returns real SSE snapshots from two completed test jobs.
    for preset, status, location in [
        ("mp3", "Saved outside EasyWorship", "Local/Audio"),
        ("720p", "File saved", "Resources/Videos"),
    ]:
        page.select_option("#media-preset", preset)
        page.click("#btn-media-drop")
        expect(page.locator("#media-progress-status")).to_have_text(status)
        expect(page.locator("#media-progress-result")).to_contain_text(location)
        expect(page.locator("#btn-media-drop")).to_be_enabled()
        expect(page.locator("#cancel-media")).to_be_hidden()
    page.fill("#media-start", "00:15")
    page.fill("#media-query-input", "New selection")
    expect(page.locator("#media-start")).to_have_value("")
    expect(page.locator("#media-selected-card")).not_to_be_visible()
    page.unroute(pattern)


def check_song_versions(page, base):
    vault = base + "/api/lyrics/vault"
    page.click("#tab-btn-lyrics")
    page.request.post(vault, data={"title": "Peace", "raw_lyrics": "First version"})
    page.click("#btn-lyrics-vault")
    page.select_option("#result-language", "en")
    expect(page.locator(".lyric-result-item:visible")).to_have_count(1)
    page.click(".lyric-result-item:visible")
    page.fill("#lyrics-raw", "Edited version")
    expect(page.locator("#song-status")).to_have_text("Unsaved")
    page.request.post(vault, data={"title": "Peace", "raw_lyrics": "Saved elsewhere"})
    with page.expect_response(lambda r: r.url == vault and r.request.method == "POST") as conflict:
        page.click("#btn-lyrics-save")
    assert conflict.value.status == 409
    expect(page.locator("#saved-words")).to_contain_text("Saved elsewhere")
    expect(page.locator("#edited-words")).to_contain_text("Edited version")
    page.click('#song-conflict button[value="replace"]')
    expect(page.locator("#song-status")).to_have_text("Saved")
    assert page.request.get(vault + "?q=Peace").json()[0]["raw_lyrics"] == "Edited version"


def check_presentations(page, data):
    folder = data / "exports" / "2026-12-13"
    build = "#btn-slides-generate"
    before = {p: p.read_bytes() for p in folder.glob("*.pptx")}
    page.click(build)
    expect(page.locator("#export-conflict")).to_be_visible()
    expect(page.locator("#conflict-files li")).to_have_count(2)
    page.keyboard.press("Escape")
    expect(page.locator(build)).to_be_enabled()
    assert before == {p: p.read_bytes() for p in folder.glob("*.pptx")}
    page.click(build)
    page.click('#export-conflict [value="version"]')
    expect(page.locator("#slides-output-box")).to_contain_text("(2).pptx")
    assert len(list(folder.glob("*.pptx"))) == 4
    page.click(build)
    page.click("#conflict-replace")
    expect(page.locator("#slides-output-box")).to_be_visible()
    assert len(list(folder.glob("*.pptx"))) == 4
    page.click("#history-open")
    rows = page.locator("#history-list .export-row")
    expect(rows).to_have_count(6)
    page.fill("#history-day", "2026-12-13")
    expect(rows).to_have_count(4)
    page.fill("#history-query", "confessions (2)")
    expect(rows).to_have_count(1)
    with page.expect_download() as downloaded:
        rows.get_by_role("button", name=re.compile("^Download")).click()
    file = downloaded.value
    assert file.path().read_bytes() == (folder / file.suggested_filename).read_bytes()
    rows.get_by_role("button", name=re.compile("^Save As")).click()
    page.fill("#copy-name", "Mɛkra ɔ ŋ")
    page.click("#copy-form [type=submit]")
    expect(rows).to_have_count(7)
    page.fill("#history-query", "Mɛkra ɔ ŋ")
    expect(rows).to_have_count(1)
    expect(rows).to_contain_text("Mɛkra ɔ ŋ.pptx")
    page.click("#history-clear")
    expect(rows).to_have_count(7)
    for width in (320, 768, 1366):
        page.set_viewport_size({"width":width,"height":768})
        for theme in ("dark", "light"):
            page.evaluate("(theme) => document.documentElement.dataset.theme = theme", theme)
            for selector in ("#history-dialog", "#history-scroll"):
                assert page.locator(selector).evaluate("el => el.scrollWidth <= el.clientWidth"), (width, selector)
    page.keyboard.press("Escape")
    expect(page.locator("#history-open")).to_be_focused()


def check_rehearsal(browser, errors, external):
    sheet = (ROOT / "docs" / "EW7_REHEARSAL.html").as_uri()
    page = browser.new_page(offline=True, viewport={"width": 320, "height": 700})
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("request", lambda req: external.append(req.url) if req.url != sheet else None)
    page.goto(sheet)
    expect(page.locator("#counts")).to_contain_text("8 untested")
    page.fill("#build", "Test Windows / 7")
    page.locator("select").first.select_option("Passed")
    page.locator("select").nth(1).select_option("Blocked")
    page.locator("li input").first.fill("Ɔyɛ <b>test</b> ŋ")
    expect(page.locator("#counts")).to_have_text("6 untested · 1 passed · 0 failed · 1 blocked")
    expect(page.locator("#report")).to_contain_text("Ɔyɛ <b>test</b> ŋ")
    expect(page.locator("#report b")).to_have_count(0)
    for scheme in ("light", "dark"):
        page.emulate_media(color_scheme=scheme)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.emulate_media(media="print")
    expect(page.locator("main")).not_to_be_visible()
    expect(page.locator("#report")).to_be_visible()
    expect(page.locator("#report")).to_contain_text("Test Windows / 7")
    page.context.close()


def check(base, data):
    errors = []
    external = []
    views = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        context = browser.new_context(
            permissions=["clipboard-read", "clipboard-write"],
            reduced_motion="reduce",
            service_workers="block",
        )
        page = context.new_page()
        page.set_default_timeout(6000)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("response", lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None)

        def local_only(route):
            if urlsplit(route.request.url).netloc != urlsplit(base).netloc:
                external.append(route.request.url)
                route.abort()
            else:
                route.continue_()

        # Routing disables the HTTP cache. A network-off browser would block loopback too.
        context.route("**/*", local_only)
        page.goto(base, wait_until="networkidle")
        for width, height in ((1366, 768), (768, 900), (375, 812), (320, 690)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("dark", "light"):
                if page.locator("html").get_attribute("data-theme") != theme:
                    page.click("#btn-theme-toggle")
                page.reload(wait_until="networkidle")
                assert page.locator("html").get_attribute("data-theme") == theme
                page.evaluate("document.fonts.ready")
                assert page.evaluate("document.fonts.check('16px Inter', 'Mɛkra Ɔ ŋ')")
                expect(page.locator(".tab-nav")).to_have_attribute(
                    "aria-orientation", "vertical" if width >= 1050 else "horizontal"
                )
                for key in ("lyrics", "media", "setlist", "slides"):
                    page.click("#tab-btn-" + key)
                    assert page.is_visible("#panel-" + key)
                    if width == 1366 and key == "lyrics":
                        box = page.locator("#btn-lyrics-copy").bounding_box()
                        assert box["y"] + box["height"] <= height, box
                    if key == "slides":
                        page.click("#slides-settings-details summary")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                        theme,
                        width,
                        key,
                    )
                    views += 1
                for button, dialog in (
                    ("#btn-open-settings", "#settings-modal"),
                    ("#btn-help", "#booth-help"),
                ):
                    page.click(button)
                    page.wait_for_selector(dialog + "[open]")
                    assert page.locator(dialog).evaluate("e => e.scrollWidth <= e.clientWidth"), (
                        width,
                        dialog,
                    )
                    if dialog == "#settings-modal":
                        for index in (1, 2, 0):
                            page.locator(".settings-pages button").nth(index).click()
                            expect(page.locator(".form-section").nth(index)).to_be_visible()
                            assert page.locator("#settings-form").evaluate(
                                "e => e.scrollWidth <= e.clientWidth"
                            ), (width, index)
                            if index:
                                views += 1
                    else:
                        expect(page.locator("#booth-help .relevant")).to_have_attribute("data-help", "slides")
                        page.keyboard.press("Tab")
                        expect(page.locator("#booth-help .modal-body")).to_be_focused()
                    page.keyboard.press("Escape")
                    assert not page.is_visible(dialog)
                    views += 1
        page.set_viewport_size({"width": 1366, "height": 768})
        page.click("#tab-btn-lyrics")
        page.keyboard.press("ArrowDown")
        assert page.is_visible("#panel-media")
        page.keyboard.press("ArrowUp")
        page.keyboard.press("ArrowRight")
        assert page.is_visible("#panel-media")
        page.keyboard.press("/")
        assert page.is_visible("#panel-lyrics")
        page.click("#folder-status")
        expect(page.locator("#input-ew7-videos")).to_be_visible()
        page.keyboard.press("Escape")
        assert page.is_disabled("#expand-lyrics")
        page.fill("#lyrics-title", "Mɛkra")
        page.select_option("#lyrics-language", "tw")
        # If formatting fails, the operator must never be shown the previous song.
        page.fill("#lyrics-raw", "First song")
        page.wait_for_selector(".slide-card")
        page.route("**/api/lyrics/format", lambda route: route.fulfill(body="invalid"))
        page.fill("#lyrics-raw", "Different song")
        expect(page.locator(".slides-empty")).to_contain_text("Preview unavailable")
        assert page.is_disabled("#expand-lyrics")
        page.unroute("**/api/lyrics/format")
        page.fill("#lyrics-raw", "[Verse]\nMɛkra\nƆhene\nYɛda ")
        page.locator("#letters button").nth(2).click()
        page.wait_for_selector(".slide-card:nth-child(2)")
        page.click("#expand-lyrics")
        assert page.is_disabled("#previous-slide")
        expect(page.locator("#expanded-words")).to_have_text("Mɛkra\nƆhene")
        page.keyboard.press("ArrowRight")
        expect(page.locator("#expanded-words")).to_have_text("Yɛda ŋ")
        assert page.is_disabled("#next-slide")
        page.keyboard.press("Escape")
        expect(page.locator("#expand-lyrics")).to_be_focused()
        page.click(".slide-card:nth-child(2)")
        expect(page.locator("#expanded-number")).to_have_text("2 / 2")
        page.click("#previous-slide")
        expect(page.locator("#expanded-number")).to_have_text("1 / 2")
        page.keyboard.press("Escape")
        # Inspect the exact string Sidekick passes to the native clipboard.
        # The OS may translate LF to CRLF when the text is read back.
        page.evaluate("""() => {
            const clipboard = navigator.clipboard;
            const write = clipboard.writeText.bind(clipboard);
            clipboard.writeText = text => {
                window.boothClipboardInput = text;
                return write(text);
            };
        }""")
        page.keyboard.press("Control+Enter")
        page.wait_for_selector("#lyrics-action-feedback.success")
        expected = "Mɛkra\nƆhene\n\nYɛda ŋ"
        assert page.evaluate("window.boothClipboardInput") == expected
        actual = page.evaluate("navigator.clipboard.readText()")
        assert actual.replace("\r\n", "\n") == expected, repr(actual)
        page.evaluate("delete navigator.clipboard.writeText")
        page.click("#btn-lyrics-export")
        expect(page.locator("#lyrics-action-feedback")).to_contain_text("Exported")
        assert (data / "exports/Mɛkra.txt").read_bytes() == "Mɛkra\nƆhene\n\nYɛda ŋ\n".encode()
        page.click("#btn-lyrics-clear")
        page.fill("#lyrics-query-input", "Mekra")
        page.click("#btn-lyrics-search")
        expect(page.locator("#lyrics-title")).to_have_value("Mɛkra")
        # Media results are deterministic local fixtures. No provider is contacted.
        check_media(page, base)
        page.click("#tab-btn-setlist")
        page.click("#use-example")
        assert len(page.input_value("#setlist-raw").splitlines()) == 3
        assert "Mɛkra" in page.input_value("#setlist-raw")
        message = "1. Mekra\n2. Absent Song\n3. Choir https://example.org/choir"
        page.fill("#setlist-raw", message)
        page.click("#btn-setlist-parse")
        page.wait_for_selector("#btn-setlist-run")
        assert page.is_checked("#vault-only")
        expect(page.locator(".setlist-check").last).to_be_disabled()
        expect(page.locator(".setlist-check").last).not_to_be_checked()
        page.fill("#setlist-raw", message + " changed")
        expect(page.locator("#btn-setlist-run")).to_be_disabled()
        page.fill("#setlist-raw", message)
        expect(page.locator("#btn-setlist-run")).to_be_enabled()
        page.click("#btn-setlist-run")
        page.wait_for_selector(".status-needs_review")
        page.wait_for_selector(".status-done")
        page.wait_for_selector("#select-unfinished")
        page.click("#select-unfinished")
        assert not page.locator(".setlist-check").first.is_checked()
        page.click(".status-needs_review .choose-version")
        page.fill("#choose-query", "Mekra")
        page.press("#choose-query", "Enter")
        page.click("#choices button")
        # Preparing just the corrected row must preserve the previous result.
        page.click("#btn-setlist-run")
        expect(page.locator(".status-done")).to_have_count(2)
        expect(page.locator("#btn-setlist-run")).to_be_disabled()
        expect(page.locator(".status-done .btn-primary")).to_have_count(2)
        assert len(list((data / "exports").glob("*.txt"))) == 3
        page.click("#tab-btn-slides")
        page.click("#btn-slides-sample")
        page.wait_for_selector("#preview-slide-ref-1")
        title = page.locator("#section-options input").first
        expect(title).not_to_be_checked()
        expect(page.locator("#preview-slide-title-0")).to_have_count(0)
        page.click("#prep-toggle")
        expect(page.locator("#prep-count")).to_contain_text("4 passages")
        page.select_option("#prep-filter", "Sermon")
        expect(page.locator("#prep-count")).to_contain_text("2 passages")
        expect(page.locator("#prep-reference")).to_have_text("1 John 5:4")
        page.click("#prep-copy")
        expect(page.locator("#prep-status")).to_contain_text("Copied")
        assert page.evaluate("navigator.clipboard.readText()") == "1 John 5:4"
        expect(page.locator("#prep-total")).to_contain_text("0 prepared")
        page.click("#prep-live")
        page.click("#prep-next")
        page.keyboard.press("Escape")
        expect(page.locator("#prep-total")).to_contain_text("0 prepared")
        assert page.evaluate("navigator.clipboard.readText()") == "1 John 5:4"
        page.click("#prep-prev")
        page.click("#prep-mark")
        expect(page.locator("#prep-total")).to_contain_text("1 prepared")
        page.click("#prep-live")
        expect(page.locator("#prep-reference")).to_have_text("Psalms 91:11-12")
        expect(page.locator("#prep-verses")).to_contain_text("angels")
        page.keyboard.press("ArrowLeft")
        expect(page.locator("#prep-reference")).to_have_text("1 John 5:4")
        page.keyboard.press("Escape")
        # Selecting scriptures never checks the sermon title or changes readiness.
        page.click("#design-scripture")
        page.click("#ds-all")
        page.select_option("#ds-mode", "individual")
        page.click("#ds-start")
        expect(page.locator("#ds-num")).to_have_text("1 / 3")
        page.click("#ds-expand")
        page.keyboard.press("ArrowRight")
        expect(page.locator("#ds-num")).to_have_text("2 / 3")
        page.click("#ds-expand")
        page.click("#ds-finish")
        expect(page.locator("#kjv-results")).to_contain_text("KJV_02")
        assert len(list((data / "exports" / "2026-12-20").glob("*.pptx"))) == 2
        # A cancelled KJV collision must leave the designer and selection intact.
        page.click("#design-scripture")
        page.click("#ds-all")
        page.select_option("#ds-mode", "individual")
        page.click("#ds-start")
        page.click("#ds-finish")
        page.click('#export-conflict [value="cancel"]')
        expect(page.locator("#ds-finish")).to_be_enabled()
        page.click("#ds-close")
        page.click("#ds-cancel")
        expect(title).not_to_be_checked()
        expect(page.locator("#prep-total")).to_contain_text("1 prepared")
        page.click("#prep-toggle")
        page.fill("#preview-slide-date-0", "")
        page.click("#btn-slides-recheck")
        page.locator(".warning-jump").filter(has_text="service date").click()
        expect(page.locator("#preview-slide-date-0")).to_be_focused()
        page.fill("#preview-slide-date-0", "13 December 2026")
        # Dismissing replacement prompts must keep the current bulletin.
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.click("#btn-slides-sample")
        expect(page.locator("#preview-slide-date-0")).to_have_value("13 December 2026")
        page.fill("#preview-slide-ref-1", "John 3:16")
        assert not page.input_value("#preview-slide-verse-1")
        assert page.is_disabled("#btn-slides-generate")
        page.click("#btn-slides-recheck")

        expect(page.locator("#preview-slide-verse-1")).to_have_value(re.compile("God so loved"))
        page.fill("#slides-raw-text", "Another week")
        expect(page.locator("#btn-slides-generate")).to_be_disabled()
        page.once("dialog", lambda dialog: dialog.accept())
        page.click("#restore-bulletin")
        expect(page.locator("#preview-slide-date-0")).to_have_value("13 December 2026")
        expect(page.locator("#preview-slide-ref-1")).to_have_value("John 3:16")
        page.click("#review-action")
        expect(page.locator("#btn-slides-generate")).to_be_enabled()
        page.click("#design-slides")
        page.select_option("#ds-preset", "1")
        page.click("#ds-save")
        page.fill("#ds-name", "Nhyira ɛɔŋ")
        page.click("#ds-form button[type=submit]")
        expect(page.locator("#ds-status")).to_contain_text("Nhyira")
        page.click("#ds-local")
        page.fill("#ds-size", "96")
        page.press("#ds-size", "Tab")
        expect(page.locator("#ds-fit")).to_contain_text("overflow")
        page.click("#ds-undo")
        page.click("#ds-redo")
        page.keyboard.press("Control+z")
        expect(page.locator("#ds-size")).to_have_value("")
        page.click("#ds-underline")
        page.click("#ds-next")
        expect(page.locator("#ds-underline")).to_have_attribute("aria-pressed","false")
        page.click("#ds-finish")
        page.click("#design-slides")
        expect(page.locator("#ds-underline")).to_have_attribute("aria-pressed","true")
        expect(page.locator("#ds-preset option").last).to_have_text("Nhyira ɛɔŋ")
        page.click("#ds-close")
        page.click("#btn-slides-generate")
        page.wait_for_selector("#slides-output-box:not(.hidden)")
        assert len(list((data / "exports" / "2026-12-13").glob("*.pptx"))) == 2
        check_presentations(page, data)
        # Selection changes must retain edits, including edits to temporarily hidden slides.
        expect(page.locator("#prep-total")).to_contain_text("1 prepared")
        title.check()
        page.fill("#preview-slide-title-0", "Mɛkra ŋ")
        title.uncheck()
        page.locator("#hymn-options input").first.check()
        title.check()
        expect(page.locator("#preview-slide-title-0")).to_have_value("Mɛkra ŋ")
        expect(page.locator("#btn-slides-generate")).to_be_disabled()
        page.click("#btn-slides-recheck")
        expect(page.locator("#btn-slides-generate")).to_be_enabled()
        page.on("dialog", accept_prompt := lambda dialog: dialog.accept())
        page.locator("#hymn-options button").first.click()
        page.remove_listener("dialog", accept_prompt)
        expect(page.locator("#lyrics-raw")).to_have_value(re.compile("Mɛkra, hyira"))
        expect(page.locator("#song-status")).to_have_text("Unsaved")
        page.click("#tab-btn-slides")
        page.fill("#slides-raw-text", "Service date: 06/12/2026\n1. A prayer.")
        page.once("dialog", lambda dialog: dialog.accept())
        page.click("#btn-slides-preview")
        expect(page.locator("#confirm-date")).to_be_visible()
        expect(page.locator("#btn-slides-generate")).to_be_disabled()
        page.check("#confirm-date")
        expect(page.locator("#btn-slides-generate")).to_be_enabled()
        page.fill("#preview-slide-date-0", "31 February 2026")
        page.click("#btn-slides-recheck")
        expect(page.locator("#slides-warnings-box")).to_contain_text("valid service date")
        expect(page.locator("#btn-slides-generate")).to_be_disabled()
        page.fill("#slides-raw-text", "1. Different bulletin")
        assert page.is_disabled("#btn-slides-generate")
        page.click("#btn-open-settings")
        page.locator(".settings-pages button").nth(1).click()
        page.select_option("#input-slide-lines", "4")
        page.click("#btn-save-settings")
        page.wait_for_selector("#settings-feedback.success")
        page.keyboard.press("Escape")
        page.reload(wait_until="networkidle")
        assert page.is_checked("#lyrics-slide-lines-4")
        # Exercise a real write collision separately. Chromium reports the
        # deliberately rejected 409 as a network error in its console.
        collision = context.new_page()
        collision.set_default_timeout(6000)
        collision.on("pageerror", lambda err: errors.append(str(err)))
        failures = []
        diagnostics = []
        collision.on("response", lambda r: failures.append((r.url, r.status)) if r.status >= 400 else None)
        collision.on("console", lambda m: diagnostics.append(m.text) if m.type == "error" else None)
        collision.goto(base, wait_until="networkidle")
        check_song_versions(collision, base)
        # Exercise the LAN fallback when both clipboard interfaces are unavailable.
        collision.evaluate("""() => {
            Object.defineProperty(navigator, 'clipboard', {value: undefined});
            document.execCommand = () => false;
        }""")
        collision.fill("#lyrics-raw", "Mɛkra\nƆhene\n\nYɛda ŋ")
        collision.click("#btn-lyrics-copy")
        expect(collision.locator("#manual-words")).to_have_value("Mɛkra\nƆhene\n\nYɛda ŋ")
        collision.keyboard.press("Escape")
        collision.click("#tab-btn-slides")
        collision.fill("#slides-raw-text", "SERMON OF THE WEEK\nRom. 6:6–14\nJohn 3:99")
        collision.click("#find-scriptures")
        collision.click("#prep-live")
        collision.click("#prep-copy")
        fallback = collision.locator("#prep-status input")
        expect(fallback).to_have_value("Romans 6:6-14")
        assert fallback.evaluate("el => el.readOnly && el.selectionStart === 0 && el.selectionEnd === el.value.length")
        collision.keyboard.press("Escape")
        collision.click("#prep-next")
        expect(collision.locator("#prep-copy")).to_be_disabled()
        expect(collision.locator("#prep-mark")).to_be_disabled()
        collision.click("#prep-edit")
        collision.fill("#prep-input", "John 3:16")
        collision.click("#prep-cancel")
        expect(collision.locator("#prep-reference")).to_have_text("John 3:99")
        expect(collision.locator("#prep-total")).to_contain_text("0 prepared")
        assert failures == [(base + "/api/lyrics/vault", 409)], failures
        assert all("409" in text for text in diagnostics), diagnostics
        print("Deliberate concurrent save rejected with HTTP 409. Diagnostics:", diagnostics)
        check_rehearsal(browser, errors, external)
        browser.close()
    print(f"{views} views, 9 cache-disabled reloads. Errors: {errors}. External requests: {external}")
    assert not errors and not external
    assert not list((data.parent / "temp").iterdir())


def main():
    with tempfile.TemporaryDirectory(prefix="booth test ") as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        base = f"http://127.0.0.1:{port}"
        code = """
import sys
from pathlib import Path
import uvicorn
from app.main import create_app, ConfigManager
from app.services.media_engine import JobState

app = create_app(ConfigManager(Path(sys.argv[1])))
engine = app.state.media_engine

def finished_download(request):
    local = request.preset == "mp3"
    job = JobState(job_id=request.preset)
    job.push("Ready in EasyWorship!", done=True, percent=100, local_fallback=local,
             filename="Aseda.mp3" if local else "Aseda.mp4",
             destination="Local/Audio" if local else "Resources/Videos")
    engine._jobs[job.job_id] = job
    return job

engine.start_download_job = finished_download
uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[2]), access_log=False, proxy_headers=False)
"""
        server = subprocess.Popen(
            [os.getenv("BOOTH_PYTHON", sys.executable), "-c", code, temp, str(port)], cwd=ROOT
        )
        try:
            for _ in range(100):
                try:
                    with urlopen(base, timeout=1):
                        break
                except OSError:
                    if server.poll() is not None:
                        raise RuntimeError("Temporary booth server exited before startup.")
                    time.sleep(0.1)
            else:
                raise TimeoutError("Temporary booth server did not become ready.")
            check(base, Path(temp) / "data")
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    main()
