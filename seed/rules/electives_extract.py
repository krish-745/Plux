"""Build open_elective.jsonl from the programme curriculum PDFs (T033 step 2).

    uvx --with pdfplumber python seed/rules/electives_extract.py <folder of curriculum PDFs>

Reads each B.Tech / BS programme PDF locally (no network). Every PDF must match a source row in
sources.csv by SHA-256, or the run stops. The real file paths never enter the output.

What it reads, per programme:
- the semester tables, for the semester of each elective slot (DE-n, IDE-n, HSS Elective-n,
  Specialization Elective);
- the ELECTIVE GROUPS section, for the courses in each slot, up to the minor lists.

Rows a person must look at (wrapped titles, missing group headings, two codes on one row) carry a
`parse_note`, and the run prints them. `verified_by` starts empty (DQ-06).
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "open_elective.jsonl"
NP = "not published"
AS_OF = "2026-12-02"

# file-name keyword -> (programme, offering department)
PROGRAMMES = [
    ("Chemical Engineering", "Chemical Engineering", "Chemical Engineering"),
    ("Civil Engineering", "Civil Engineering", "Civil and Environmental Engineering"),
    ("Chemical Science", "Chemical Science and Technology", "Chemistry"),
    ("Artificial Intelligence", "Artificial Intelligence and Data Science", "Computer Science and Engineering"),
    ("Computer Science and Engineering", "Computer Science and Engineering", "Computer Science and Engineering"),
    ("Electrical and Electronics", "Electrical and Electronics Engineering", "Electrical Engineering"),
    ("Electronics and Communication", "Electronics and Communication Engineering", "Electrical Engineering"),
    ("ECONOMICS", "BS Economics", "Humanities and Social Sciences"),
    ("Mathematics", "Mathematics and Computing", "Mathematics"),
    ("Mechanical", "Mechanical Engineering", "Mechanical Engineering"),
    ("Metallurgical", "Metallurgical and Materials Engineering", "Metallurgical and Materials Engineering"),
    ("Engineering Physics", "Engineering Physics", "Physics"),
]
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8}
NUM = r"(\d+(?:\.\d+)?)"
LTPC = re.compile(rf"(?:^|\s){NUM}\s+{NUM}\s+{NUM}\s+{NUM}\s*$")
CODE = re.compile(r"\b([A-Z]{2}\d{4})\b")
SERIAL = re.compile(r"^\s*(\d+|[ivx]+)\.?\s+")
NOISE = re.compile(r"^(Sl\.|No\.|Code\b|Subject|Course\b|L T P C$|IDE Semester Course|\d+$|\(List of HSS|Semester Code Course)")
DE_HEAD = re.compile(r"^Department(?:al)? Electives?\s*[-–]?\s*([IVX]+)\b")
IDE_BLOCK = re.compile(r"^(IDE\b|Interdisciplinary Elective)")
IDE_SUB = re.compile(r"^IDE\s*[-–]?\s*([IVX]+)\b")
IDE_INLINE = re.compile(r"IDE\s*[-–]?\s*([IVX]+)\s*:?\s*")
HSS_HEAD = re.compile(r"^HSS Elective\s*[-–]?\s*([IVX]+)\b")
SPEC_HEAD = re.compile(r"^Specialization \d+:\s*(.+)$")
SEM_HEAD = re.compile(r"^Semester-(VII|VIII)\b")
STOP = re.compile(r"^(?:Minor\b|Learning Objectives)|SEMESTER I\b(?![IVX])")
PREREQ = re.compile(r"\s*\(Pre-requisite[^)]*\)?\s*")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pages(pdf_path: Path) -> list[str]:
    import pdfplumber  # only needed at extraction time

    with pdfplumber.open(pdf_path) as pdf:
        return [p.extract_text() or "" for p in pdf.pages]


def slot_semesters(texts: list[str]) -> dict[str, int]:
    """Slot -> semester, from the semester tables before ELECTIVE GROUPS."""
    out: dict[str, int] = {}
    sem = None
    for text in texts:
        for line in text.splitlines():
            if "ELECTIVE GROUPS" in line:
                return out
            m = re.search(r"SEMESTER\s+(VIII|VII|VI|V|IV|III|II|I)\b", line)
            if m:
                sem = ROMAN[m.group(1)]
            if sem is None or not LTPC.search(line):
                continue
            if m := re.search(r"IDE\s*[-–]?\s*([IVX]+)\b", line):
                out.setdefault(f"IDE-{m.group(1)}", sem)
            elif m := re.search(r"\bDE\s*[-–]\s*([IVX]+)\b|Department(?:al)? Elective\s*[-–]?\s*([IVX]+)\b", line):
                out.setdefault(f"DE-{m.group(1) or m.group(2)}", sem)
            elif m := re.search(r"HSS Elective\s*[-–]?\s*([IVX]+)\b", line):
                out.setdefault(f"HSS-{m.group(1)}", sem)
    return out


def parse_groups(texts: list[str]) -> list[dict]:
    """The ELECTIVE GROUPS section as raw rows: slot, kind, code(s), title, L, T, P, C, page, notes."""
    lines: list[tuple[int, str]] = []
    on = False
    for i, text in enumerate(texts, 1):
        for line in text.splitlines():
            line = line.strip()
            if "ELECTIVE GROUPS" in line:
                on = True
                continue
            if on and STOP.search(line):
                return _rows(lines)
            if on and line:
                lines.append((i, line))
    return _rows(lines)


def _rows(lines: list[tuple[int, str]]) -> list[dict]:
    rows: list[dict] = []
    kind, slot, sem_hint, implicit = "DE", None, None, 0
    prefix: list[str] = []
    codes_only: list[str] = []
    open_row: dict | None = None  # code line printed without its L T P C
    last: dict | None = None
    after_header = False

    def emit(row: dict) -> None:
        nonlocal last, prefix, codes_only
        if not row["codes"] and codes_only:
            row["codes"] = codes_only[:]
        codes_only = []
        if not row["title"] and prefix:
            text = " ".join(prefix)
            if m := IDE_INLINE.match(text):
                row["slot"], row["kind"] = f"IDE-{m.group(1)}", "IDE"
                text = IDE_INLINE.sub("", text, count=1)
            row["title"] = text
            row["wrapped"] = True
        prefix = []
        rows.append(row)
        last = row

    for page, line in lines:
        if NOISE.match(line):
            continue
        # headers
        if m := DE_HEAD.match(line):
            kind, slot, after_header, prefix = "DE", f"DE-{m.group(1)}", False, []
            continue
        if line.startswith("List of Elective for Semester VII and VIII"):
            kind, slot, after_header, prefix = "SPEC", None, True, []
            continue
        if kind == "SPEC" and (m := SPEC_HEAD.match(line)):
            slot, prefix = f"SPEC:{m.group(1).strip()}", []
            continue
        if kind == "SPEC" and (m := SEM_HEAD.match(line)):
            sem_hint = ROMAN[m.group(1)]
            continue
        if m := HSS_HEAD.match(line):
            kind, slot, after_header, prefix = "HSS", f"HSS-{m.group(1)}", False, []
            continue
        if IDE_BLOCK.match(line) and not LTPC.search(line) and not CODE.search(line) and not re.match(r"IDE\s*[-–]?\s*[IVX]+\s*:", line):
            sub = IDE_SUB.match(line)
            if sub and re.fullmatch(r"IDE\s*[-–]?\s*[IVX]+", line):
                kind, slot = "IDE", f"IDE-{sub.group(1)}"
            elif sub or "other than" in line or "For students" in line or "floated" in line or "Available" in line:
                kind, slot = "IDE", (f"IDE-{sub.group(1)}" if sub else None)
                after_header = not line.rstrip().endswith(")")
            prefix = []
            continue
        if after_header and not LTPC.search(line) and not CODE.search(line):
            after_header = not line.rstrip().endswith(")")  # wrapped header text, e.g. "than Dept. of ME)"
            continue
        after_header = False

        serial = SERIAL.match(line)
        body = SERIAL.sub("", line, count=1)
        codes = CODE.findall(body)
        ltpc = LTPC.search(body)

        if codes and not ltpc:
            text = CODE.sub("", body).strip()
            if not text and len(codes) == 1 and open_row is None:
                if last is not None and last.get("codes_from_neighbours"):
                    last["codes"].append(codes[0])  # a second code printed after the row
                else:
                    codes_only.append(codes[0])
                continue
            open_row = {"codes": codes, "title": text, "page": page, "serial": serial.group(1) if serial else None}
            continue

        if ltpc:
            l, t, p, c = (float(x) for x in ltpc.groups())
            head = body[: ltpc.start()]
            ide_m = IDE_INLINE.search(head)
            head = IDE_INLINE.sub("", head)
            head = re.sub(r"Semester-\d+\s*", "", head)
            wrapped = False
            if open_row is not None:
                row_codes, title, wrapped = open_row["codes"], open_row["title"], True
                num = open_row["serial"] or (serial.group(1) if serial else None)
                page = open_row["page"]
                open_row = None
            else:
                row_codes, title = CODE.findall(head), CODE.sub("", head).strip()
                num = serial.group(1) if serial else None
                wrapped = not title
            if kind == "DE" and (slot is None or (implicit and num == "1")):
                implicit += 1  # no group headings in the text: a list restarting at 1 is the next group
                slot = f"DE-{list(ROMAN)[implicit - 1]}"
            row_slot = f"IDE-{ide_m.group(1)}" if ide_m else slot
            row = {"kind": kind if not ide_m else "IDE", "slot": row_slot or slot, "codes": row_codes,
                   "title": title, "L": l, "T": t, "P": p, "C": c, "page": page, "wrapped": wrapped,
                   "semester": sem_hint if kind == "SPEC" else None, "implicit": bool(implicit) and kind == "DE"}
            row["codes_from_neighbours"] = not row_codes
            emit(row)
            continue

        # a fragment: suffix of a wrapped row (once), else prefix of the next row
        text = SERIAL.sub("", line).strip()
        if last is not None and last["wrapped"] and not last.get("suffixed") and not prefix:
            last["title"] = re.sub(r"(\w)- (\w)", r"\1-\2", f"{last['title']} {text}".strip())
            last["suffixed"] = True
        else:
            prefix.append(text)
    return rows


def build(folder: Path, sources: dict[str, dict]) -> tuple[list[dict], list[str]]:
    by_hash = {s["sha256"]: k for k, s in sources.items()}
    pdfs = sorted(p for p in folder.rglob("*.pdf")
                  if re.search(r"b\.? ?tech|btech|b\.s ", p.name, re.I)
                  and not re.search(r"dual|m\.? ?tech|ph\.?d", p.name, re.I))
    out: dict[tuple, dict] = {}
    review: list[str] = []
    dept_programmes: dict[str, list[str]] = {}
    for _, prog, dept in PROGRAMMES:
        dept_programmes.setdefault(dept, []).append(prog)
    for pdf in pdfs:
        match = next(((prog, dept) for key, prog, dept in PROGRAMMES if key.lower() in pdf.name.lower()), None)
        if match is None:
            continue
        prog, dept = match
        key = by_hash.get(sha256(pdf))
        if key is None:
            raise SystemExit(f"no sources.csv row has the SHA-256 of the {prog} curriculum; add it first")
        texts = pages(pdf)
        sems = slot_semesters(texts)
        for r in parse_groups(texts):
            notes = []
            if r["wrapped"]:
                notes.append("title wrapped over lines in the PDF; check the words")
            if r["implicit"]:
                notes.append("the PDF text has no group headings here; slot inferred from list order")
            if len(r["codes"]) != 1:
                notes.append(f"the PDF prints {len(r['codes'])} codes for this row: {', '.join(r['codes']) or 'none'}")
            if r["kind"] == "IDE" and r["slot"] is None and r["codes"]:
                year = r["codes"][0][2]  # IDE-I sits in year 2, IDE-II in year 3, IDE-III in year 4
                r["slot"] = {"2": "IDE-I", "3": "IDE-II", "4": "IDE-III"}.get(year)
                notes.append("the PDF lists this IDE without its slot; slot inferred from the course code's year")
            if not r["codes"] or r["slot"] is None:
                review.append(f"{prog} p. {r['page']}: skipped a row ({r['title']!r}): no code or no slot")
                continue
            code = r["codes"][0]
            title = r["title"]
            prereq = NP
            if PREREQ.search(title):
                prereq = "an outside partner course (named in the source)"
                title = PREREQ.sub(" ", title).strip()
            kind = r["kind"]
            if kind == "SPEC":
                semester = r["semester"]
            else:
                semester = sems.get(r["slot"]) or sems.get(r["slot"].replace("-", "-", 1)) or NP
            if kind == "DE":
                open_to, excluded = [prog], []
                rid = (prog, r["slot"], code)
            elif kind == "SPEC":
                open_to, excluded = [prog], []
                rid = (prog, r["slot"], code)
            elif kind == "IDE":
                open_to, excluded = ["every B.Tech / BS programme except the offering department's"], dept_programmes[dept]
                rid = ("IDE", r["slot"], code)
            else:  # HSS electives: the list is for every B.Tech / BS programme
                open_to, excluded = ["every B.Tech / BS programme"], []
                rid = ("HSS", r["slot"], code)
            if rid in out:
                out[rid].setdefault("also_listed_in", []).append(f"{key} p. {r['page']}")
                continue
            out[rid] = {
                "elective_id": ":".join(x.lower().replace(" ", "-") for x in rid),
                "course_code": code, "title": title, "offering_dept": dept,
                "programme": prog if kind in ("DE", "SPEC") else None,
                "slot": r["slot"], "course_type": kind,
                "open_to": open_to, "excluded_for": excluded,
                "semester": semester,
                "parity": ("odd" if semester % 2 else "even") if isinstance(semester, int) else NP,
                "L": r["L"], "T": r["T"], "P": r["P"], "credits": r["C"],
                "mode": NP, "prerequisites": prereq, "seats": NP,
                "source": key, "page": r["page"], "as_of": AS_OF,
                "parse_note": "; ".join(notes) or None, "verified_by": "",
            }
            if notes:
                review.append(f"{rid}: {'; '.join(notes)}")
    # the same code with two titles is a source typo a person settles
    titles: dict[str, set] = {}
    for row in out.values():
        titles.setdefault(row["course_code"], set()).add(row["title"].lower())
    for code, ts in sorted(titles.items()):
        if len(ts) > 1:
            review.append(f"{code} has {len(ts)} titles in the PDFs: {sorted(ts)}")
    rows = sorted(out.values(), key=lambda r: r["elective_id"])
    return rows, review


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    sources = {r["source_key"]: r for r in csv.DictReader((HERE / "sources.csv").open())}
    rows, review = build(Path(sys.argv[1]), sources)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["programme"] or r["course_type"]] = counts.get(r["programme"] or r["course_type"], 0) + 1
    print(f"wrote {OUT.name}: {len(rows)} rows")
    for k, v in sorted(counts.items()):
        print(f"  {v:3d}  {k}")
    print(f"{len(review)} rows for a person to check:")
    for line in review:
        print("  -", line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
