"""Build course_columns.jsonl: the five new `course` fields of T033 step 3, for every course.

    uvx --with pdfplumber python seed/rules/course_columns.py <folder of curriculum PDFs>

Fields per (course_code, programme): course_type, mode, semester_offered (odd, even or both), the
masked source locator (`source`, a sources.csv key, plus `page`) and as_of.

- Core courses come from the semester tables of the same programme PDFs electives_extract.py reads
  (no network; every PDF must match a sources.csv row by SHA-256).
- Electives come from open_elective.jsonl, so the two files never disagree.
- `minor_of` lists the minors (minor.jsonl) that use the course; a code that is only in a minor gets
  a row with course_type `minor`.
- semester_offered is across every programme: a code taught in an odd semester for one programme and
  an even one for another is `both`.
- Paired codes (`PH1101/PH1201`: half the class takes each, one semester apart) give two rows; the
  second code sits in the other semester of the same year.

The real course codes stay here, as in the rest of seed/rules; kg/ maps them to aliases on load.
`verified_by` starts empty (DQ-06).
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

OUT = HERE / "course_columns.jsonl"
AS_OF = "2026-12-04"
NP = ex.NP
SEM = re.compile(r"SEMESTER\s+(VIII|VII|VI|V|IV|III|II|I)\b")
ROW = re.compile(r"^\s*(?:\d+\.?\s+)?([A-Z]{2}\d{4}(?:\s*/\s*[A-Z]{2}\d{4})*)\s*(.*?)\s*"
                 rf"{ex.NUM}\s+{ex.NUM}\s+{ex.NUM}\s+{ex.NUM}\s*$")
SKIP = re.compile(r"^(Sl\.|No\.|Subject|TOTAL\b|Minor\b|\d+$|\*|Note\b|=)")


def mode_of(text: str) -> str:
    """The course page's Learning Mode, as offline, online, blended or not published."""
    t = re.sub(r"[\s\-–]+", "", text or "").casefold()
    if not t or t == NP.replace(" ", ""):
        return NP
    online = "online" in t.replace("offline", "")
    in_person = any(w in t for w in ("offline", "lecture", "classroom", "class", "practical", "lab", "tutorial",
                                     "physical", "inperson", "workshop", "handson", "experiment", "discussion", "assignment", "demonstration"))
    if online:
        return "blended" if in_person else "online"
    return "offline" if in_person else NP


def syllabus_modes() -> dict[str, str]:
    """Learning Mode text by course code, from the elective and core syllabus files when they exist."""
    out: dict[str, str] = {}
    for name in ("elective_syllabus.jsonl", "core_syllabus.jsonl"):
        path = HERE / name
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    if r.get("mode") and r["mode"] != NP:
                        out.setdefault(r["course_code"], " ".join(r["mode"].split()))
    return out


def year_of(sem: int, codes: list[str]) -> list[int]:
    """A paired code (CE1101/CE1201) can fall in either semester of its year, by section; a single code keeps its own."""
    if len(codes) < 2:
        return [sem]
    first = sem if sem % 2 else sem - 1
    return [first, first + 1]


def parity(sem: int) -> str:
    return "odd" if sem % 2 else "even"


def core_rows(texts: list[str]) -> list[dict]:
    """Rows of the semester tables (before ELECTIVE GROUPS) with a real code and an L-T-P-C.

    Slot rows (HS21XX, XX22PQ, CS32XX) have no real code and are left to the electives.
    A row with no title on its line takes the line before and the line after (a wrapped title).
    """
    lines: list[tuple[int, str]] = []
    for i, text in enumerate(texts, 1):
        for line in text.splitlines():
            if "ELECTIVE GROUPS" in line:
                return _core(lines)
            lines.append((i, line.strip()))
    return _core(lines)


SERIAL_CODE = re.compile(r"^\s*\d+\.?\s+[A-Z]{2}\d{4}")
NO_CODE = re.compile(rf"^\s*\d+\.\s+[A-Za-z][^/]*?\s{ex.NUM}\s+{ex.NUM}\s+{ex.NUM}\s+{ex.NUM}\s*$")


PLACEHOLDER = re.compile(r"\b[A-Z]{2}\d{2}[A-Z]{2}\b|\bXX\d")


def _plain(line: str) -> bool:
    """A line that can only be part of a wrapped title."""
    return bool(line) and not (SEM.search(line) or ROW.match(line) or SKIP.match(line)
                               or SERIAL_CODE.match(line) or ex.LTPC.search(line))


def _wrapped(line: str) -> bool:
    m = ROW.match(line)
    return bool(m) and not m.group(2).strip()


