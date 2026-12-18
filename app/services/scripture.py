"""Bulletin-order scripture preparation. No presentation or EasyWorship state."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import re
import threading
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from app.config import require_local_storage
from app.services.bulletin import HEADING, HYMN
from app.services.slide_generator import BIBLE_BOOKS, SlideGeneratorError, SlideGeneratorService

MAX_ENTRIES = 500
SOURCES = {
    "intro": "Other", "prayers": "Prayer points", "confessions": "Confessions",
    "sermon": "Sermon", "vision": "Vision & mandate", "events": "Announcements",
    "hymns": "Hymns", "declaration": "Prophetic declaration", "order": "Order of service",
    "stop": "Other",
}
# Word exports sometimes put floating headings after their text. The first
# column starts directly with numbered prayers, before the weekday timetable.
BOUNDARY = re.compile(r"^(?:Monday\b|['‘’]?Lord in the name of Jesus,? I come against|CONGREGATIONAL PRAYER)", re.I)
OTHER_HEADINGS = re.compile(r"^(?:prayer points|confessions|announcements?|sermon(?: theme)?|prophetic declarations?)$", re.I)


def _aliases() -> dict[str, str]:
    names = {**BIBLE_BOOKS, **{book.lower(): book for book in BIBLE_BOOKS.values()},
             "song of songs": "Song of Solomon", "canticles": "Song of Solomon",
             "psalm": "Psalms", "romans": "Romans", "1 thessal": "1 Thessalonians",
             "2 thessal": "2 Thessalonians", "1 thes": "1 Thessalonians", "2 thes": "2 Thessalonians",
             "1 corin": "1 Corinthians", "2 corin": "2 Corinthians", "philip": "Philippians",
             "ephes": "Ephesians", "ezek": "Ezekiel", "gen": "Genesis"}
    for key, book in list(names.items()):
        if re.match(r"^[123] ", key):
            n, word = key.split(" ", 1)
            for prefix in {"1": ["i", "1st", "first"], "2": ["ii", "2nd", "second"],
                           "3": ["iii", "3rd", "third"]}[n]:
                names[f"{prefix} {word}"] = book
            names[n + word] = book
    return names


ALIASES = _aliases()
BOOK = "|".join(re.escape(k).replace(r"\ ", r"\s+") for k in sorted(ALIASES, key=len, reverse=True))
# Limit numeric fields before conversion. Don't turn 3:16-99999 into 3:16.
END = r"(?:\s*[-–—]\s*(?:(?P<last_chapter>\d{1,3})\s*:\s*)?(?P<last>\d{1,3}))?"
STOP = r"(?!\w|\s*[:–—-]\s*\d)"
CITATION = re.compile(
    rf"(?<!\w)(?P<book>(?a:{BOOK}))\.?\s*(?P<chapter>\d{{1,3}})"
    rf"(?:\s*:\s*(?P<verse>\d{{1,3}}){END})?{STOP}", re.I)
CONTINUATION = re.compile(
    rf"\s*(?:[,;]|&|\band\b)\s*(?:(?P<chapter>\d{{1,3}})\s*:\s*)?"
    rf"(?P<verse>\d{{1,3}}){END}{STOP}", re.I)


class Passage(BaseModel):
    reference: str
    count: int = 0
    note: str = ""
    valid: bool = True
    verses: list[tuple[str, str]] = Field(default_factory=list)


class Entry(Passage):
    source: str
    page: int
    original: str
    prepared: bool = False
    repeats: int = 1


class Sheet(BaseModel):
    revision: str
    entries: list[Entry]
    unique: int
    prepared: int


class Lookup(BaseModel):
    reference: str = Field(min_length=1, max_length=120)


class Prepare(BaseModel):
    raw_text: str = Field(min_length=1, max_length=100000)
    action: Literal["scan", "add", "edit", "remove", "mark", "reset"] = "scan"
    revision: str = Field(default="", max_length=64)
    index: int | None = Field(default=None, ge=0, lt=MAX_ENTRIES)
    reference: str = Field(default="", max_length=120)
    prepared: bool = False


class Progress(BaseModel):
    # Only operator changes are saved. The source document stays in the browser.
    edits: dict[int, str] = Field(default_factory=dict, max_length=MAX_ENTRIES)
    additions: list[str] = Field(default_factory=list, max_length=MAX_ENTRIES)
    ready: set[str] = Field(default_factory=set, max_length=MAX_ENTRIES)


def _book(m: re.Match) -> str:
    return ALIASES[" ".join(m["book"].lower().split())]


def _resolve(book, chapter, match, bible, *, preview=False):
    start = int(match["verse"] or 0)
    last = int(match["last"] or start)
    end = int(match["last_chapter"] or chapter)
    ref = f"{book} {chapter}"
    if match["verse"]:
        ref += f":{start}"
        if end != chapter:
            ref += f"-{end}:{last}"
        elif start != last:
            ref += f"-{last}"
    chapters = bible.get(book, [])
    if not chapters:
        return Passage(reference=ref, valid=False, note="Offline KJV unavailable. Check the Bible files on the booth PC.")
    if not (1 <= chapter <= end <= len(chapters)) or (match["verse"] and not (
            1 <= start <= len(chapters[chapter - 1]) and 1 <= last <= len(chapters[end - 1])
            and (chapter, start) <= (end, last))):
        return Passage(reference=ref, valid=False, note="Check the chapter and verse numbers against the bulletin.")
    result = Passage(reference=ref)
    if not match["verse"]:
        result.note = "Whole chapter cited. Confirm the intended verses with the speaker."
        start, last = 1, len(chapters[chapter - 1])
    if end != chapter:
        result.note = "Crosses chapters. Check both ends of the range in EasyWorship."
    for c in range(chapter, end + 1):
        lines = chapters[c - 1]
        lo = start if c == chapter else 1
        hi = last if c == end else len(lines)
        result.count += hi - lo + 1
        if preview:
            if result.count > 200:
                raise SlideGeneratorError("Preview up to 200 verses at a time. Split this passage.", 422)
            for i in range(lo, hi + 1):
                text = re.sub(r"\{([^}]*)\}", r"\1", lines[i-1]).strip()
                result.verses.append((f"{c}:{i}", text))
    return result


def lookup(reference: str, bible: dict, *, preview=False) -> Passage:
    match = CITATION.fullmatch(reference.strip().rstrip("."))
    if not match:
        raise SlideGeneratorError("Enter one reference, for example Romans 6:6-14.", 422)
    return _resolve(_book(match), int(match["chapter"]), match, bible, preview=preview)


def _segments(text: str):
    """Yield contiguous blocks in extraction order, including unlabelled paragraphs."""
    source = "intro"
    for page, content in enumerate(text.split("\f"), 1):
        lines = []
        for raw in content.splitlines():
            line = " ".join(raw.split())
            heading = HEADING.fullmatch(line.rstrip(" :"))
            next_source = source
            if heading:
                next_source = heading.lastgroup
            elif HYMN.match(line):
                next_source = "hymns"
            elif BOUNDARY.match(line):
                next_source = "stop"
            elif source == "intro" and re.match(r"^1[.)]\s+", line):
                next_source = "prayers"
            elif OTHER_HEADINGS.fullmatch(line.rstrip(" :")) and source != "order":
                key = line.rstrip(" :").casefold().split()[0]
                next_source = {"prayer": "prayers", "confessions": "confessions", "sermon": "sermon",
                               "prophetic": "declaration"}.get(key, "events")
            elif source in {"intro", "stop"} and re.match(r"^(?:sermon |scripture |theme:|title:)", line, re.I):
                next_source = "sermon"
            if next_source != source:
                yield page, SOURCES[source], "\n".join(lines)
                lines = []
                source = next_source
            lines.append(line)
        yield page, SOURCES[source], "\n".join(lines)


def _continuation(block: str, current: re.Match) -> re.Match | None:
    """Distinguish a verse list from the next book, numbered point or time."""
    nxt = CONTINUATION.match(block, current.end())
    if not nxt:
        return None
    tail = block[nxt.end():nxt.end()+40]
    if re.match(r"\s*(?:[AP]\.?M\.?)\b", tail, re.I):
        return None
    if not nxt["chapter"]:
        if re.match(r"\s*(?!and\b)[a-z]", tail, re.I):
            return None
        if "\n" in nxt[0] and re.match(r"[.)]\s+\w", tail):
            return None
    return nxt


def extract(text: str, bible: dict) -> list[Entry]:
    """Extract occurrences, keeping separate copies for distinct source locations."""
    entries = []
    for page, source, block in _segments(text):
        for m in CITATION.finditer(block):
            book, chapter = _book(m), int(m["chapter"])
            # Avoid ordinary words, service times, dates and numbered lists.
            if not m["verse"] and (len(m["book"]) <= 2 and "." not in m[0] or
                                   re.match(r"\s*[-–—:]\s*\d", block[m.end():m.end()+12])):
                continue
            if m["book"] in {"is", "am", "re"} and "." not in m[0]:
                continue
            if re.match(r"\s*(?:[AP]\.?M\.?)\b", block[m.end():m.end()+10], re.I):
                continue
            if re.search(r"(?:^|\s)[123][ \t]+$", block[max(0, m.start()-6):m.start()]):
                continue
            while m:
                if len(entries) >= MAX_ENTRIES:
                    raise SlideGeneratorError("Use a shorter bulletin with at most 500 scripture references.", 422)
                chapter = int(m["chapter"] or chapter)
                passage = _resolve(book, chapter, m, bible)
                entries.append(Entry(**passage.model_dump(), page=page, source=source, original=passage.reference))
                if not m["verse"]:
                    break
                m = _continuation(block, m)
    return entries


_LOCK = threading.Lock()


def _revision(key, data):
    return sha256((key + data).encode()).hexdigest()


def _apply(entries, state, bible):
    indexed = []
    for index, entry in enumerate(entries):
        if index in state.edits:
            value = state.edits[index]
            if not value:
                continue
            entry = Entry(**lookup(value, bible).model_dump(), page=entry.page, source=entry.source,
                          original=entry.original)
        indexed.append((index, entry))
    for i, value in enumerate(state.additions):
        indexed.append((len(entries) + i, Entry(**lookup(value, bible).model_dump(),
                                                source="Added manually", page=0, original="")))
    return indexed


def prepare(request: Prepare, svc: SlideGeneratorService) -> Sheet:
    raw = request.raw_text.replace("\r\n", "\n").replace("\r", "\n").strip(" \t\n")
    if not raw:
        raise SlideGeneratorError("Paste a bulletin or upload a PDF first.", 422)
    bible = {book["name"]: book["chapters"] for book in svc.load_kjv_bible()}
    entries = extract(raw, bible)
    # Include the original references so parser changes cannot reassign saved edits.
    key = sha256((raw + "\0" + "\0".join(e.reference for e in entries)).encode()).hexdigest()
    root = svc.config_manager.data_dir
    path = root / "scripture_prep" / (key + ".json")
    with _LOCK:
        require_local_storage(root, path.parent, path)
        try:
            data = path.read_text(encoding="utf-8") if path.is_file() else ""
            state = Progress.model_validate_json(data) if path.exists() else Progress()
        except (ValidationError, UnicodeError) as exc:
            raise SlideGeneratorError("Saved scripture progress could not be read. Preserve it for recovery.", 503) from exc
        revision = _revision(key, data)
        indexed = _apply(entries, state, bible)
        if request.action != "scan":
            if request.revision != revision:
                raise SlideGeneratorError("This list changed on another device. Refresh it and check your change.", 409)
            if request.action in {"add", "edit"}:
                new = lookup(request.reference, bible)
                if not new.valid:
                    raise SlideGeneratorError(new.note, 422)
            if request.action == "reset":
                state.ready.clear()
            elif request.action == "add":
                if len(indexed) >= MAX_ENTRIES:
                    raise SlideGeneratorError("Use up to 500 references.", 422)
                state.additions.append(new.reference)
            else:
                if request.index is None or request.index >= len(indexed):
                    raise SlideGeneratorError("Choose a reference in this bulletin.", 422)
                pos, item = indexed[request.index]
                if request.action == "mark":
                    if not item.valid:
                        raise SlideGeneratorError("Correct this reference first.", 422)
                    (state.ready.add if request.prepared else state.ready.discard)(item.reference)
                else:
                    value = new.reference if request.action == "edit" else ""
                    if pos < len(entries):
                        state.edits[pos] = value
                    elif value:
                        state.additions[pos - len(entries)] = value
                    else:
                        state.additions.pop(pos - len(entries))
                    if value != item.reference and sum(e.reference == item.reference for _, e in indexed) == 1:
                        state.ready.discard(item.reference)
            data = state.model_dump_json()
            indexed = _apply(entries, state, bible)
            svc._atomic_write_text(path, data)
            revision = _revision(key, data)
        rows = [e for _, e in indexed]
        counts = Counter(e.reference for e in rows)
        for entry in rows:
            entry.repeats = counts[entry.reference]
            entry.prepared = entry.reference in state.ready
        return Sheet(revision=revision, entries=rows, unique=len(counts),
                     prepared=len(state.ready.intersection(counts)))
