"""Build elective_syllabus.jsonl: the syllabus and learning objectives of every elective course.

    uvx --with pdfplumber python -I seed/rules/syllabus_extract.py <folder of curriculum PDFs>

Reads the course pages of the same programme PDFs as electives_extract.py, locally (no network).
Every PDF must match a sources.csv row by SHA-256. One row per course code in open_elective.jsonl.

Each course page is a two-column table (Course Number, Course Credit, Course Title, Learning Mode,
Learning Objectives, Course Description, Course Outline or Content, Learning Outcome, Assessment
Method, Suggested Reading). Rows whose page is not a table are read from word positions and carry a
`parse_note`. A code with no course page in any PDF gets `status: not published`. `verified_by`
starts empty (DQ-06).
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import electives_extract as ex  # noqa: E402

OUT = HERE / "elective_syllabus.jsonl"
NP = ex.NP
AS_OF = "2026-12-04"
CODE = re.compile(r"\b([A-Z]{2}\d{4})\b")
LTPC_END = re.compile(r"\d+(?:\.\d+)?\s+\d+(?:\.\d+)?\s+\d+(?:\.\d+)?\s+\d+(?:\.\d+)?\s*$")
FIELDS = ("objectives", "description", "outline", "outcomes", "prerequisites", "mode", "assessment", "reading")
LABELS = {
    "code": ["course number", "course code", "course", "course name", "course no.", "course no"],
    "title": ["course title"],
    "ltpc": ["course credit (l-t-p-c)", "course credit", "l-t-p-c", "course credit (l-t-p- c)"],
    "objectives": ["learning objectives", "learning objective", "course objectives", "course objective", "objectives"],
    "description": ["course description"],
    "outline": ["course outline", "course outlines", "course content", "course contents", "syllabus"],
    "outcomes": ["learning outcome", "learning outcomes", "course outcomes", "course outcome"],
    "prerequisites": ["prerequisite", "prerequisites", "pre-requisite", "pre-requisites"],
    "mode": ["learning mode"],
    "assessment": ["assessment method", "assessment methods", "assessment"],
    "reading": ["suggested reading", "suggested readings", "text books", "textbooks", "reference books", "references",
                "texts and references", "text books and reference books"],
}
LABEL_OF = {v: k for k, vs in LABELS.items() for v in vs}


def norm(s: str | None) -> str:
    return re.sub(r"[ \t]+", " ", (s or "").replace("\r", "")).strip()


def label(cell: str | None) -> str | None:
    return LABEL_OF.get(re.sub(r"\s+", " ", norm(cell)).lower().rstrip(":").strip())


def codes_in(text: str) -> list[str]:
    """Course codes in a cell; the PDFs sometimes print them letter-spaced (`H S 4103`, `M E 4101`)."""
    squeezed = re.sub(r"(?<=\b[A-Z]) (?=[A-Z]\s?\d)|(?<=[A-Z]) (?=\d)|(?<=\d) (?=\d)", "", norm(text))
    return list(dict.fromkeys(CODE.findall(squeezed)))


def blocks_from_tables(rows: list[tuple[int, list]]) -> list[dict]:
    """Group (page, table row) pairs into one block per course page. A row with an empty label
    continues the last field (tables split across pages)."""
    out: list[dict] = []
    cur: dict | None = None
    field: str | None = None

    def start(page: int, codes: list[str], how: str) -> dict:
        b = {"codes": codes, "page": page, "how": how}
        out.append(b)
        return b

    for page, r in rows:
        cells = [c for c in r if norm(c)]
        if not cells:
            continue
        first = norm(cells[0])
        # a course heading row on its own: "CE4202 Introduction to Soil Structure Interaction"
        if len(cells) == 1 and len(first) < 120 and re.match(r"[A-Z]{2}\d{4}\s*:?\s+[A-Za-z]", first) \
                and not LTPC_END.search(first):
            cur, field = start(page, codes_in(first)[:1], "table"), None
            continue
        if len(r) >= 2:
            k = label(r[0])
            val = "\n".join(norm(c) for c in r[1:] if norm(c))
            if k == "code" and (cs := codes_in(val)):
                cur, field = start(page, cs, "table"), None
                if norm(r[0]).lower().startswith("course name"):
                    cur["title"] = val
                continue
            if cur is not None and k:
                cur[k] = f"{cur.get(k, '')}\n{val}".strip()
                field = k
                continue
            if cur is not None and field and not norm(r[0]):
                if label(val) or all(label(x) for x in val.splitlines()):
                    field = None  # heading cells over free text ('Course objectives'): read from headings
                    continue
                cur[field] = f"{cur.get(field, '')}\n{val}".strip()
                continue
        elif cur is not None and field == "reading":
            cur[field] = f"{cur.get(field, '')}\n{first}".strip()
    return out


def blocks_from_words(page_lines: list[tuple[int, list[tuple[float, str]]]], code: str) -> dict | None:
    """Fallback for course pages that are not tables. `page_lines` is (page, [(x0, word), ...]) per
    line. The value column starts where the code sits on its 'Course Number' line; words left of it
    are labels (which may wrap over two lines, as in 'Learning / Objectives')."""
    start = None
    for i, (_, words) in enumerate(page_lines):
        text = " ".join(w for _, w in words)
        if code in codes_in(text) and re.match(r"Course\s+(Number|Code|No)", text):
            start = i
            break
    if start is None:
        return None
    words0 = page_lines[start][1]
    x_split = next(x for x, w in words0 if re.match(r"[A-Z]", w) and w not in ("Course", "Number", "Code", "No", "No."))
    b: dict = {"codes": [code], "page": page_lines[start][0], "how": "words"}
    field, pending, held = None, "", ""
    for page, words in page_lines[start + 1:]:
        left = " ".join(w for x, w in words if x < x_split - 2)
        right = " ".join(w for x, w in words if x >= x_split - 2)
        if re.match(r"Course\s+(Number|Code|No)\b", left) and codes_in(right):
            break  # the next course
        if left:
            k = next((x for x in (label(left), pending and label(f"{pending} {left}")) if x in FIELDS), None)
            if k:
                field, pending = k, ""
                if held:  # the line beside the label's first word belongs to the new field
                    b[field] = f"{b.get(field, '')}\n{held}".strip()
                held = ""
            elif any(v.startswith(left.lower() + " ") for v in LABEL_OF):
                pending, held = left, right  # first word of a two-line label
                continue
            else:
                pending = ""
        if held and field:
            b[field] = f"{b.get(field, '')}\n{held}".strip()
        held = ""
        if field and right:
            b[field] = f"{b.get(field, '')}\n{right}".strip()
    return b


def blocks_from_headings(page_lines: list[tuple[int, list[tuple[float, str]]]], code: str) -> dict | None:
    """Fallback for course pages with a header table and the rest as free text under heading
    lines ('Course objectives', 'Course Content', 'Learning Outcomes:')."""
    texts = [(p, " ".join(w for _, w in ws)) for p, ws in page_lines]
    start = next((i for i, (_, t) in enumerate(texts)
                  if re.match(r"Course\s+(Number|Code|No|[A-Z]{2}\s?\d{4})", t) and code in codes_in(t)), None)
    if start is None:
        return None
    b: dict = {"codes": [code], "page": texts[start][0], "how": "headings"}
    field = None
    for page, t in texts[start + 1:]:
        if t.startswith("Course Name") or (re.match(r"Course\b", t) and codes_in(t) and code not in codes_in(t)):
            break  # the next course
        if re.fullmatch(r"\d{1,3}", t):
            continue  # a printed page number
        if (k := label(t)) and k in FIELDS:
            field = k
            continue
        if field:
            b[field] = f"{b.get(field, '')}\n{t}".strip()
    return b


def word_lines(words: list[dict]) -> list[list[tuple[float, str]]]:
    """pdfplumber words -> lines of (x0, text), top to bottom, left to right."""
    lines: list[tuple[float, list]] = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        if lines and abs(lines[-1][0] - w["top"]) < 3:
            lines[-1][1].append((w["x0"], w["text"]))
        else:
            lines.append((w["top"], [(w["x0"], w["text"])]))
    return [sorted(ws) for _, ws in lines]


def clean(text: str | None) -> str | None:
    if not text:
        return None
    lines = [norm(x) for x in text.splitlines()]
    lines = [x for x in lines if x and not re.match(r"(?i)^complies with\b", x)]
    out = re.sub(r"(\w)- (\w)", r"\1-\2", "\n".join(lines)).strip()
    return out or None


def fill(b: dict) -> int:
    return sum(1 for f in FIELDS if b.get(f))


def build(folder: Path, sources: dict[str, dict], electives: list[dict]) -> tuple[list[dict], list[str]]:
    import pdfplumber  # only needed at extraction time

    by_hash = {s["sha256"]: k for k, s in sources.items()}
    found: dict[str, list[dict]] = {}
    word_pages: dict[str, list] = {}
    for pdf_path in sorted(folder.rglob("*.pdf")):
        if not re.search(r"b\.? ?tech|btech|b\.s ", pdf_path.name, re.I) or re.search(r"dual|m\.? ?tech|ph\.?d", pdf_path.name, re.I):
            continue
        if not any(key.lower() in pdf_path.name.lower() for key, _, _ in ex.PROGRAMMES):
            continue
        key = by_hash.get(ex.sha256(pdf_path))
        if key is None:
            raise SystemExit("a curriculum PDF has no sources.csv row with its SHA-256; add it first")
        rows, lines = [], []
        with pdfplumber.open(pdf_path) as pdf:
            for n, page in enumerate(pdf.pages, 1):
                rows += [(n, r) for t in page.extract_tables() for r in t]
                lines += [(n, ln) for ln in word_lines(page.extract_words())]
        word_pages[key] = lines
        for b in blocks_from_tables(rows):
            b["source"] = key
            for c in b["codes"]:
                found.setdefault(c, []).append(b)

    by_code: dict[str, list[dict]] = {}
    for e in electives:
        by_code.setdefault(e["course_code"], []).append(e)
    out, review = [], []
    for code, es in sorted(by_code.items()):
        cands = found.get(code, [])
        for b in cands:
            if not (b.get("objectives") and b.get("outline")) and (h := blocks_from_headings(word_pages[b["source"]], code)):
                for f in FIELDS:
                    if h.get(f) and not clean(b.get(f)):
                        b[f] = h[f]
                        b["how"] = "table+headings"
        if not any(fill(b) for b in cands):
            for key, lines in word_pages.items():
                h = blocks_from_headings(lines, code)
                b = h if h and h.get("objectives") and h.get("outline") else blocks_from_words(lines, code)
                if b and fill(b):
                    b["source"] = key
                    cands.append(b)
        home = {e["source"] for e in es}
        cands = sorted(cands, key=lambda b: (b["source"] not in home, -fill(b), b["page"]))
        title = es[0]["title"]
        row = {"course_code": code, "title": title, "elective_ids": sorted(e["elective_id"] for e in es)}
        notes = []
        if not cands or not fill(cands[0]):
            row.update({f: NP for f in FIELDS})
            row.update({"status": NP, "source": es[0]["source"], "page": None})
            notes.append("no course page for this code in any curriculum PDF; the elective lists name it only")
        else:
            b = cands[0]
            for f in FIELDS:
                row[f] = clean(b.get(f)) or NP
            row.update({"status": "published", "source": b["source"], "page": b["page"]})
            if b.get("title") and clean(b["title"]).lower() != title.lower():
                row["title_on_course_page"] = clean(b["title"])
            if b["how"] == "headings":
                notes.append("course page is free text; fields read from heading lines")
            if b["how"] == "table+headings":
                notes.append("course page is a header table with free text below; fields read from heading lines")
            if b["how"] == "words":
                notes.append("course page is not a table; fields read from word positions, check where each starts and ends")
            if len(b["codes"]) > 1:
                notes.append(f"the course page prints {len(b['codes'])} codes: {', '.join(b['codes'])}")
            if row["objectives"] == NP or row["outline"] == NP:
                missing = [f for f in ("objectives", "outline") if row[f] == NP]
                notes.append(f"the course page has no {' or '.join(missing)}")
            others = sorted({f"{x['source']} p. {x['page']}" for x in cands[1:] if fill(x)})
            if others:
                row["also_on"] = others
        row.update({"as_of": AS_OF, "parse_note": "; ".join(notes) or None, "verified_by": ""})
        if notes:
            review.append(f"{code}: {'; '.join(notes)}")
        out.append(row)
    return out, review


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    sources = {r["source_key"]: r for r in csv.DictReader((HERE / "sources.csv").open())}
    electives = [json.loads(x) for x in (HERE / "open_elective.jsonl").read_text().splitlines() if x.strip()]
    rows, review = build(Path(sys.argv[1]), sources, electives)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    pub = sum(r["status"] == "published" for r in rows)
    print(f"wrote {OUT.name}: {len(rows)} course codes, {pub} with a course page, {len(rows) - pub} not published")
    print(f"{len(review)} rows for a person to check:")
    for line in review:
        print("  -", line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