def _core(lines: list[tuple[int, str]]) -> list[dict]:
    out: list[dict] = []
    sem = None
    for n, (page, line) in enumerate(lines):
        if m := SEM.search(line):
            sem = ex.ROMAN[m.group(1)]
            continue
        m = ROW.match(line)
        if sem is not None and not m and NO_CODE.match(line) and not PLACEHOLDER.search(line):
            t = re.sub(rf"^\s*\d+\.\s+|\s+{ex.NUM}\s+{ex.NUM}\s+{ex.NUM}\s+{ex.NUM}\s*$", "", line)
            L, T, P, C = (float(x) for x in ex.LTPC.search(line).groups())
            out.append({"code": None, "codes": [], "title": t.strip(), "semester": sem,
                        "L": L, "T": T, "P": P, "C": C, "page": page, "note": None})
            continue
        if sem is None or not m:
            continue
        codes = [c.strip() for c in m.group(1).split("/")]
        title, note = m.group(2).strip(), None
        before, i = [], n - 1
        while title and i >= 0 and _plain(lines[i][1]):
            before.insert(0, lines[i][1])
            i -= 1
        above = " ".join(before)
        if title and above.count("(") > above.count(")"):
            # the row line holds the middle of a title that opens above it and closes below it
            after, i = [], n + 1
            while i < len(lines) and _plain(lines[i][1]) and "(" not in lines[i][1]:
                after.append(lines[i][1])
                i += 1
                if after[-1].count(")") > after[-1].count("("):
                    break
            title = " ".join(before + [title] + after)
            note = "title wrapped over lines in the PDF; check the words"
        if not title:
            before, after = [], []
            i = n - 1
            while i >= 0 and _plain(lines[i][1]):
                before.insert(0, lines[i][1])
                i -= 1
            i_before = i
            i = n + 1
            while i < len(lines) and _plain(lines[i][1]):
                after.append(re.sub(r"^\d+\.\s+", "", lines[i][1]))
                i += 1
            # between two wrapped rows, the first plain line ends the upper title and the rest start the lower one
            if before and i_before >= 0 and _wrapped(lines[i_before][1]):
                before = before[1:]
            if after and i < len(lines) and _wrapped(lines[i][1]):
                after = after[:1]
            title = " ".join(before + after)
            note = "title wrapped over lines in the PDF; check the words"
        L, T, P, C = (float(x) for x in m.groups()[2:6])
        for k, code in enumerate(codes):
            notes = [x for x in (note,) if x]
            if len(codes) > 1:
                notes.append(f"paired code {'/'.join(codes)}: either code can fall in either semester of the year, "
                             "by section")
            out.append({"code": code, "codes": codes, "title": title, "semester": sem, "L": L, "T": T, "P": P, "C": C,
                        "page": page, "note": "; ".join(notes) or None})
    return out


