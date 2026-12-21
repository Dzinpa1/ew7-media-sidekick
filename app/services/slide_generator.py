"""IPHC Order-of-Service Slide Generator Service (V1.1 Migration).

Preserves exact Tahoma glyph-width sizing, deep XML template cloning, offline KJV
scripture lookup, split-word repair, and corrections.txt rules from
/reference_v1_1/iphc_slide_generator.py while externalizing configuration to /data/.
"""

from __future__ import annotations

import copy
import io
import json
import logging
import os
import re
import shutil
import textwrap
import threading
import uuid
import zipfile
from pathlib import Path
from typing import Any

import pypdf
from lxml import etree
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Inches
from pydantic import ValidationError

from app.config import PROJECT_ROOT, ConfigManager, require_local_storage
from app.services.bulletin import FirstPage, blocks, calendar_date, detect_date, optional_sections
from app.models import (
    BulletinSection,
    ServiceDate,
    CorrectionRule,
    CorrectionsResponse,
    ExportOptions,
    SlideConfig,
    SlideGenerateRequest,
    SlideGenerateResponse,
    SlideItem,
    SlidePreviewRequest,
    SlidePreviewResponse,
    SlideTemplateInfo,
    SlideTemplatesResponse,
)
from app.services.media_engine import atomic_deliver as deliver_template, sanitize_filename
from app.services.exports import ExportStore, SlideGeneratorError, atomic_deliver

logger = logging.getLogger(__name__)

DEFAULT_TEMPLATE_FILENAME = "IPHC_Prayer_Points_6_Slides_New Template.pptx"
REQUIRED_PROTOTYPE_STYLES = (
    "title",
    "heading_points",
    "point",
    "heading_confessions",
    "confession",
)

LINE_K = 1.207  # Tahoma natural line-height factor (tuned on IPHC template)

# Tahoma glyph width tables (ASCII 32..126, in em)
_W_BOLD = [
    0.293, 0.343, 0.489, 0.818, 0.637, 1.199, 0.781, 0.275, 0.454, 0.454,
    0.637, 0.818, 0.312, 0.431, 0.312, 0.577, 0.637, 0.637, 0.637, 0.637,
    0.637, 0.637, 0.637, 0.637, 0.637, 0.637, 0.363, 0.363, 0.818, 0.818,
    0.818, 0.566, 0.92, 0.685, 0.686, 0.667, 0.757, 0.615, 0.581, 0.745,
    0.764, 0.483, 0.5, 0.696, 0.572, 0.893, 0.771, 0.77, 0.657, 0.77,
    0.726, 0.633, 0.612, 0.739, 0.675, 1.028, 0.685, 0.67, 0.623, 0.454,
    0.577, 0.454, 0.818, 0.637, 0.546, 0.599, 0.632, 0.527, 0.629, 0.594,
    0.382, 0.629, 0.64, 0.302, 0.363, 0.603, 0.302, 0.954, 0.64, 0.617,
    0.629, 0.629, 0.434, 0.515, 0.416, 0.64, 0.579, 0.89, 0.604, 0.576,
    0.503, 0.623, 0.637, 0.623, 0.818,
]
_W_REG = [
    0.312, 0.332, 0.401, 0.728, 0.546, 0.977, 0.674, 0.211, 0.383, 0.383,
    0.546, 0.728, 0.303, 0.363, 0.303, 0.382, 0.546, 0.546, 0.546, 0.546,
    0.546, 0.546, 0.546, 0.546, 0.546, 0.546, 0.354, 0.354, 0.728, 0.728,
    0.728, 0.474, 0.909, 0.6, 0.589, 0.601, 0.678, 0.561, 0.521, 0.667,
    0.675, 0.373, 0.417, 0.588, 0.498, 0.771, 0.667, 0.708, 0.551, 0.708,
    0.621, 0.557, 0.584, 0.656, 0.597, 0.902, 0.581, 0.576, 0.559, 0.383,
    0.382, 0.383, 0.728, 0.546, 0.546, 0.525, 0.553, 0.461, 0.553, 0.526,
    0.318, 0.553, 0.558, 0.229, 0.282, 0.498, 0.229, 0.84, 0.558, 0.543,
    0.553, 0.553, 0.36, 0.446, 0.334, 0.558, 0.498, 0.742, 0.495, 0.498,
    0.444, 0.48, 0.382, 0.48, 0.728,
]

BIBLE_BOOKS: dict[str, str] = {
    "gen": "Genesis", "ex": "Exodus", "exo": "Exodus", "lev": "Leviticus",
    "num": "Numbers", "deut": "Deuteronomy", "deu": "Deuteronomy", "dt": "Deuteronomy",
    "josh": "Joshua", "jos": "Joshua", "judg": "Judges", "judges": "Judges", "jdg": "Judges",
    "ruth": "Ruth", "1 sam": "1 Samuel", "1sam": "1 Samuel", "i sam": "1 Samuel",
    "2 sam": "2 Samuel", "2sam": "2 Samuel", "ii sam": "2 Samuel",
    "1 kgs": "1 Kings", "1 kings": "1 Kings", "2 kgs": "2 Kings", "2 kings": "2 Kings",
    "1 chr": "1 Chronicles", "1 chron": "1 Chronicles", "2 chr": "2 Chronicles",
    "2 chron": "2 Chronicles", "ezra": "Ezra", "neh": "Nehemiah", "esth": "Esther",
    "job": "Job", "ps": "Psalms", "psa": "Psalms", "psalm": "Psalms", "psalms": "Psalms",
    "prov": "Proverbs", "pro": "Proverbs", "eccl": "Ecclesiastes", "ecc": "Ecclesiastes",
    "song": "Song of Solomon", "isa": "Isaiah", "is": "Isaiah", "jer": "Jeremiah",
    "lam": "Lamentations", "ezek": "Ezekiel", "eze": "Ezekiel", "dan": "Daniel",
    "hos": "Hosea", "joel": "Joel", "amos": "Amos", "obad": "Obadiah", "jonah": "Jonah",
    "mic": "Micah", "nah": "Nahum", "hab": "Habakkuk", "zeph": "Zephaniah",
    "zep": "Zephaniah", "hag": "Haggai", "zech": "Zechariah", "zec": "Zechariah",
    "mal": "Malachi", "matt": "Matthew", "mat": "Matthew", "mt": "Matthew",
    "mk": "Mark", "mark": "Mark", "lk": "Luke", "luke": "Luke", "jn": "John",
    "john": "John", "acts": "Acts", "rom": "Romans", "1 cor": "1 Corinthians",
    "1cor": "1 Corinthians", "2 cor": "2 Corinthians", "2cor": "2 Corinthians",
    "gal": "Galatians", "eph": "Ephesians", "phil": "Philippians", "php": "Philippians",
    "col": "Colossians", "1 thess": "1 Thessalonians", "2 thess": "2 Thessalonians",
    "1 tim": "1 Timothy", "2 tim": "2 Timothy", "tit": "Titus", "phlm": "Philemon",
    "heb": "Hebrews", "jas": "James", "james": "James", "1 pet": "1 Peter",
    "2 pet": "2 Peter", "1 jn": "1 John", "1 john": "1 John", "2 jn": "2 John",
    "2 john": "2 John", "3 jn": "3 John", "3 john": "3 John", "jude": "Jude",
    "rev": "Revelation", "re": "Revelation", "psm": "Psalms", "pss": "Psalms", "prv": "Proverbs",
    "sol": "Song of Solomon", "sos": "Song of Solomon", "songs": "Song of Solomon",
    "1 co": "1 Corinthians", "2 co": "2 Corinthians", "1 th": "1 Thessalonians", "2 th": "2 Thessalonians",
    "1 ti": "1 Timothy", "2 ti": "2 Timothy", "1 pe": "1 Peter", "2 pe": "2 Peter", "1 jo": "1 John",
    "2 jo": "2 John", "3 jo": "3 John", "1 sa": "1 Samuel", "2 sa": "2 Samuel", "1 ki": "1 Kings",
    "2 ki": "2 Kings", "1 ch": "1 Chronicles", "2 ch": "2 Chronicles", "mrk": "Mark", "luk": "Luke",
    "jhn": "John", "act": "Acts", "gn": "Genesis", "nm": "Numbers", "lv": "Leviticus",
    "dn": "Daniel", "hb": "Habakkuk", "ro": "Romans", "ga": "Galatians", "ep": "Ephesians",
    "jm": "James", "jud": "Jude", "ob": "Obadiah", "na": "Nahum", "zp": "Zephaniah", "zc": "Zechariah",
    "ml": "Malachi", "est": "Esther", "ne": "Nehemiah", "ec": "Ecclesiastes", "la": "Lamentations",
    "joe": "Joel", "am": "Amos", "jon": "Jonah", "mi": "Micah", "phm": "Philemon",
}

