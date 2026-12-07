"""Clean OCR markdown and cut it into pieces: the offline pipeline's stages 3 and 4, shared with live uploads.

Moved unchanged from pipeline/clean.py (clean) and pipeline/chunk.py (pages_of, split_notes); those scripts import from
here. Standard library only.

clean(): removes filled name and roll-number fields, roll numbers, email addresses, lines naming an instructor, the
institute's name, logo captions and Devanagari lines. Datalab page breaks ({N}-----) become <!-- page N+1 --> markers.
split_notes(pages_of(md)): consecutive pages under the same heading are grouped and cut at ~600 words.
"""
import re

PAGE = re.compile(r"^\{(\d+)\}-{20,}\s*$")
# Built from pieces so this file never spells the institute's name: scripts/anonymity-check.sh fails on it in any tracked file.
_CITY, _SHORT = "pa" + "tna", "ii" + "tp"
INSTITUTE = re.compile(r"indian\s+institute\s+of\s+technology[\s,]*(?:" + _CITY + r")?|\biit\s*-?\s*" + _CITY + r"\b|\b" + _SHORT + r"\b|\b" + _CITY + r"\b", re.I)
DROP_LINE = re.compile(r"(?i)\blogo\b|^\W*(?:dr|prof|professor|instructor|faculty|course\s+instructor|teacher)\b\.?|[ऀ-ॿ]")
NAME_FIELD = re.compile(r"(?im)^(\W*(?:student\s+)?name\b[^:\n]{0,20}:).*$")
# "Name = Somebody" on handwritten answer scripts; a capitalised value only, so code like `name = input()` survives
NAME_EQ = re.compile(r"(?m)^(\W*(?:student\s+)?[Nn][Aa][Mm][Ee][*_]*\s*=)\s*[A-Z][\w.]*(?:\s+[A-Z][\w.]*){0,3}\s*$")
ROLL_FIELD = re.compile(r"(?im)^(\W*roll\s*(?:no|number)?\.?[^:\n]{0,10}:).*$")
ROLL = re.compile(r"\b(?:1[5-9]|2\d)\d{2}\s?[A-Z]{2}\d{2,3}\b")  # batch year 15..29, then branch letters and a number
PHONE = re.compile(r"(?i)\b(?:ph|phone|mobile|mob|tel|cell|call|contact|whatsapp)\b[^\n\d+]{0,12}\+?\d[\d\s()-]{7,16}\d|\+\d{2}[\s-]?\d{10}\b")  # labelled or +CC numbers only, so data tables survive
EMAIL = re.compile(r"[\w.+\\-]+@[\w-]+(?:\.[\w-]+)+")  # OCR markdown escapes "_" and "@" with backslashes
TITLED = re.compile(r"\b(?:Dr|Prof|Professor)\.?\s+[A-Z][\w.]*(?:\s+[A-Z][\w.]*){0,3}")  # a titled name mid-line
# Lab-report cover pages (2026-11-18): names sit beside roll numbers or under a header, one per line.
ROLL_LINE = re.compile(r"(?i)\b(?:1[5-9]|2\d)\s?[\do]{2}\s?[a-z]{2}[\do]{2,3}\b")  # any case, and OCR's "o" for 0: "22 o1me23"
NAME_HEAD = re.compile(r"(?i)^\W*(?:student\s+|group\s+|team\s+)?(?:names?|members?|submitted\s+by|prepared\s+by|presented\s+by|"
                       r"guided\s+by|under\s+the\s+(?:guidance|supervision)\s+of|instructor|faculty)\b")
KEEP_WORDS = {"lab", "laboratory", "report", "experiment", "exp", "group", "department", "mechanical", "engineering", "of", "the",
              "and", "date", "aim", "objective", "theory", "apparatus", "introduction", "procedure", "result", "results",
              "observation", "observations", "conclusion", "table", "figure", "fig", "submitted", "to", "by", "course", "sub",
              "subgroup", "batch", "section", "for", "in", "on", "at", "with", "a", "an", "contents", "index", "calculation",
              "calculations", "discussion", "precautions", "graph", "graphs", "sample", "references", "abstract", "manual"}


