"""Offline bulletin evidence and section boundaries. No file or application state."""
from __future__ import annotations

from datetime import date
import re
import textwrap

from app.models import BulletinSection, ServiceDate, SlideItem

MONTHS = "January February March April May June July August September October November December".split()
MONTH = {word.lower(): n for n, name in enumerate(MONTHS, 1) for word in (name, name[:3])}
MONTH["sept"] = 9
DATE = re.compile(
    r"(?<!\w)(?:(\d{1,2})(?:st|nd|rd|th)?\s*([A-Za-z]{3,9})\.?[,]?\s*(20\d{2})"
    r"|(20\d{2})-(\d\d)-(\d\d)|(\d{1,2})/(\d{1,2})/(20\d{2}))(?!\w)", re.I)
CLOCK = r"(?:0?[1-9]|1[0-2]):[0-5]\d\s*[AP]M"
TIME = re.compile(rf"\b{CLOCK}(?:\s*[-–—]\s*{CLOCK})?\b", re.I)
ORDER = re.compile(r"ORDER\s+OF\s+SERVICE\s*:?", re.I)
EVENT = re.compile(r"\b(?:announcements?|events?|conference|outreach|birthday|wedding|funeral|retreat|rehearsal)\b"
                   r"|\d(?:st|nd|rd|th)?\s*(?:[-–—]|to)\s*(?:[A-Za-z]+\.?\s*)?\d{1,2}(?:st|nd|rd|th)?\s*[A-Za-z]", re.I)


def calendar_date(value: str) -> date | None:
    """Require a complete real date. Numeric dates follow Ghanaian day/month order."""
    m = DATE.fullmatch(value.strip())
    if not m:
        return None
    try:
        if m[1]:
            return date(int(m[3]), MONTH[m[2].lower()], int(m[1]))
        if m[4]:
            return date(int(m[4]), int(m[5]), int(m[6]))
        return date(int(m[9]), int(m[8]), int(m[7]))
    except (ValueError, KeyError):
        return None


def candidate(line: str, evidence: str, strong: bool = False) -> ServiceDate | None:
    if len(line) > 180 or EVENT.search(line):
        return None
    matches = list(DATE.finditer(line))
    if len(matches) != 1:
        return None
    m = matches[0]
    day = calendar_date(m[0])
    if not day:
        return None
    prefix = line[:m.start()].strip(" ,.-–—:")
    if prefix and not re.fullmatch(
        r"(?:sun(?:day)?|mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|thu(?:rsday)?|fri(?:day)?|sat(?:urday)?|"
        r"(?:[a-z ]{0,40}service(?: date)?|date|sunday worship))", prefix, re.I):
        return None
    suffix = "th" if 11 <= day.day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day.day % 10, "th")
    time = TIME.search(line[m.end():])
    weekdays = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
    if prefix[:3].lower() in weekdays and prefix[:3].lower() != weekdays[day.weekday()]:
        strong = False
        evidence = "The weekday and date disagree. Check the bulletin."
    if m[7] and day.day <= 12:
        strong = False
        evidence = "Check the numeric date. Day comes before month."
    return ServiceDate(iso=day.isoformat(), display=f"{day.day}{suffix} {MONTHS[day.month-1]}, {day.year}",
                       time=time[0] if time else "", confidence="high" if strong else "review", evidence=evidence)


class FirstPage:
    """Keep positions per request. PDF text streams can list other columns first."""

    def __init__(self):
        self.runs: list[tuple[float, float, str]] = []

    def visit(self, text, cm, tm, font, size):
        if text.strip() and len(self.runs) < 15000:
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            self.runs.append((x, y, text.strip()))

    def above_order(self) -> list[ServiceDate]:
        found = []
        anchors = [(x, y) for x, y, s in self.runs if ORDER.fullmatch(s)]
        for left, base in anchors[:12]:
            # Allow superscript ordinals and dates split into individual glyphs.
            nearby = sorted((y, x, s) for x, y, s in self.runs
                            if left - 48 <= x < left + 205 and 4 < y - base <= 50)
            if not nearby:
                continue
            row = sorted((x, s) for y, x, s in nearby if y - nearby[0][0] <= 5)
            line = "".join(s for x, s in row)
            hit = candidate(line, "Page 1 · Above Order of Service", True)
            if hit:
                found.append(hit)
        return found


def detect_date(raw: str, page: FirstPage | None = None) -> ServiceDate:
    first = [s.strip() for s in raw.partition("\f")[0].splitlines() if s.strip()]
    exact = page.above_order() if page else []
    if not exact:
        for i, line in enumerate(first):
            if i and ORDER.fullmatch(line):
                if i >= 2 and EVENT.search(first[i-2]) and not TIME.search(first[i-1]):
                    continue
                hit = candidate(first[i-1], "Above Order of Service", page is None)
                if hit:
                    exact.append(hit)
    if exact:
        if len({(v.iso, v.time) for v in exact}) == 1:
            return exact[0]
        return ServiceDate(evidence="Multiple services found. Enter the date for this service.")
    possible = {}
    for line in first:
        if re.match(r"^(?:current events|announcements?|sermon of the week|order of service|weekday meetings)\b", line, re.I):
            break
        hit = candidate(line, "Possible service date. Check it against the bulletin.")
        if hit:
            possible[hit.iso] = hit
    return next(iter(possible.values())) if len(possible) == 1 else ServiceDate()


