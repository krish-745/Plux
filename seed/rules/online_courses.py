"""Builds online_course.jsonl from NPTEL's published course list for one semester (T033 step 2).

    python3 -I seed/rules/online_courses.py seed/rules/raw/nptel_jul_dec_2026.csv

The CSV is NPTEL's "Final Course List" sheet, saved once at development time (see README). The app never fetches it.
Its SHA-256 must match the NL row in sources.csv. Credits follow NPTEL's recommended table (source NC); the
institute's own credit transfer still needs DAPC approval (rule R020), so every row is `listed`, never approved.
Standard library only.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NP = "not published"
SEMESTER = "jul-dec-2026"
AS_OF = "2026-12-04"
# NPTEL circular (16 May 2026): recommended credits for courses from the Jan 2026 semester on
CREDITS_BY_WEEKS = {4: 2, 8: 3, 12: 4}
HEADER = "Course ID"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def weeks_of(duration: str) -> int | None:
    m = re.fullmatch(r"(\d+)\s*Weeks?", clean(duration), re.I)
    return int(m.group(1)) if m else None


def nptel_id(r: list[str], head: list[str]) -> str:
    """The numeric NPTEL archive id; the sheet has two 'NPTEL ID' columns, one holding a URL."""
    for i in (i for i, h in enumerate(head) if h == "NPTEL ID"):
        m = re.search(r"(\d{6,})", r[i] if i < len(r) else "")
        if m:
            return m.group(1)
    return NP


def rows_from(csv_path: Path) -> list[dict]:
    raw = list(csv.reader(csv_path.open(newline="")))
    start = next(i for i, r in enumerate(raw) if r and r[0].strip() == HEADER)
    head = [clean(h) for h in raw[start]]
    col = {h: head.index(h) for h in head}  # first occurrence wins (the sheet repeats some headers)
    out = []
    for r in raw[start + 1:]:
        if not r or not r[0].strip().startswith("noc"):
            continue
        get = lambda h: clean(r[col[h]]) if col.get(h) is not None and col[h] < len(r) else ""
        weeks = weeks_of(get("Duration"))
        credits = CREDITS_BY_WEEKS.get(weeks) if weeks else None
        domains = [clean(d) for d in re.split(r",|\n", r[col["Applicable NPTEL Domain"]]) if clean(d)]
        out.append({
            "nptel_course_id": get("Course ID"),
            "nptel_id": nptel_id(r, head),
            "title": get("Course Name"),
            "discipline": get("Discipline"),
            "domains": domains,
            "offering_institute": get("Institute"),
            "duration": get("Duration"),
            "weeks": weeks if weeks else NP,
            "credits": credits if credits else NP,
            "credits_source": "NC" if credits else NP,
            "level": get("UG/PG") or NP,
            "nptel_core_or_elective": get("Core/Elective").capitalize() or NP,
            "run": get("Type"),
            "start": get("Start date"),
            "end": get("End date"),
            "exam": get("Exam date"),
            "semester": SEMESTER,
            "licence": "CC BY-SA (NPTEL course content); listing used as reference data",
            "status": "listed",
            "source": "NL",
            "as_of": AS_OF,
        })
    return out


def main(argv: list[str]) -> int:
    path = Path(argv[1])
    want = {r["source_key"]: r["sha256"] for r in csv.DictReader((HERE / "sources.csv").open())}.get("NL")
    got = sha256(path)
    if want != got:
        print(f"FAIL {path.name} sha256 {got} does not match sources.csv NL ({want})")
        return 1
    rows = rows_from(path)
    (HERE / "online_course.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    np_credits = sum(r["credits"] == NP for r in rows)
    print(f"wrote {len(rows)} online courses ({np_credits} with credits not published: split durations)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