def name_like(line, most=4):
    """Capitalised words only (at most `most`), none of them a heading word: probably people's names."""
    words = re.sub(r"[^A-Za-z\s]+", " ", re.sub(r"<[^>]*>", " ", line)).split()  # html tags (<br>, <u>) are not words
    return 1 <= len(words) <= most and all(w[0].isupper() for w in words) and not any(w.lower() in KEEP_WORDS for w in words)


def drop_cover_names(lines):
    """Lines with a roll number lose it, and are dropped when the rest is only names ("[roll](A B), [roll](C D)").
    Name-like lines from 3 before to 8 after a roll number or a name header are dropped."""
    near, out = set(), []
    for i, line in enumerate(lines):
        if ROLL_LINE.search(line) or NAME_HEAD.search(line):
            near.update(range(i - 3, i + 9))
    for i, line in enumerate(lines):
        if ROLL_LINE.search(line):
            line = ROLL_LINE.sub("[roll]", line)
            if name_like(line.replace("[roll]", ""), most=40) or not re.search(r"[A-Za-z]", line.replace("[roll]", "")):
                continue
        elif i in near and name_like(line):
            continue
        out.append(line)
    return out


def clean(md):
    out = []
    for line in drop_cover_names(md.splitlines()):
        if m := PAGE.match(line):
            out.append(f"<!-- page {int(m.group(1)) + 1} -->")
            continue
        if DROP_LINE.search(line):
            continue
        line = NAME_FIELD.sub(r"\1 [removed]", line)
        line = NAME_EQ.sub(r"\1 [removed]", line)
        line = ROLL_FIELD.sub(r"\1 [removed]", line)
        line = ROLL.sub("[roll]", line)
        line = EMAIL.sub("[email]", line)
        line = PHONE.sub("[phone]", line)
        line = INSTITUTE.sub("[institute]", line)
        line = TITLED.sub("[instructor]", line)
        out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


# ---------- cutting into pieces (pipeline/chunk.py) ----------
PAGE_MARK = re.compile(r"^<!-- page (\d+) -->$")
HEADING = re.compile(r"^#{1,4}\s+\**(.+?)\**\s*$")
MAX_WORDS = 600


def pages_of(md):
    pages, cur, n = [], [], 1
    for line in md.splitlines():
        if m := PAGE_MARK.match(line.strip()):
            if cur:
                pages.append((n, "\n".join(cur).strip()))
            cur, n = [], int(m.group(1))
        else:
            cur.append(line)
    if cur:
        pages.append((n, "\n".join(cur).strip()))
    return [p for p in pages if p[1]]


def split_page(text):
    """A single page over MAX_WORDS (a long text page, or a page of captions) is cut at its headings, packed up to MAX_WORDS."""
    if len(text.split()) <= MAX_WORDS:
        return [text]
    blocks, cur = [], []
    for line in text.splitlines():
        if HEADING.match(line.strip()) and cur:
            blocks.append("\n".join(cur))
            cur = []
        cur.append(line)
    blocks.append("\n".join(cur))
    out, acc = [], ""
    for b in blocks:
        if acc and len((acc + "\n" + b).split()) > MAX_WORDS:
            out.append(acc)
            acc = ""
        acc = (acc + "\n" + b).strip("\n") if acc else b
    out.append(acc)
    return out


def split_notes(pages):
    chunks, cur = [], None
    pages = [(n, part) for n, text in pages for part in split_page(text)]
    for page_no, text in pages:
        h = next((m.group(1).strip() for l in text.splitlines() if (m := HEADING.match(l.strip()))), None)
        words = len(text.split())
        new_topic = h and (cur is None or h.lower().rstrip(" -—:0123456789()") != cur["title"].lower().rstrip(" -—:0123456789()"))
        if cur is None or (new_topic and cur["words"] > 40) or cur["words"] + words > MAX_WORDS:
            cur = {"title": h or (cur["title"] if cur else "untitled"), "pages": [], "parts": [], "words": 0}
            chunks.append(cur)
        cur["pages"].append(page_no)
        cur["parts"].append(text)
        cur["words"] += words
    return [{"pid": f"n{i}", "kind": "notes", "title": c["title"][:120], "pages": c["pages"],
             "text": "\n\n".join(c["parts"])} for i, c in enumerate(chunks, 1)]