_ORDINALS = {
    "i": "1", "ii": "2", "iii": "3",
    "1st": "1", "2nd": "2", "3rd": "3",
    "first": "1", "second": "2", "third": "3",
    "1": "1", "2": "2", "3": "3",
}
_FULL_BOOKS = sorted(set(BIBLE_BOOKS.values()))

CORRECTIONS_HELP = """# Fixes applied to the text taken from the bulletin or pasted order of service.
# One fix per line, written as:   wrong text => right text
# Lines starting with # are ignored. Matching is exact (capital letters matter).
# Examples (remove the # to switch one on):
# 2. perfect redemption => 2. O perfect redemption
# pattern of job => pattern of Job
"""

_ABBR = (
    r"\b(Int|Prov|Sam|Deut|Zeph|Jn|Eph|Rom|Col|Matt|Isa|Acts|Judg|No|St|Mr|Mrs|Dr|"
    r"Gen|Ex|Lev|Num|Ps|Jer|Heb|Rev|Cor|Phil|Thess|Tim|Pet)\."
)
_LABEL_RE = re.compile(r"^[A-Za-z][A-Za-z .]{1,24}:")


# --------------------------------------------------------------------------
# Tahoma Text Measuring Helpers (Exact Legacy Parity)
# --------------------------------------------------------------------------


def _char_w(ch: str, table: list[float]) -> float:
    o = ord(ch)
    if 32 <= o <= 126:
        return table[o - 32]
    return 0.5


def text_w(s: str, table: list[float]) -> float:
    return sum(_char_w(c, table) for c in s)


def count_lines(text: str, width_in: float, size_pt: float, table: list[float] = _W_BOLD) -> int:
    """Number of wrapped lines `text` takes in a box `width_in` wide."""
    max_w = width_in * 72.0 / size_pt / 1.12
    space = _char_w(" ", table)
    n = 0
    for para in text.split("\n"):
        n += 1
        cur = 0.0
        for word in para.split():
            ww = text_w(word, table)
            if cur == 0:
                cur = ww
            elif cur + space + ww <= max_w:
                cur += space + ww
            else:
                n += 1
                cur = ww
    return n


def fit_size(
    paragraphs: list[str],
    width_in: float,
    height_in: float,
    sizes: list[float],
    lnspc: float,
    table: list[float] = _W_BOLD,
    gap_pt: float = 0.0,
) -> float:
    """Largest size from `sizes` (descending) at which text fits the box."""
    for sz in sizes:
        lines = sum(count_lines(p, width_in, sz, table) for p in paragraphs)
        total = lines * sz * lnspc * LINE_K + gap_pt * max(0, len(paragraphs) - 1)
        if total <= height_in * 72.0:
            return sz
    return sizes[-1]


def size_range(hi: int | float, lo: int | float) -> list[float]:
    hi_i = int(round(hi))
    lo_i = int(round(lo))
    if hi_i < lo_i:
        hi_i, lo_i = lo_i, hi_i
    return [float(s) for s in range(hi_i, lo_i - 1, -1)]


# --------------------------------------------------------------------------
# Scripture Reference Normalization & Offline KJV Lookup
# --------------------------------------------------------------------------


def _book_from_abbrev(num: str, name: str) -> str | None:
    key = (num + " " if num else "") + name.lower()
    if key in BIBLE_BOOKS:
        return BIBLE_BOOKS[key]
    for full in _FULL_BOOKS:
        low = full.lower()
        if num and not low.startswith(num + " "):
            continue
        if not num and low[0].isdigit():
            continue
        base = low.split(" ", 1)[1] if low[0].isdigit() else low
        if len(name) >= 2 and base.startswith(name.lower()):
            cands = [
                f
                for f in _FULL_BOOKS
                if (f.lower().split(" ", 1)[-1] if f[0].isdigit() else f.lower()).startswith(name.lower())
                and (not num or f.lower().startswith(num + " "))
            ]
            if len(cands) == 1:
                return cands[0]
    return None


def normalize_reference(raw_ref: str) -> str:
    """'Ps.91:11-12', 'I Cor. 15:58' -> 'Psalms 91:11-12', '1 Corinthians 15:58'."""
    ref = raw_ref.strip("()[] .;_")
    ref = re.sub(r"\s+", " ", ref)
    m = re.match(
        r"^(?:(1st|2nd|3rd|first|second|third|[123])\s*\.?\s*|(III|II|I)(?:\s+|\.\s*))?([A-Za-z]+)\.?\s*(\d+.*)$",
        ref,
        re.IGNORECASE,
    )
    if not m:
        return ref
    num = _ORDINALS.get((m.group(1) or m.group(2) or "").lower(), "")
    name, rest = m.group(3), m.group(4)
    book = _book_from_abbrev(num, name)
    if book is None and num:
        book = _book_from_abbrev("", num + name)
    if book is None:
        book = ((num + " ") if num else "") + name.title()
    rest = re.sub(r"\s*:\s*", ":", rest)
    rest = re.sub(r"\s*[-\u2013\u2014]\s*", "-", rest)
    return f"{book} {rest}"


def lookup_in_bible_data(reference: str, bible_data: list[dict[str, Any]]) -> str:
    """Resolve a normalized reference against loaded KJV JSON data."""
    if not bible_data:
        return ""
    m = re.match(r"^(.+?)\s+(\d+):(.+)$", reference.strip())
    if not m:
        return ""
    book_name = m.group(1).strip().lower()
    if book_name == "psalm":
        book_name = "psalms"
    if len(m.group(2)) > 3 or len(m.group(3)) > 120:
        return ""
    chap_idx = int(m.group(2)) - 1
    spec = m.group(3).strip()

    for book in bible_data:
        if str(book.get("name", "")).lower() != book_name:
            continue
        chapters = book.get("chapters", [])
        if not (0 <= chap_idx < len(chapters)):
            return ""
        verses = chapters[chap_idx]
        out: list[str] = []

        for part in spec.split(","):
            match = re.fullmatch(r"\s*(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?\s*", part)
            if not match:
                return ""
            start = int(match[1])
            end = int(match[2] or match[1])
            if not 1 <= start <= end <= len(verses):
                return ""
            for verse in verses[start-1:end]:
                out.append(re.sub(r"\{([^}]*)\}", r"\1", str(verse)).strip())
        return " ".join(out)
    return ""


# --------------------------------------------------------------------------
# Text Cleaning, Corrections & Chunking Helpers
# --------------------------------------------------------------------------


# A comma can also separate verse numbers in one chapter (John 3:16,18).
REF_BREAK = re.compile(r";\s*|,\s*(?=(?:(?:[123]|I{1,3})\s*)?[A-Za-z])")
INLINE = re.compile(r"(?<!\w)(?:(?:[123]|I{1,3})\s+)?[A-Za-z]{2,20}\.?\s*\d{1,3}:\d{1,3}(?:[-–]\d{1,3})?\b")


def references(value: str) -> list[str]:
    return [normalize_reference(p) for p in REF_BREAK.split(value) if p.strip()]


def inline_references(value: str) -> list[str]:
    return [ref for m in INLINE.finditer(value) if (ref := normalize_reference(m[0])).rsplit(" ", 1)[0] in _FULL_BOOKS]


def parse_corrections_text(raw_text: str) -> list[CorrectionRule]:
    """Parse active wrong => right rules from corrections.txt text."""
    rules: list[CorrectionRule] = []
    for line in (raw_text or "").splitlines():
        cleaned = line.rstrip("\r\n")
        if cleaned.strip() and not cleaned.lstrip().startswith("#") and "=>" in cleaned:
            wrong, right = cleaned.split("=>", 1)
            if wrong.strip():
                rules.append(CorrectionRule(wrong=wrong.strip(), right=right.strip()))
    return rules


def repair_split_words(text: str, vocab: set[str]) -> str:
    if not vocab:
        return text
    tokens = text.split(" ")
    out: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if i + 1 < len(tokens):
            a = t
            m = re.match(r"^([A-Za-z]+)([^A-Za-z]*)$", tokens[i + 1])
            if a.isalpha() and m:
                b, tail = m.group(1), m.group(2)
                la, lb, lj = a.lower(), b.lower(), (a + b).lower()
                if lj in vocab and (la not in vocab or lb not in vocab):
                    out.append(a + b + tail)
                    i += 2
                    continue
        out.append(t)
        i += 1
    return " ".join(out)