# Match whole headings only. A bullet mentioning the sermon is not the sermon block.
HEADERS = {
    "order": r"ORDER OF SERVICE",
    "sermon": r"SERMON OF THE WEEK",
    "vision": r"(?:CHURCH )?VISION\s*(?:/|AND|&)\s*MANDATE",
    "declaration": r"PROPHEC?TIC DECLARATIONS?",
    "events": r"CURRENT EVENTS|ANNOUNCEMENTS",
    "hymns": r"CONGREGATIONAL\s*\(?(?:SONGS?|HYMNS?)\)?",
    "prayers": r"PRAYER POINTS FOR THE WEEK",
    "confessions": r"CONFESSIONS FOR THE WEEK",
    "stop": r"OUR SLOGAN|WEEKDAY MEETINGS|INTERNATIONAL PRAYER HOUSE CHAPEL|A WARFARE PRAYER.*",
}
HEADING = re.compile("|".join(f"(?P<{name}>{rx})" for name, rx in HEADERS.items()), re.I)
HYMN = re.compile(r"^(?:\d{1,2}(?:ST|ND|RD|TH)?\s*)?(?:SONG|HYMN)(?:\s+\d+)?\s*:\s*(.+)$", re.I)
BULLET = re.compile(r"^(?:[➢•➤▪*-]|\d{1,2}[.)])\s*")


def blocks(text: str) -> dict[str, list[str]]:
    chunks: dict[str, list[str]] = {}
    key = "intro"
    for line in text.splitlines():
        line = line.strip()
        heading = HEADING.fullmatch(line.rstrip(" :"))
        if heading:
            key = heading.lastgroup
            line = ""
        elif HYMN.match(line):
            key = "hymns"
        chunks.setdefault(key, []).append(line)
    return chunks


def listed(lines: list[str]) -> list[str]:
    if not any(BULLET.match(line) for line in lines):
        return [line for line in lines if line]
    entries = []
    for line in lines:
        if not line:
            continue
        if BULLET.match(line) or not entries:
            entries.append(BULLET.sub("", line))
        else:
            entries[-1] += " " + line
    return entries


def reading_pages(name: str, lines: list[str], limit: int) -> list[SlideItem]:
    pages = []
    group = []
    for line in lines:
        for piece in textwrap.wrap(line, width=limit, break_on_hyphens=False):
            if len(group) >= 4 or len("\n".join(group + [piece])) > limit:
                pages.append("\n".join(group))
                group = []
            group.append(piece)
    if group:
        pages.append("\n".join(group))
    return [SlideItem(type="reading", title=name, body=body) for body in pages]


def hymn_words(lines: list[str]) -> str:
    """Expand only explicit repeat cues when one complete refrain is available."""
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines).strip())
    refrain = re.findall(r"(?im)^(?:refrain|chorus):[ \t]*\n([^\n]+(?:\n[^\n]+)*)", text)
    if len(refrain) == 1 and not re.search(r"(?m)^(?:\d+[.)]|\()", refrain[0]):
        pattern = r"(?im)^\((?:refrain|chorus)\)$"
        if len(refrain[0]) * len(re.findall(pattern, text)) + len(text) <= 30000:
            text = re.sub(pattern, lambda m: "\n" + refrain[0], text)
    return text


def optional_sections(parts: dict[str, list[str]], limit: int) -> list[BulletinSection]:
    result = []
    limit = min(limit, 210)
    for key, name in [("order", "Order of service"), ("vision", "Vision & mandate"),
                      ("declaration", "Prophetic declaration"), ("events", "Announcements")]:
        lines = parts.get(key, [])
        if key == "declaration":
            lines = [" ".join(p.split()) for p in re.split(r"\n{2,}", "\n".join(lines))]
        elif key in {"events", "vision"}:
            lines = [" ".join(p.split()) for p in re.split(r"\n{2,}|\n(?=\d+[.)] )", "\n".join(lines))]
        else:
            entries = listed(lines)
            lines = [f"{i}. {s}" for i, s in enumerate(entries, 1)]
        pages = reading_pages(name, lines, limit)
        if pages:
            result.append(BulletinSection(name=name, slides=pages))

    songs: list[tuple[str, list[str]]] = []
    for line in parts.get("hymns", []):
        match = HYMN.match(line)
        if match:
            songs.append((match[1].strip(), []))
        elif songs:
            songs[-1][1].append(line)
    for title, words in songs:
        hymn = hymn_words(words)
        if hymn:
            pages = []
            for stanza in hymn.split("\n\n"):
                lines = [s for s in stanza.splitlines() if s.casefold() not in ("refrain:", "chorus:")]
                pages.extend(reading_pages(title, lines, limit))
            if pages:
                result.append(BulletinSection(name=title, hymn=hymn, slides=pages))
    return result