def build(folder: Path, sources: dict[str, dict], electives: list[dict], minors: list[dict]) -> tuple[list[dict], list[str]]:
    by_hash = {s["sha256"]: k for k, s in sources.items()}
    pdfs = sorted(p for p in folder.rglob("*.pdf")
                  if re.search(r"b\.? ?tech|btech|b\.s ", p.name, re.I)
                  and not re.search(r"dual|m\.? ?tech|ph\.?d", p.name, re.I))
    rows: dict[tuple, dict] = {}
    review: list[str] = []
    nocode: list[tuple] = []
    titled: dict[str, list[str]] = {}  # title -> codes, from rows that print them
    for m in minors:
        for slot in m["slots"]:
            for c in slot["courses"]:
                if c.get("title"):
                    titled.setdefault(c["title"].lower(), [c["code"]])
    for pdf in pdfs:
        match = next((prog for key, prog, _ in ex.PROGRAMMES if key.lower() in pdf.name.lower()), None)
        if match is None:
            continue
        key = by_hash.get(ex.sha256(pdf))
        if key is None:
            raise SystemExit(f"no sources.csv row has the SHA-256 of the {match} curriculum; add it first")
        found = core_rows(ex.pages(pdf))
        if not found:
            review.append(f"{match}: no core rows read from the semester tables")
        for r in found:
            if r["code"] is None:
                nocode.append((match, key, r))
                continue
            titled.setdefault(r["title"].lower(), r["codes"])
            rid = (r["code"], match)
            if rid in rows:
                continue
            rows[rid] = {"course_code": r["code"], "title": r["title"], "programme": match,
                         "course_type": "Core", "slot": None, "semester": year_of(r["semester"], r["codes"]),
                         "L": r["L"], "T": r["T"], "P": r["P"], "credits": r["C"],
                         "source": key, "page": r["page"], "parse_note": r["note"]}
            if r["note"] and "wrapped" in r["note"]:
                review.append(f"{rid}: {r['note']}")
    for match, key, r in nocode:  # the PDF prints the course without a code: take it from the same title elsewhere
        codes = titled.get(r["title"].lower())
        if not codes:
            review.append(f"{match} p. {r['page']}: semester {r['semester']} course {r['title']!r} has no code in the PDF or elsewhere; left out")
            continue
        for k, code in enumerate(codes):
            rid = (code, match)
            if rid in rows:
                continue
            rows[rid] = {"course_code": code, "title": r["title"], "programme": match,
                         "course_type": "Core", "slot": None, "semester": year_of(r["semester"], codes),
                         "L": r["L"], "T": r["T"], "P": r["P"], "credits": r["C"],
                         "source": key, "page": r["page"],
                         "parse_note": f"the PDF prints no code; {'/'.join(codes)} taken from the same title elsewhere"}
            review.append(f"{rid}: code taken from the same title elsewhere ({'/'.join(codes)})")
    for e in electives:
        rid = (e["course_code"], e["programme"])
        if rid in rows:
            row = rows[rid]
            if isinstance(e["semester"], int) and e["semester"] not in row["semester"]:
                row["semester"].append(e["semester"])
            if e["slot"] and row["slot"] and e["slot"] != row["slot"]:
                also = f"also in {e['slot']}"
                row["parse_note"] = "; ".join(x for x in (row["parse_note"], also) if x)
            continue
        rows[rid] = {"course_code": e["course_code"], "title": e["title"], "programme": e["programme"],
                     "course_type": e["course_type"], "slot": e["slot"],
                     "semester": [e["semester"]] if isinstance(e["semester"], int) else [],
                     "L": e["L"], "T": e["T"], "P": e["P"], "credits": e["credits"],
                     "source": e["source"], "page": e["page"], "parse_note": e["parse_note"]}
    minor_of: dict[str, list[str]] = {}
    minor_course: dict[str, dict] = {}
    for m in minors:
        for slot in m["slots"]:
            for c in slot["courses"]:
                minor_of.setdefault(c["code"], []).append(m["minor_id"])
                src = m.get("source")
                if isinstance(src, list):
                    src = next((x for x in src if x.startswith("C-")), "+".join(src))
                minor_course.setdefault(c["code"], {**c, "source": src, "page": m.get("page")})
    have = {code for code, _ in rows}
    for code, c in minor_course.items():
        if code not in have:
            sem = c.get("semester")
            rows[(code, None)] = {"course_code": code, "title": c["title"], "programme": None,
                                  "course_type": "minor", "slot": None,
                                  "semester": [sem] if isinstance(sem, int) else [],
                                  "L": None, "T": None, "P": None, "credits": c.get("credits"),
                                  "source": c.get("source") or NP, "page": c.get("page"),
                                  "parse_note": "only in a minor's course list"}
    modes = syllabus_modes()
    parities: dict[str, set] = {}
    for (code, _), row in rows.items():
        parities.setdefault(code, set()).update(parity(s) for s in row["semester"])
    out = []
    for (code, prog), row in sorted(rows.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        p = parities[code]
        row["semester"] = sorted(row["semester"])
        row["semester_offered"] = "both" if len(p) == 2 else (next(iter(p)) if p else NP)
        row["mode_text"] = modes.get(code, NP)
        row["mode"] = mode_of(row["mode_text"])
        row["minor_of"] = sorted(set(minor_of.get(code, [])))
        row["as_of"] = AS_OF
        row["verified_by"] = ""
        out.append(row)
    return out, review


def load_jsonl(name: str) -> list[dict]:
    return [json.loads(x) for x in (HERE / name).read_text().splitlines() if x.strip()]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    sources = {r["source_key"]: r for r in csv.DictReader((HERE / "sources.csv").open())}
    rows, review = build(Path(sys.argv[1]), sources, load_jsonl("open_elective.jsonl"), load_jsonl("minor.jsonl"))
    # keep hand checks across reruns
    if OUT.exists():
        done = {(r["course_code"], r["programme"]): r["verified_by"] for r in load_jsonl(OUT.name)}
        for r in rows:
            r["verified_by"] = done.get((r["course_code"], r["programme"]), "")
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    counts: dict[tuple, int] = {}
    for r in rows:
        k = (r["programme"] or "(any programme)", r["course_type"])
        counts[k] = counts.get(k, 0) + 1
    print(f"wrote {OUT.name}: {len(rows)} rows")
    for k, v in sorted(counts.items()):
        print(f"  {v:3d}  {k[0]} / {k[1]}")
    print(f"{len(review)} rows for a person to check:")
    for line in review:
        print("  -", line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