def clean_line(
    text: str,
    *,
    vocab: set[str],
    rules: list[CorrectionRule],
    matched_rules: set[str] | None = None,
) -> str:
    text = text.replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"')
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"(\w) ?' ?(s|ll|re|ve|d|t|m)\b", r"\1'\2", text)
    text = re.sub(r"s ' (?=[A-Z])", "s' ", text)
    text = re.sub(r"(\w) +-(?=\w)", r"\1-", text)
    text = re.sub(r"(?<=\w)- +(?=[a-z])", "-", text)
    text = re.sub(r"\bI'II\b", "I'll", text)
    text = re.sub(r"(?<=[a-z]) s(?=[ ,.;:!?]|$)", "s", text)
    text = repair_split_words(text, vocab)
    for pat, repl in (
        (r"\bpattern of job\b", "pattern of Job"),
        (r"\brenew hunger\b", "renewed hunger"),
        (r"\bfire l once\b", "fire I once"),
    ):
        text = re.sub(pat, repl, text)
    text = text.strip()
    for rule in rules:
        if rule.wrong in text:
            if len(text) + text.count(rule.wrong) * (len(rule.right) - len(rule.wrong)) > 12000:
                raise SlideGeneratorError("A line is too long after corrections. Split it or check the rules.", 422)
            text = text.replace(rule.wrong, rule.right)
            if matched_rules is not None:
                matched_rules.add(f"{rule.wrong} => {rule.right}")
    return text


