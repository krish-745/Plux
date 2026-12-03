"""Parse semester tables from programme curriculum PDFs (born-digital, public).

A row is: serial "N.", code (or "CODE Title" on one line), title, then L, T, P, C. Each semester ends
with TOTAL L T P C. The check that matters: the parsed credits of every semester sum to the printed TOTAL.
"""
import re
from pathlib import Path

CODE_RE = re.compile(r"^[A-Z]{2}\d{2}[0-9A-Z]{2}(?:/[A-Z]{2}\d{2}[0-9A-Z]{2})*$")
FIRST_CODE_RE = re.compile(r"^([A-Z]{2}\d{2}[0-9A-Z]{2}(?:/[A-Z]{2}\d{2}[0-9A-Z]{2})*)\s+(.+)$")
SEM_RE = re.compile(r"^SEMESTER\s+([IVX]+)$")  # exact heading line; prose mentions don't match
NUM_RE = re.compile(r"^\d+(?:\.\d+)?$")
GROUP_RE = re.compile(r"^(?:[A-Za-z&/. ]*?)(?:Elective|IDE|Minor)[A-Za-z0-9&/. -]*$", re.I)
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8}


def _nums(lines, i, n):
    vals = lines[i:i + n]
    return [float(v) for v in vals] if len(vals) == n and all(NUM_RE.match(v) for v in vals) else None


def parse_lines(pages: list[list[str]]) -> dict:
    """pages = list of stripped, non-empty lines per page. Returns rows, totals and check results."""
    rows, totals = [], {}
    sem = None
    group = None
    seen: set = set()
    for pno, lines in enumerate(pages, 1):
        i = 0
        while i < len(lines):
            line = lines[i]
            m = SEM_RE.match(line)
            if m and m.group(1).upper() in ROMAN:
                sem, group = ROMAN[m.group(1).upper()], None
            elif not sem and len(line) < 60 and GROUP_RE.match(line) and "L" != line:
                group = line
            elif (sem or group) and re.match(r"^\d{1,2}\.$", line) and i + 1 < len(lines):
                nxt = lines[i + 1]
                if CODE_RE.match(nxt):
                    code, parts, j = nxt, [], i + 2
                elif FIRST_CODE_RE.match(nxt):
                    mm = FIRST_CODE_RE.match(nxt)
                    code, parts, j = mm.group(1), [mm.group(2)], i + 2
                elif sem and not NUM_RE.match(nxt):
                    code, parts, j = None, [nxt], i + 2  # placeholder row, e.g. "Department Elective I"
                else:
                    i += 1
                    continue
                while j < len(lines) and len(parts) < 4 and not _nums(lines, j, 4):
                    parts.append(lines[j])  # titles can wrap onto several lines
                    j += 1
                title = " ".join(parts)
                nums = _nums(lines, j, 4)
                key = (sem, group, code)
                if nums and key in seen:  # the same table is repeated in later syllabus pages
                    i = j + 4
                    continue
                if nums:
                    seen.add(key)
                    rows.append({"semester": sem, "group": None if sem else group, "code": code, "title": title.strip(),
                                 "L": nums[0], "T": nums[1], "P": nums[2], "C": nums[3], "page": pno})
                    i = j + 4
                    continue
            elif sem and line.upper() == "TOTAL":
                nums = _nums(lines, i + 1, 4)
                if nums:
                    totals[sem] = {"L": nums[0], "T": nums[1], "P": nums[2], "C": nums[3], "page": pno}
                    sem = None
            i += 1
    return {"rows": rows, "totals": totals, "checks": check(rows, totals)}


def check(rows, totals) -> list[dict]:
    out = []
    for sem, t in sorted(totals.items()):
        got = round(sum(r["C"] for r in rows if r["semester"] == sem), 2)
        out.append({"semester": sem, "parsed_credits": got, "printed_total": t["C"], "ok": abs(got - t["C"]) < 0.01})
    return out


def parse_pdf(path: Path) -> dict:
    import pymupdf
    with pymupdf.open(path) as doc:
        pages = [[l.strip() for l in pg.get_text().split("\n") if l.strip()] for pg in doc]
    return parse_lines(pages)