def norm_par(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([,.;:?!])", r"\1", text)
    return text


def split_sentences(text: str) -> list[str]:
    protected = re.sub(_ABBR, r"\1<DOT>", text)
    parts = re.split(r"(?<=[.?!])\s+(?=[\"'A-Z0-9(])", protected)
    return [p.replace("<DOT>", ".").strip() for p in parts if p.strip()]


def chunk_sentences(sentences: list[str], max_chars: int) -> list[str]:
    chunks: list[str] = []
    for sentence in sentences:
        for part in textwrap.wrap(sentence, max_chars, break_on_hyphens=False):
            if chunks and len(chunks[-1]) + 1 + len(part) <= max_chars:
                chunks[-1] += " " + part
            else:
                chunks.append(part)
    return chunks


def smart_title(text: str) -> str:
    small = {"a", "an", "the", "and", "but", "or", "for", "nor", "on", "at", "to", "by", "in", "of", "up", "as"}
    words = text.strip().lower().split()
    return " ".join(w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def tidy_refs(line: str) -> str:
    label, _, refs = line.partition(":")
    parts = re.split(r",\s*(?=(?:[123I]{1,3}\s*)?[A-Za-z]+\.?\s+\d)", refs.strip())
    norm = [re.sub(r"(?<=\d)\s*-\s*(?=\d)", "–", normalize_reference(p)) for p in parts if p.strip()]
    return f"{label.strip()}: " + ", ".join(norm)


def parse_sermon_section(full: str) -> tuple[str | None, list[str], tuple[int, int] | None]:
    """Parse 'SERMON OF THE WEEK' block -> (title, [details], span)."""
    m = re.search(
        r"(?mi)^[ \t]*SERMON OF THE WEEK[ \t]*\n(.*?)"
        r"(?=\n[ \t]*\n[ \t]*\d+\.\s+|^[ \t]*INTERNATIONAL PRAYER HOUSE CHAPEL|^[ \t]*A WARFARE PRAYER|"
        r"^[ \t]*(?:PRAYER POINTS FOR THE WEEK|CONFESSIONS FOR THE WEEK|CURRENT EVENTS|ANNOUNCEMENTS|"
        r"PROPHEC?TIC DECLARATION|VISION\s*/|CONGREGATIONAL\s*\(?[SH]|ORDER OF SERVICE)|\Z)",
        full,
        re.DOTALL,
    )
    if not m:
        return None, [], None

    lines = [ln.strip() for ln in m.group(1).splitlines() if ln.strip()]
    items: list[list[str]] = []
    for ln in lines:
        nm = re.match(r"^\d+[.)]\s*(.*)$", ln)
        if nm:
            items.append([nm.group(1)])
        elif items and not re.match(r"^[A-Za-z][A-Za-z ]{2,24}:\s*\S", ln):
            items[-1].append(ln)
        else:
            items.append([ln])

    title: str | None = None
    details: list[str] = []
    for it in items:
        first = it[0]
        tm = re.match(r"(?i)^title\s*:\s*(.*)$", first)
        if tm and title is None:
            title = smart_title(tm.group(1))
            if len(it) > 1:
                details.append(" ".join(it[1:]))
        elif re.match(r"^[A-Za-z][A-Za-z ]{2,24}:\s*\S", first):
            line = " ".join(it)
            if line.lower().startswith("scripture"):
                line = tidy_refs(line)
            if line.lower().startswith("date:"):
                line = "Event dates: " + line.partition(":")[2].strip()
            details.append(line)
        elif title is None:
            title = smart_title(first)
            details.extend(it[1:])
        else:
            details.append(" ".join(it))
    return title, details, m.span()


# --------------------------------------------------------------------------
# PowerPoint Template Cloning & Filling Helpers (Exact Legacy Parity)
# --------------------------------------------------------------------------


def _text_shapes(slide: Any) -> list[Any]:
    return sorted(
        [s for s in slide.shapes if s.has_text_frame and s.text_frame.text.strip()],
        key=lambda s: s.top,
    )


def _paras(shape: Any) -> list[Any]:
    return shape._element.find(qn("p:txBody")).findall(qn("a:p"))


def find_prototypes(prs: Any) -> dict[str, Any]:
    protos: dict[str, Any] = {}
    for s in prs.slides:
        shs = _text_shapes(s)
        texts = " | ".join(sh.text_frame.text.strip() for sh in shs).upper()
        has_rule = any(
            sh.shape_type == 1 and not (sh.has_text_frame and sh.text_frame.text.strip())
            for sh in s.shapes
        )
        if "FOR THE WEEK" in texts and "PRAYER POINTS" in texts:
            protos.setdefault("heading_points", s)
        elif "FOR THE WEEK" in texts and "CONFESSIONS" in texts:
            protos.setdefault("heading_confessions", s)
        elif has_rule and len(shs) >= 2:
            protos.setdefault("title", s)
        elif len(shs) == 2 and len(_paras(shs[1])) >= 2:
            protos.setdefault("point", s)
        elif len(shs) == 1:
            protos.setdefault("confession", s)
    return protos


def validate_template_file(template_path: Path) -> tuple[bool, list[str]]:
    """Verify a .pptx file opens cleanly and provides all required IPHC prototype styles."""
    if not template_path.is_file() or template_path.suffix.lower() != ".pptx":
        return False, list(REQUIRED_PROTOTYPE_STYLES)
    try:
        with zipfile.ZipFile(template_path) as archive:
            files = archive.infolist()
            if len(files) > 2500 or sum(f.file_size for f in files) > 100 * 1024**2:
                return False, ["template exceeds size limits"]
            names = {f.filename.casefold() for f in files}
            if len(names) != len(files):
                return False, ["duplicate template parts"]
            if any(name.endswith(("vbaproject.bin", ".exe")) or
                   name.startswith(("ppt/activex/", "ppt/embeddings/")) for name in names):
                return False, ["active content"]
            parser = etree.XMLParser(no_network=True, resolve_entities=False)
            for part in files:
                if not part.filename.casefold().endswith(".rels"):
                    continue
                rels = etree.fromstring(archive.read(part), parser)
                if rels.getroottree().docinfo.doctype:
                    return False, ["unsupported template relationships"]
                for rel in rels:
                    target = rel.get("Target", "").strip()
                    if (rel.get("TargetMode", "").casefold() == "external"
                            or target.startswith(("//", "\\")) or ":" in target):
                        return False, ["external links. Embed pictures and remove links before uploading"]
        prs = Presentation(str(template_path))
        protos = find_prototypes(prs)
    except Exception:
        return False, list(REQUIRED_PROTOTYPE_STYLES)
    missing = [style for style in REQUIRED_PROTOTYPE_STYLES if style not in protos]
    return len(missing) == 0, missing


def clone_slide(prs: Any, proto: Any) -> Any:
    new = prs.slides.add_slide(proto.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    cSld = new._element.find(qn("p:cSld"))
    bg = proto._element.find(qn("p:cSld")).find(qn("p:bg"))
    if bg is not None:
        nbg = copy.deepcopy(bg)
        for blip in nbg.iter(qn("a:blip")):
            rid = blip.get(qn("r:embed"))
            if rid:
                part = proto.part.related_part(rid)
                blip.set(qn("r:embed"), new.part.relate_to(part, RT.IMAGE))
        cSld.insert(0, nbg)
    tree = new.shapes._spTree
    for el in proto.shapes._spTree:
        if el.tag in (qn("p:sp"), qn("p:pic"), qn("p:grpSp"), qn("p:cxnSp")):
            shape = copy.deepcopy(el)
            for blip in shape.iter(qn("a:blip")):
                rid = blip.get(qn("r:embed"))
                if rid:
                    blip.set(qn("r:embed"), new.part.relate_to(proto.part.related_part(rid), RT.IMAGE))
            tree.append(shape)
    return new


def _set_sz(el: Any, size_pt: float | None) -> None:
    if el is not None and size_pt:
        el.set("sz", str(int(round(size_pt * 100))))


def _fill_paragraph(p: Any, text: str, size: float | None = None, lnspc: float | None = None) -> None:
    runs = p.findall(qn("a:r"))
    for extra in runs[1:]:
        p.remove(extra)
    for br in p.findall(qn("a:br")):
        p.remove(br)
    if not runs or runs[0].find(qn("a:t")) is None:
        raise SlideGeneratorError("Template has an empty paragraph. Restore the IPHC prototype text.")
    r = runs[0]
    r.find(qn("a:t")).text = text
    if r.find(qn("a:rPr")) is None:
        r.insert(0, r.makeelement(qn("a:rPr"), {}))
    rpr = r.find(qn("a:rPr"))
    if rpr is not None and "err" in rpr.attrib:
        del rpr.attrib["err"]
    _set_sz(rpr, size)
    _set_sz(p.find(qn("a:endParaRPr")), size)
    if lnspc is not None:
        el = p.find(qn("a:pPr") + "/" + qn("a:lnSpc") + "/" + qn("a:spcPct"))
        if el is not None:
            el.set("val", str(int(lnspc * 100000)))


def set_paragraphs(shape: Any, items: list[Any], size: float | None = None, template_index: int = 0) -> None:
    txBody = shape._element.find(qn("p:txBody"))
    paras = txBody.findall(qn("a:p"))
    proto_p = copy.deepcopy(paras[min(template_index, len(paras) - 1)])
    for p in paras:
        txBody.remove(p)
    for it in items:
        if isinstance(it, str):
            text, sz, ls = it, size, None
        else:
            padded = tuple(it) + (None, None, None)
            text, sz, ls = padded[0], padded[1], padded[2]
        p = copy.deepcopy(proto_p)
        _fill_paragraph(p, text, sz if sz else size, ls)
        txBody.append(p)


def set_box(
    shape: Any,
    x: float | None = None,
    y: float | None = None,
    w: float | None = None,
    h: float | None = None,
    anchor: str | None = None,
    insets: float | None = None,
) -> None:
    if x is not None:
        shape.left = Inches(x)
    if y is not None:
        shape.top = Inches(y)
    if w is not None:
        shape.width = Inches(w)
    if h is not None:
        shape.height = Inches(h)
    bodyPr = shape._element.find(qn("p:txBody")).find(qn("a:bodyPr"))
    if anchor:
        bodyPr.set("anchor", anchor)
    if insets is not None:
        bodyPr.set("lIns", str(int(insets * 914400)))
        bodyPr.set("rIns", str(int(insets * 914400)))
    for tag in ("a:spAutoFit", "a:normAutofit", "a:noAutofit"):
        for e in bodyPr.findall(qn(tag)):
            bodyPr.remove(e)
    bodyPr.append(bodyPr.makeelement(qn("a:noAutofit"), {}))


def _lnspc(shape: Any, default: float = 1.0) -> float:
    p = _paras(shape)[0]
    el = p.find(qn("a:pPr") + "/" + qn("a:lnSpc") + "/" + qn("a:spcPct"))
    return int(el.get("val")) / 100000.0 if el is not None else default


def _lines(texts: list[str], w: float, sz: float, table: list[float] = _W_BOLD) -> int:
    return sum(count_lines(t, w, sz, table) for t in texts)


def _rule_colour(slide: Any) -> str:
    for sh in slide.shapes:
        if not (sh.has_text_frame and sh.text_frame.text.strip()):
            for c in sh._element.iter(qn("a:srgbClr")):
                val = c.get("val")
                if val:
                    return str(val)
    return "F59E0B"


def plan_subtitle(slide_item: SlideItem, accent: str, config: SlideConfig) -> list[tuple[Any, ...]]:
    light = config.light_color.lstrip("#")
    muted = config.muted_color.lstrip("#")
    lines: list[str] = []
    for x in slide_item.details:
        x = re.sub(r"(\d{1,2}:\d{2}\s*[AaPp][Mm])\s+(?=\d{1,2}:\d{2})", lambda m: m.group(1) + " – ", x)
        x = (
            re.sub(r"(\d)\s*[-\u2013\u2014]\s*(\d)", lambda m: m.group(1) + "–" + m.group(2), x)
            if "Date" not in x[:6]
            else x
        )
        lines.append(x.strip())

    merged: list[str] = []
    for x in lines:
        if merged and not _LABEL_RE.match(x) and re.match(r"^\d{1,2}:\d{2}", x) and _LABEL_RE.match(merged[-1]):
            merged[-1] += "  \u00b7  " + x
        else:
            merged.append(x)

    plan: list[tuple[Any, ...]] = []
    if slide_item.date:
        plan.append((slide_item.date, 30, muted, True, False, 8, 0))
    seen_main = False
    for i, x in enumerate(merged):
        low = x.lower().rstrip(".:")
        if low == "presents":
            plan.append((x.upper(), 16, accent, True, False, 10, 400))
        elif _LABEL_RE.match(x) and x.lower().startswith(("theme", "topic")):
            plan.append((x, 26, light, True, False, 14, 0))
        elif _LABEL_RE.match(x):
            plan.append((x, 20, muted, True, False, 8, 0))
        elif not seen_main and not any(_LABEL_RE.match(y) for y in merged[:i]):
            seen_main = True
            plan.append((x, 30, light, True, False, 6, 0))
        else:
            plan.append((x, 22, accent, True, True, 16, 0))
    return plan


def _style_para(
    p: Any,
    colour: str,
    bold: bool,
    italic: bool,
    space_before: float,
    letter_sp: int,
) -> None:
    r = p.find(qn("a:r"))
    rpr = r.find(qn("a:rPr"))
    rpr.set("b", "1" if bold else "0")
    rpr.set("i", "1" if italic else "0")
    if letter_sp:
        rpr.set("spc", str(letter_sp))
    for c in rpr.iter(qn("a:srgbClr")):
        c.set("val", colour)
    sb = p.find(qn("a:pPr") + "/" + qn("a:spcBef") + "/" + qn("a:spcPts"))
    if sb is not None:
        sb.set("val", str(int(space_before * 100)))


def fill_title(slide: Any, item: SlideItem, config: SlideConfig) -> None:
    shs = _text_shapes(slide)
    title_shape, sub_shape = shs[0], shs[1]
    accent = (
        config.accent_color_override.lstrip("#")
        if config.accent_color_override
        else _rule_colour(slide)
    )
    W, X = 11.13, 1.1
    tsz = float(config.title_font_min)
    for sz in size_range(config.title_font_max, config.title_font_min):
        if count_lines(item.title, W, sz) <= 2:
            tsz = sz
            break
    t_ln = _lnspc(title_shape)
    t_h = count_lines(item.title, W, tsz) * tsz * t_ln * LINE_K / 72.0
    plan = plan_subtitle(item, accent, config)
    LN = 1.15
    top_limit, avail = 0.55, 4.95

    def plan_h(scale: float) -> float:
        h = 0.0
        for (t, sz, _col, _b, _it, sp, _ls) in plan:
            z = max(12.0, sz * scale)
            h += count_lines(t, W, z) * z * LN * LINE_K / 72.0 + sp * scale / 72.0
        return h

    scale = 1.0
    while scale > 0.5 and t_h + 0.15 + plan_h(scale) > avail:
        scale -= 0.04
    sub_h = plan_h(scale)
    total = t_h + (0.15 + sub_h if plan else 0)
    y0 = top_limit + max(0.0, (avail - total) / 2)

    set_paragraphs(title_shape, [item.title], tsz)
    set_box(title_shape, x=X, w=W, y=y0, h=t_h + 0.05)
    if plan:
        set_paragraphs(sub_shape, [(t, round(max(12.0, sz * scale), 1), LN) for (t, sz, *_r) in plan])
        for p, (t, sz, col, b, it, sp, ls) in zip(_paras(sub_shape), plan):
            _style_para(p, col, b, it, sp * scale, ls)
        set_box(sub_shape, x=X, w=W, y=y0 + t_h + 0.15, h=sub_h + 0.1)
    else:
        sub_shape._element.getparent().remove(sub_shape._element)


def point_height(slide: SlideItem, config: SlideConfig) -> float:
    """Conservative lower bound used for pagination and the preview warning."""
    body = _lines([slide.body], 12.06, config.point_font_min) * config.point_font_min * 1.15 * LINE_K
    height = max(2.0, body / 72 + 0.7)
    if slide.ref.strip():
        heading = count_lines(slide.ref, 12.16, config.verse_font_max) * config.verse_font_max
        verse = _lines([slide.verse], 12.16, config.verse_font_min, _W_REG) * config.verse_font_min if slide.verse else 0
        height += (heading + verse) * LINE_K / 72 + 0.5
    return height


def fill_point(slide: Any, item: SlideItem, config: SlideConfig) -> None:
    shs = _text_shapes(slide)
    body_shape, scrip_shape = shs[0], shs[1]
    BW, BI = 12.36, 0.15
    bw = BW - 2 * BI
    ln = _lnspc(body_shape)
    sw = 12.36 - 0.2
    has_ref = bool(item.ref.strip())
    verse = item.verse.strip()
    gap, top_min, bot_max = 0.3, 0.3, 7.1

    def body_h(sz: float) -> float:
        return max(2.0, _lines([item.body], bw, sz) * sz * ln * LINE_K / 72.0 + 0.7)

    def scrip_h(vsz: float) -> float:
        h = count_lines(item.ref, sw, config.verse_font_max) * config.verse_font_max * LINE_K / 72.0
        if verse:
            h += _lines([verse], sw, vsz, _W_REG) * vsz * LINE_K / 72.0
        return h + 0.2

    choice: tuple[float, float] | None = None
    if not has_ref:
        for bs in size_range(config.point_font_max, config.point_font_min):
            if body_h(bs) <= bot_max - top_min:
                choice = (bs, float(config.verse_font_max))
                break
    else:
        mid_v = max(config.verse_font_min, min(config.verse_font_max, 20))
        v_floors = [mid_v, config.verse_font_min] if mid_v > config.verse_font_min else [config.verse_font_min]
        for min_v in v_floors:
            for bs in size_range(config.point_font_max, config.point_font_min):
                for vs in size_range(config.verse_font_max, min_v):
                    if body_h(bs) + gap + scrip_h(vs) <= bot_max - top_min:
                        choice = (bs, vs)
                        break
                if choice:
                    break
            if choice:
                break

    if choice is None:
        choice = (float(config.point_font_min), float(config.verse_font_min))
    bs, vs = choice
    bh = body_h(bs)
    sh_ = scrip_h(vs) if has_ref else 0.0
    total = bh + (gap + sh_ if has_ref else 0)
    y0 = max(top_min, (7.5 - total) / 2)

    set_paragraphs(body_shape, [item.body], bs)
    set_box(body_shape, x=0.46, w=BW, y=y0, h=bh, anchor="ctr", insets=BI)
    if has_ref:
        txBody = scrip_shape._element.find(qn("p:txBody"))
        paras = txBody.findall(qn("a:p"))
        ref_p, ver_p = copy.deepcopy(paras[0]), copy.deepcopy(paras[1])
        for p in paras:
            txBody.remove(p)
        _fill_paragraph(ref_p, item.ref, float(config.verse_font_max))
        txBody.append(ref_p)
        if verse:
            _fill_paragraph(ver_p, verse, vs)
            txBody.append(ver_p)
        set_box(scrip_shape, x=0.46, w=BW, y=y0 + bh + gap, h=sh_ + 0.1, anchor="t")
    else:
        scrip_shape._element.getparent().remove(scrip_shape._element)


def fill_confession(slide: Any, item: SlideItem, config: SlideConfig) -> None:
    body_shape = _text_shapes(slide)[0]
    ln = _lnspc(body_shape)
    W = 12.13
    sz = fit_size(
        [item.body],
        W,
        5.6,
        size_range(config.confession_font_max, config.confession_font_min),
        ln,
        _W_BOLD,
    )
    set_paragraphs(body_shape, [item.body], sz)
    set_box(body_shape, x=0.6, w=W, y=0.95, h=5.6, anchor="ctr")


def compose_slide(prs: Any, protos: dict[str, Any], item: SlideItem, config: SlideConfig) -> Any:
    """Fill the same editable template shapes for the visual preview and the deck."""
    style = "confession" if item.type in {"reading", "passage"} else item.type
    if style not in protos:
        raise SlideGeneratorError("The template is missing the " + style + " slide style.")
    new_slide = clone_slide(prs, protos[style])
    if item.type == "title":
        fill_title(new_slide, item, config)
    elif item.type == "point":
        fill_point(new_slide, item, config)
    elif item.type == "confession":
        fill_confession(new_slide, item, config)
    elif item.type in {"reading", "passage"}:
        # Use editable paragraphs in a clone, never alter the source master.
        shape = _text_shapes(new_slide)[0]
        heading, text = (item.ref, item.verse) if item.type == "passage" else (item.title, item.body)
        lines = text.splitlines()
        floor = config.verse_font_min if item.type == "passage" else config.confession_font_min
        size = fit_size(lines, 12.13, 4.9, size_range(config.confession_font_max, floor), 1.12)
        set_paragraphs(shape, [(heading, 22, 1.1)] + [(line, size, 1.12) for line in lines])
        _style_para(_paras(shape)[0], config.muted_color.lstrip("#"), True, False, 0, 0)
        set_box(shape, x=0.6, w=12.13, y=0.65, h=6.2, anchor="ctr")
    return new_slide


def build_from_template(
    slides: list[SlideItem], template_path: Path, output_pptx: Path, config: SlideConfig,
    data_dir: Path | None = None,
) -> None:
    """Apply optional design overrides to clones, leaving the original intact."""
    from app.services.designer import apply_design

    prs = Presentation(str(template_path))
    n_orig = len(prs.slides)
    protos = find_prototypes(prs)
    for item in slides:
        new_slide = compose_slide(prs, protos, item, config)
        if item.design and data_dir is not None:
            apply_design(prs, new_slide, item.design, data_dir)

    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst)[:n_orig]:
        prs.part.drop_rel(sldId.rId)
        sldIdLst.remove(sldId)

    prs.save(str(output_pptx))


# --------------------------------------------------------------------------
# Main Service Class
# --------------------------------------------------------------------------


class SlideGeneratorService:
    """Manages /data/slide_config.json, /data/corrections.txt, KJV lookups, preview, and .pptx builds."""

    def __init__(self, config_manager: ConfigManager) -> None:
        self._cache_lock = threading.RLock()
        self.config_manager = config_manager
        self.exports = ExportStore(config_manager)
        self.slide_config_path = config_manager.data_dir / "slide_config.json"
        self.corrections_path = config_manager.data_dir / "corrections.txt"
        self.templates_dir = config_manager.data_dir / "templates"
        self.bible_cache_path = config_manager.data_dir / "bible_cache.json"
        self._bible_data: list[dict[str, Any]] | None = None
        self._vocab_cache: set[str] | None = None

    def ensure_data_files(self) -> None:
        """Create /data/templates, default slide_config.json, and corrections.txt if missing."""
        require_local_storage(self.config_manager.data_dir, self.templates_dir, self.slide_config_path, self.corrections_path)
        self.config_manager.data_dir.mkdir(parents=True, exist_ok=True)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        if not self.slide_config_path.exists():
            self.save_slide_config(SlideConfig())
        if not self.corrections_path.exists():
            self._atomic_write_text(self.corrections_path, CORRECTIONS_HELP)

    @staticmethod
    def _atomic_write_text(dest: Path, content: str) -> None:
        require_local_storage(dest.parent, dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.parent / f".{dest.name}.{uuid.uuid4().hex[:8]}.tmp"
        try:
            tmp.write_text(content, encoding="utf-8")
            os.replace(tmp, dest)
        finally:
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass

    # --- Slide Config (/data/slide_config.json) ---

    def load_slide_config(self) -> SlideConfig:
        require_local_storage(self.config_manager.data_dir, self.templates_dir, self.slide_config_path, self.corrections_path)
        self.config_manager.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.slide_config_path.exists():
            defaults = SlideConfig()
            self.save_slide_config(defaults)
            return defaults

        try:
            raw = json.loads(self.slide_config_path.read_text(encoding="utf-8-sig"))
            return SlideConfig.model_validate(raw)
        except (UnicodeError, json.JSONDecodeError, ValidationError) as exc:
            logger.warning("Corrupt /data/slide_config.json (%s); resetting to defaults.", exc)
            backup = self.config_manager.data_dir / "slide_config.json.corrupt.bak"
            if backup.exists() or backup.is_symlink():
                backup = backup.with_name(f"slide_config.{uuid.uuid4().hex}.corrupt.bak")
            shutil.copy2(self.slide_config_path, backup)
            defaults = SlideConfig()
            self.save_slide_config(defaults)
            return defaults

    def save_slide_config(self, config: SlideConfig) -> SlideConfig:
        if config.selected_template:
            path = self.resolve_template_path(config.selected_template)
            selected = "" if path == self.get_default_template_path() else path.relative_to(self.config_manager.base_dir).as_posix()
            config = config.model_copy(update={"selected_template": selected})
        payload = json.dumps(config.model_dump(), indent=2) + "\n"
        self._atomic_write_text(self.slide_config_path, payload)
        return config

    # --- Corrections (/data/corrections.txt) ---

    def load_corrections(self) -> CorrectionsResponse:
        require_local_storage(self.corrections_path.parent, self.corrections_path)
        if not self.corrections_path.exists():
            self._atomic_write_text(self.corrections_path, CORRECTIONS_HELP)
        try:
            raw_text = self.corrections_path.read_text(encoding="utf-8-sig")
        except UnicodeError as exc:
            raise SlideGeneratorError("Save the corrections file as UTF-8 and try again.", 422) from exc
        return CorrectionsResponse(raw_text=raw_text, rules=parse_corrections_text(raw_text))

    def save_corrections(self, raw_text: str) -> CorrectionsResponse:
        normalized = (raw_text or "").replace("\r\n", "\n")
        if normalized and not normalized.endswith("\n"):
            normalized += "\n"
        self._atomic_write_text(self.corrections_path, normalized)
        return CorrectionsResponse(raw_text=normalized, rules=parse_corrections_text(normalized))

    # --- Offline KJV Bible & Vocab ---

    def _find_kjv_path(self) -> Path | None:
        candidates = (
            self.config_manager.data_dir / "kjv_bible.json",
            self.config_manager.base_dir / "reference_v1_1" / "kjv_bible.json",
            PROJECT_ROOT / "reference_v1_1" / "kjv_bible.json",
        )
        for cand in candidates:
            require_local_storage(cand.parent, cand)
            if cand.is_file():
                return cand
        return None

    def load_kjv_bible(self) -> list[dict[str, Any]]:
        if self._bible_data is not None:
            return self._bible_data
        kjv_path = self._find_kjv_path()
        if kjv_path is None:
            self._bible_data = []
            return self._bible_data
        try:
            self._bible_data = json.loads(kjv_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            logger.warning("Could not read KJV Bible JSON at %s: %s", kjv_path, exc)
            self._bible_data = []
        return self._bible_data

    def _get_vocab(self) -> set[str]:
        if self._vocab_cache is not None:
            return self._vocab_cache
        vocab: set[str] = set()
        for book in self.load_kjv_bible():
            for chap in book.get("chapters", []):
                for verse in chap:
                    vocab.update(re.findall(r"[a-z]+", str(verse).lower()))
        vocab.update(
            [
                "iphc", "ghana", "church", "breakthrough", "supernaturally", "area", "areas",
                "replication", "outreach", "ministry", "ministries", "solution", "centre",
                "gospel", "tracts", "tract", "harvest", "operation", "conserving", "fellowship",
                "fellowships", "disciples", "discipleship", "generation", "prosperity",
                "testimony", "testimonies", "obedience", "instructions", "spiritual",
            ]
        )
        self._vocab_cache = vocab
        return vocab

    def fetch_scripture_text(self, reference: str) -> str:
        with self._cache_lock:
            if len(reference) > 240:
                return ""
            return self._fetch_scripture_text(reference)

    def _resolve_passages(self, value: str) -> tuple[str, str]:
        refs = references(value)
        if len(refs) > 12:
            raise SlideGeneratorError("Use up to 12 references per prayer point.", 422)
        label = "; ".join(refs)
        if len(label) > 240:
            raise SlideGeneratorError("Shorten the scripture list.", 422)
        parts = []
        for ref in refs:
            verse = self.fetch_scripture_text(ref)
            if verse:
                parts.append(verse if len(refs) == 1 else f"{ref} — {verse}")
        text = "  ".join(parts)
        if len(text) > 20000:
            raise SlideGeneratorError("Shorten the scripture range.", 422)
        return label, text

    def _fetch_scripture_text(self, reference: str) -> str:
        """Look up KJV verse offline (reading /data/bible_cache.json then kjv_bible.json)."""
        norm_ref = normalize_reference(reference)
        cache: dict[str, str] = {}
        require_local_storage(self.bible_cache_path.parent, self.bible_cache_path)
        if self.bible_cache_path.is_file():
            try:
                loaded = json.loads(self.bible_cache_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    cache = {str(k): str(v) for k, v in loaded.items()}
            except (OSError, UnicodeError, json.JSONDecodeError):
                cache = {}

        if norm_ref in cache and cache[norm_ref]:
            return cache[norm_ref]

        verse_txt = lookup_in_bible_data(norm_ref, self.load_kjv_bible())
        if verse_txt:
            cache[norm_ref] = verse_txt
            try:
                self._atomic_write_text(
                    self.bible_cache_path,
                    json.dumps(cache, indent=2, ensure_ascii=False) + "\n",
                )
            except OSError:
                pass
        return verse_txt

    # --- Template Discovery, Validation & Safe Upload ---

    def get_default_template_path(self) -> Path | None:
        candidates = (
            self.config_manager.base_dir / "reference_v1_1" / DEFAULT_TEMPLATE_FILENAME,
            PROJECT_ROOT / "reference_v1_1" / DEFAULT_TEMPLATE_FILENAME,
        )
        for cand in candidates:
            require_local_storage(cand.parent, cand)
            if cand.is_file():
                return cand
        return None

    @staticmethod
    def _validate_safe_template_path_syntax(raw_path: str) -> None:
        cleaned = (raw_path or "").strip()
        if not cleaned:
            return
        if "\\" in cleaned and os.name != "nt":
            raise SlideGeneratorError("Select a local template from this PC.", 400)
        if cleaned.startswith(("\\\\", "//")) or ":" in cleaned[len(Path(cleaned).drive):] or "\0" in cleaned:
            raise SlideGeneratorError("Select a local template from this PC.", 400)
        if ".." in Path(cleaned).parts:
            raise SlideGeneratorError("Template path must not contain parent directory traversal ('..').", 400)
        if not cleaned.lower().endswith(".pptx"):
            raise SlideGeneratorError("Template path must point to a .pptx file.", 400)

    def resolve_template_path(self, override: str | None = None) -> Path | None:
        chosen = (override or "").strip()
        if not chosen:
            chosen = self.load_slide_config().selected_template.strip()

        if chosen:
            self._validate_safe_template_path_syntax(chosen)
            p = Path(chosen)
            if not p.is_absolute():
                p = self.config_manager.base_dir / p
            if p == self.get_default_template_path():
                return p
            if p.parent != self.templates_dir or p.is_symlink() or p.resolve().parent != self.templates_dir:
                raise SlideGeneratorError("Choose the default or a template in data/templates.", 400)
            try:
                require_local_storage(self.templates_dir.parent, self.templates_dir, p)
            except OSError as exc:
                raise SlideGeneratorError("Choose a local, unlinked template.", 400) from exc
            return p

        return self.get_default_template_path()

    def list_templates(self) -> SlideTemplatesResponse:
        require_local_storage(self.templates_dir.parent, self.templates_dir)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        templates: list[SlideTemplateInfo] = []
        default_path = self.get_default_template_path()

        if default_path is not None:
            valid, missing = validate_template_file(default_path)
            templates.append(
                SlideTemplateInfo(
                    name=f"{default_path.name} (Default)",
                    path=str(default_path),
                    source="default",
                    valid=valid,
                    missing_styles=missing,
                )
            )

        for pptx_file in sorted(self.templates_dir.glob("*.pptx")):
            try:
                require_local_storage(pptx_file)
            except OSError:
                continue
            valid, missing = validate_template_file(pptx_file)
            templates.append(
                SlideTemplateInfo(
                    name=pptx_file.name,
                    path=str(pptx_file),
                    source="custom",
                    valid=valid,
                    missing_styles=missing,
                )
            )

        cfg = self.load_slide_config()
        try:
            selected = str(self.resolve_template_path(cfg.selected_template) or "")
        except SlideGeneratorError:
            selected = str(default_path or "")
        return SlideTemplatesResponse(
            templates=templates,
            selected_template=selected,
            default_template=str(default_path) if default_path else None,
        )

    def save_uploaded_template(self, filename: str, content: bytes) -> SlideTemplateInfo:
        """Validate uploaded .pptx inside ./temp/ before atomically storing in /data/templates/."""
        raw_name = (filename or "").strip()
        if not raw_name or ".." in Path(raw_name).parts or "/" in raw_name or "\\" in raw_name:
            # Strip directory components strictly if a browser sends a path, reject explicit traversal
            if ".." in raw_name:
                raise SlideGeneratorError("Invalid template filename.", 400)
            raw_name = Path(raw_name).name

        if not raw_name.lower().endswith(".pptx"):
            raise SlideGeneratorError("Only .pptx PowerPoint template files are supported.", 400)
        if not content:
            raise SlideGeneratorError("Uploaded template file is empty.", 400)

        safe_stem = sanitize_filename(Path(raw_name).stem, max_len=100)
        job_dir = self.config_manager.temp_dir / f"tpl-{uuid.uuid4().hex[:10]}"
        require_local_storage(self.config_manager.temp_dir, self.templates_dir.parent, self.templates_dir)
        job_dir.mkdir(parents=True, exist_ok=False)
        try:
            staged = job_dir / f"{safe_stem}.pptx"
            staged.write_bytes(content)

            valid, missing = validate_template_file(staged)
            if not valid:
                raise SlideGeneratorError(
                    "Cannot use this PowerPoint template. Check the following items. "
                    + ", ".join(missing),
                    status_code=400,
                )

            self.templates_dir.mkdir(parents=True, exist_ok=True)
            dest = deliver_template(staged, self.templates_dir, safe_stem, ".pptx")
            return SlideTemplateInfo(
                name=dest.name,
                path=str(dest),
                source="custom",
                valid=True,
                missing_styles=[],
            )
        finally:
            if job_dir.exists():
                self.config_manager.clear_staging(job_dir)

    # --- PDF Extraction, Text Parsing & Pre-Build Validation ---

    def extract_pdf_text(self, pdf_bytes: bytes, *, layout: FirstPage | None = None) -> str:
        """Extract raw text from an uploaded weekly bulletin PDF."""
        if not pdf_bytes:
            raise SlideGeneratorError("Uploaded PDF file is empty.", 400)
        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
            if len(reader.pages) > 50:
                raise SlideGeneratorError("Use a bulletin with at most 50 pages.")
            pages = []
            length = 0
            for page in reader.pages:
                if not pages and layout is not None:
                    chunk = page.extract_text(visitor_text=layout.visit) or ""
                else:
                    chunk = page.extract_text() or ""
                length += len(chunk) + bool(pages)
                if length > 100000:
                    raise SlideGeneratorError("Use a shorter bulletin.")
                pages.append(chunk)
            text = "\f".join(pages)
            if not text.strip():
                raise SlideGeneratorError("No selectable text found. Paste the bulletin text instead.")
            return text
        except SlideGeneratorError:
            raise
        except Exception as exc:
            raise SlideGeneratorError("Could not read this PDF. Check the file or paste the text.", 400) from exc

    def _parse_text_to_slides(
        self,
        raw_text: str,
        config: SlideConfig,
        rules: list[CorrectionRule],
        service_date: ServiceDate,
    ) -> tuple[list[SlideItem], list[str], list[str], list[str], list[BulletinSection]]:
        vocab = self._get_vocab()
        matched_set: set[str] = set()
        cleaned_lines = [
            clean_line(ln, vocab=vocab, rules=rules, matched_rules=matched_set)
            for ln in raw_text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
        ]
        full = "\n".join(cleaned_lines)
        warnings: list[str] = []
        slides: list[SlideItem] = []

        # 1. Title slide = Sermon of the Week (if present or date/title detected)
        parts = blocks(full)
        date_txt = service_date.display
        title, details, sermon_span = parse_sermon_section(full)
        has_sermon_box = title is not None
        if not title:
            tm = re.search(r"Title:\s*([^\n]+)", full, re.IGNORECASE) or re.search(
                r"LIFE IMPACT SERVICE\s*-\s*\(([^)]+)\)", full, re.IGNORECASE
            )
            title = smart_title(tm.group(1)) if tm else "Sunday Worship Service"
            if not tm:
                warnings.append("No 'Sermon of the Week' title found; defaulted Title Slide to 'Sunday Worship Service'.")
        slides.append(SlideItem(type="title", title=title, date=date_txt, details=details))

        # 2. Prayer points (strip Sermon section so numbered sermon lines aren't misread as prayer points)
        pp_source = full
        if has_sermon_box and sermon_span is not None:
            pp_source = full[: sermon_span[0]] + "\n" + full[sermon_span[1] :]

        # Word exports can place the prayer heading *after* the actual prayers.
        # Never let numbered hymns, events or vision statements become prayers.
        source = blocks(pp_source)
        points = []
        for section in ("prayers", "intro"):
            text = "\n".join(source.get(section, []))
            text = re.split(r"(?im)^['\"]?Lord in the name of Jesus,\s*I come against|^Monday\b", text, 1)[0]
            for part in re.split(r"(?m)(?=^\d+\.\s+)", text):
                candidate = norm_par(part)
                if re.match(r"^\d+\.\s+", candidate):
                    points.append(candidate)
            if points:
                break

        if len(points) > 245:
            raise SlideGeneratorError("Split the bulletin into shorter sections.", 422)
        if points:
            slides.append(SlideItem(type="heading_points"))
            for idx, pt in enumerate(points, 1):
                body = re.sub(r"^\d+\.\s*", "", pt).strip()
                ref = ""
                verse = ""
                m = re.search(r"\(([^()]+)\)[\s._\-–—*'\"]*$", body)
                if m and len(m.group(1)) <= 240 and (
                    re.search(r"\d+\s*:\s*\d+", m.group(1)) or
                    (re.search(r"\d+$", m[1]) and normalize_reference(m[1]).rsplit(" ", 1)[0] in _FULL_BOOKS)
                ):
                    body = body[: m.start()].strip()
                    ref = m[1]
                # Retain inline citations in context, and include their passages.
                refs = list(dict.fromkeys(inline_references(body) + references(ref)))
                ref, verse = self._resolve_passages("; ".join(refs))
                if len(body) > 12000 or len(ref) > 240 or len(verse) > 20000:
                    raise SlideGeneratorError("Shorten the prayer point or scripture range.", 422)
                point = SlideItem(type="point", n=idx, body=body, ref=ref, verse=verse)
                if verse and point_height(point, config) > 6.8:
                    slides.append(SlideItem(type="point", n=idx, body=body))
                    slides.append(SlideItem(type="passage", n=idx, ref=ref, verse=verse))
                else:
                    slides.append(point)
        else:
            warnings.append("No numbered prayer points (e.g. '1. Pray for ... (Ps. 91:11)') were detected.")

        # 3. Confessions for the week
        confession = "\n".join(parts.get("confessions", [])).strip()
        if confession:
            paras = [norm_par(p) for p in re.split(r"\n\s*\n", confession) if norm_par(p)]
            chunks: list[str] = []
            for p in paras:
                if chunks and len(p) < 45 and len(chunks[-1]) + len(p) < config.max_chars_text:
                    chunks[-1] = chunks[-1] + " " + p
                else:
                    chunks.extend(chunk_sentences(split_sentences(p), config.max_chars_text))
            slides.append(SlideItem(type="heading_confessions"))
            for chunk in chunks:
                slides.append(SlideItem(type="confession", body=chunk))

        matched_list = sorted(matched_set)
        unmatched_list = [
            f"{rule.wrong} => {rule.right}"
            for rule in rules
            if f"{rule.wrong} => {rule.right}" not in matched_set
        ]
        for unmatched in unmatched_list:
            warnings.append(f"Correction rule did not match any text: '{unmatched}'.")

        sections = optional_sections(parts, config.max_chars_text)
        if len(slides) + sum(len(s.slides) for s in sections) > 250:
            raise SlideGeneratorError("Split this bulletin into smaller sections (250 slides maximum).", 422)
        return slides, warnings, matched_list, unmatched_list, sections

    def _validate_slides_quality(
        self,
        slides: list[SlideItem],
        config: SlideConfig,
    ) -> list[str]:
        """Run low-noise actionable quality checks (blank, overflow, missing verse, split words)."""
        warnings: list[str] = []
        for idx, slide in enumerate(slides, 1):
            label = slide.type if slide.type != "point" else f"prayer point {slide.n or idx}"

            # A missing date is easy to miss on the projection screen.
            if slide.type == "title" and not slide.date.strip():
                warnings.append(f"Slide {idx} (title): service date missing. Enter it before presenting.")

            # Blank checks
            if slide.type == "title" and not slide.title.strip():
                warnings.append(f"Slide {idx} (title): title text is blank.")
            elif slide.type in {"point", "confession", "reading"} and not slide.body.strip():
                warnings.append(f"Slide {idx} ({label}): slide body is blank.")

            if slide.type == "passage" and not slide.ref.strip():
                warnings.append(f"Slide {idx} (passage): add the KJV reference.")
            if slide.type in {"point", "passage"} and slide.ref.strip():
                for ref in references(slide.ref):
                    bible = self.load_kjv_bible()
                    if ":" not in ref and lookup_in_bible_data(ref + ":1", bible):
                        warnings.append(f"Slide {idx} ({label}): {ref} names a chapter. Specify verses for KJV text or keep it as a reference only.")
                    elif not lookup_in_bible_data(ref, bible) or not slide.verse.strip():
                        warnings.append(f"Slide {idx} ({label}): no verified KJV verse text for '{ref}'. Check the passage.")
            if slide.type == "title":
                for line in slide.details:
                    if line.lower().startswith("scripture"):
                        refs = references(line.partition(":")[2])
                    else:
                        refs = inline_references(line)
                    for ref in refs:
                        if not lookup_in_bible_data(ref, self.load_kjv_bible()):
                            warnings.append(f"Slide {idx} (title): check scripture reference '{ref}'.")

            if slide.type in {"reading", "passage"}:
                passage = slide.type == "passage"
                floor = config.verse_font_min if passage else config.confession_font_min
                lines = count_lines(slide.verse if passage else slide.body, 12.13, floor)
                if lines * floor * 1.12 * LINE_K > 4.9 * 72 or count_lines(slide.ref if passage else slide.title, 12.13, 22) > 2:
                    warnings.append(f"Slide {idx} (reading): text may overflow. Shorten this slide.")

            # Overflow checks at minimum configured font sizes
            if slide.type == "title" and slide.title.strip():
                if count_lines(slide.title, 11.13, float(config.title_font_min)) > 2:
                    warnings.append(
                        f"Slide {idx} (title): title exceeds 2 lines even at minimum font size ({config.title_font_min}pt)."
                    )
            elif slide.type == "point" and slide.body.strip():
                if point_height(slide, config) > 6.8:
                    warnings.append(
                        f"Slide {idx} ({label}): text may overflow even at minimum font sizes ({config.point_font_min}pt/{config.verse_font_min}pt)."
                    )
            elif slide.type == "confession" and slide.body.strip():
                lines = count_lines(slide.body, 12.13, float(config.confession_font_min), _W_BOLD)
                if lines * config.confession_font_min * 1.15 * LINE_K > 5.6 * 72.0:
                    warnings.append(
                        f"Slide {idx} (confession): confession text may overflow at {config.confession_font_min}pt (consider lowering Max Chars)."
                    )

            # Low-noise text hygiene checks
            pieces: list[str] = [p for p in (slide.title, slide.date, slide.body) if p]
            pieces.extend(slide.details)
            for text in pieces:
                if "_" in text:
                    warnings.append(f"Slide {idx} ({label}): stray underscore '_' found.")
                split_m = re.search(r"(?<![\w'’])(?!(?:a|I|A|O)\b)([A-Za-z]) ([a-z]{2,})\b", text)
                if split_m:
                    warnings.append(f"Slide {idx} ({label}): possible split word '{split_m.group(0)}'.")
                if re.search(r"\.\.|,,|;;", text):
                    warnings.append(f"Slide {idx} ({label}): doubled punctuation detected.")
                if slide.type != "point" or text != slide.body or not re.search(r"\d+:\d+", text):
                    continue
                point_ref = slide.ref
                if idx < len(slides) and slides[idx].type == "passage" and slides[idx].n == slide.n:
                    point_ref = slides[idx].ref
                inline = inline_references(text)
                if not inline or set(inline) - set(references(point_ref)):
                    warnings.append(f"Slide {idx} ({label}): inline verse reference left inside prayer body.")

        return warnings

    def preview_slides(
        self, request: SlidePreviewRequest, *, layout: FirstPage | None = None, default_selection: bool = False,
    ) -> SlidePreviewResponse:
        """Parse text or validate edited slides, check template, and return preview + warnings."""
        config = request.config_override or self.load_slide_config()
        corrections = self.load_corrections()
        matched_corrections: list[str] = []
        unmatched_corrections: list[str] = []
        warnings: list[str] = []

        sections = []
        if request.slides is not None:
            slides = list(request.slides)
            # Re-resolve any prayer point that has a ref but empty verse
            for item in slides:
                if item.type in {"point", "passage"} and item.ref.strip() and not item.verse.strip():
                    item.ref, item.verse = self._resolve_passages(item.ref)
            raw_text = request.raw_text or ""
            title = next((s for s in slides if s.type == "title"), None)
            value = request.service_date_text if request.service_date_text is not None else (title.date if title else "")
            day = calendar_date(value)
            service_date = ServiceDate()
            if day:
                service_date = ServiceDate(display=value.strip(), iso=day.isoformat(), confidence="manual",
                                           evidence="Service date checked")
            elif value.strip():
                warnings.append("Enter a valid service date such as 13 December 2026.")
            elif request.service_date_text is not None and not title:
                warnings.append("Enter the service date before building.")
            if title:
                title.date = value.strip()
        elif request.raw_text and request.raw_text.strip():
            raw_text = request.raw_text
            service_date = detect_date(raw_text, layout)
            slides, parse_warnings, matched_corrections, unmatched_corrections, sections = (
                self._parse_text_to_slides(raw_text, config, corrections.rules, service_date)
            )
            warnings.extend(parse_warnings)
            if default_selection:
                # Keep parser warnings and number quality checks against the exported slides.
                slides = [s for s in slides if s.type != "title"]
        else:
            raise SlideGeneratorError(
                "Provide order-of-service text, a bulletin PDF, or slide items to preview.",
                status_code=400,
            )

        if len(slides) > 250:
            raise SlideGeneratorError("Use at most 250 slides.", 422)
        # Quality checks (deduplicated preserving order)
        for w in self._validate_slides_quality(slides, config):
            if w not in warnings:
                warnings.append(w)

        # Template check
        tpl_path = self.resolve_template_path(request.template_path)
        template_ok = False
        template_path_str = str(tpl_path) if tpl_path else ""
        if tpl_path is None or not tpl_path.is_file():
            warnings.append("No valid .pptx template found. Select or upload an IPHC template before generating.")
        else:
            valid, missing = validate_template_file(tpl_path)
            template_ok = valid
            if not valid:
                warnings.append(
                    f"Template '{tpl_path.name}' is missing required slide styles: {', '.join(missing)}."
                )

        if template_ok and any(item.design for item in slides):
            from app.services.designer import design_warnings
            warnings.extend(design_warnings(slides, tpl_path, config))

        conf_types = {"heading_confessions", "confession"}
        prayer_count = sum(1 for s in slides if s.type not in conf_types and s.type != "reading")
        conf_count = sum(1 for s in slides if s.type in conf_types)

        return SlidePreviewResponse(
            raw_text=raw_text, service_date=service_date, sections=sections,
            slides=slides,
            warnings=warnings,
            matched_corrections=matched_corrections,
            unmatched_corrections=unmatched_corrections,
            template_ok=template_ok,
            template_path=template_path_str,
            prayer_slide_count=prayer_count,
            confession_slide_count=conf_count,
        )

    def generate_decks(self, request: SlideGenerateRequest) -> SlideGenerateResponse:
        """Build .pptx deck(s) inside ./temp/<job_id>/ and deliver atomically to /data/exports/."""
        config = self.load_slide_config()
        preview = self.preview_slides(
            SlidePreviewRequest(
                raw_text=request.raw_text,
                slides=request.slides,
                template_path=request.template_path,
            ),
            default_selection=request.slides is None,
        )
        if not preview.slides:
            raise SlideGeneratorError("Select a section to include in PowerPoint.", 400)
        if not preview.template_ok or not preview.template_path:
            raise SlideGeneratorError(
                "Cannot generate slides: the selected .pptx template is missing or invalid.",
                status_code=400,
            )

        template_path = Path(preview.template_path)
        split_decks = config.split_decks if request.split_decks is None else request.split_decks
        safe_deck_base = sanitize_filename(request.deck_name, max_len=95)

        export_dir = self.config_manager.export_folder()
        if request.service_date is not None:
            day = calendar_date(request.service_date)
            if not day or any(s.type == "title" and calendar_date(s.date) != day for s in preview.slides):
                raise SlideGeneratorError("Check the service date and title slide before building.", 422)
            export_dir = export_dir / day.isoformat()
            require_local_storage(export_dir)
            # The date and service label survive even if a long theme is truncated.
            name = sanitize_filename(request.service_name, 38) if request.service_name.strip() else "Service"
            safe_deck_base = sanitize_filename(f"{day.isoformat()}_{name}_{safe_deck_base}", 95)

        conf_types = {"heading_confessions", "confession"}
        decks_to_build: list[tuple[str, str, list[SlideItem]]] = []
        if split_decks:
            readings = [s for s in preview.slides if s.type == "reading"]
            if readings:
                decks_to_build.append(("service", f"{safe_deck_base}_Bulletin", readings))
            prayer_slides = [s for s in preview.slides if s.type not in conf_types and s.type != "reading"]
            conf_slides = [s for s in preview.slides if s.type in conf_types]
            if prayer_slides:
                suffix = "Prayer_Points" if any(s.type == "point" for s in prayer_slides) else "Sermon"
                decks_to_build.append(("prayer_points", f"{safe_deck_base}_{suffix}", prayer_slides))
            if conf_slides:
                decks_to_build.append(("confessions", f"{safe_deck_base}_Confessions", conf_slides))
        else:
            decks_to_build.append(("combined", f"{safe_deck_base}_Slides", preview.slides))

        return self.publish(decks_to_build, template_path, export_dir, config, preview.warnings,
                            request, request.service_name, request.theme or request.deck_name[:250])

    def publish(
        self, decks_to_build: list[tuple[str, str, list[SlideItem]]], template_path: Path,
        export_dir: Path, config: SlideConfig, warnings: list[str],
        options: ExportOptions, service: str, theme: str,
    ) -> SlideGenerateResponse:
        """Build every file before changing any existing presentation."""
        def build(i: int, staged: Path) -> None:
            build_from_template(decks_to_build[i][2], template_path, staged, config, self.config_manager.data_dir)

        require_local_storage(self.templates_dir.parent, self.templates_dir)
        items = [(kind, stem, len(slides)) for kind, stem, slides in decks_to_build]
        result = self.exports.save(export_dir, items, options, service, theme, build, atomic_deliver)
        result.warnings = warnings
        return result
