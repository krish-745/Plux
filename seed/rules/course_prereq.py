"""Build course_prereq.jsonl: course-to-course prerequisites, as the institute states them (DQ-02, 03, 05).

    python seed/rules/course_prereq.py

The ordinance has one prerequisite rule (R008, 8.4(a)): every first-year course must be passed before any
third-year course. It has no course-by-course rule. So there are two kinds of row:

- `year_gate` (enforced): for each programme, every course of semester 5 or later needs every core course of
  semesters 1 and 2. Derived from R008 and course_columns.jsonl.
- `background` (advice, never enforced): the "Prerequisite" line of a course page
  (elective_syllabus.jsonl, core_syllabus.jsonl), with any real
  course codes it names.

`check(rows, columns)` reports codes that don't resolve, cycles, and prerequisites not offered earlier.
"""

import json
import re
from collections import Counter, defaultdict, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "course_prereq.jsonl"
AS_OF = "2026-12-04"
CODE = re.compile(r"\b([A-Z]{2}\d{4})\b")
NOT_STATED = {"", "not published", "none", "nil", "na", "n/a", "no", "offline", "online"}  # mode words spill in
GATE_FROM_SEM = 5
FIRST_YEAR = (1, 2)


def read_jsonl(name):
    with (HERE / name).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def year_gate(columns, rule):
    by_programme = defaultdict(list)
    for row in columns:
        if row["programme"]:
            by_programme[row["programme"]].append(row)
    rows = []
    for programme, courses in sorted(by_programme.items()):
        first_year = sorted({c["course_code"] for c in courses
                             if c["course_type"] == "Core" and set(c["semester"] or []) <= set(FIRST_YEAR)})
        for course in sorted(courses, key=lambda c: c["course_code"]):
            if min(course["semester"] or [0]) < GATE_FROM_SEM:
                continue
            rows.append({
                "course_code": course["course_code"], "programme": programme, "kind": "year_gate",
                "enforced": True, "requires": first_year, "text": rule["quoted_text"],
                "source": {"rule_id": rule["rule_id"], **rule["clause_ref"]},
                "as_of": AS_OF, "verified_by": "", "rule_verified_by": rule["verified_by"],
            })
    return rows


def background(syllabi):
    rows = []
    for row in syllabi:
        text = " ".join((row.get("prerequisites") or "").split())
        text = re.split(r"\s+Course (?:Learning )?Objectives?\b", text)[0]  # the next field spilling in
        if text.casefold() in NOT_STATED or all(w.casefold() in NOT_STATED for w in text.split()):
            continue
        rows.append({
            "course_code": row["course_code"], "programme": None, "kind": "background", "enforced": False,
            "requires": sorted(set(CODE.findall(text)) - {row["course_code"]}), "text": text,
            "source": {"source": row["source"], "page": row["page"]},
            "as_of": AS_OF, "verified_by": "",
        })
    return rows


def cyclic_nodes(edges):
    """Nodes left after removing every node in acyclic order (same method as evals/data_quality.py)."""
    nxt, incoming = defaultdict(set), Counter()
    for a, b in set(edges):
        nxt[a].add(b)
        incoming[b] += 1
        incoming.setdefault(a, 0)
    ready = deque(n for n, c in incoming.items() if c == 0)
    while ready:
        for b in nxt[ready.popleft()]:
            incoming[b] -= 1
            if incoming[b] == 0:
                ready.append(b)
    return sorted(n for n, c in incoming.items() if c > 0)


def check(rows, columns):
    known = {c["course_code"] for c in columns}
    semesters = defaultdict(set)
    for c in columns:
        semesters[(c["course_code"], c["programme"])].update(c["semester"] or [])
        semesters[(c["course_code"], None)].update(c["semester"] or [])
    edges = [(need, r["course_code"]) for r in rows for need in r["requires"]]
    unresolved = sorted({code for r in rows for code in [r["course_code"], *r["requires"]] if code not in known})
    not_earlier = sorted(
        (r["course_code"], need) for r in rows if r["enforced"] for need in r["requires"]
        if min(semesters[(need, r["programme"])] or {99}) >= min(semesters[(r["course_code"], r["programme"])] or {0})
    )
    return {
        "rows": len(rows),
        "enforced_rows": sum(r["enforced"] for r in rows),
        "background_rows": sum(not r["enforced"] for r in rows),
        "unresolved_codes": unresolved,
        "cycle_nodes": cyclic_nodes(edges),
        "enforced_not_offered_earlier": not_earlier,
    }


def build():
    columns = read_jsonl("course_columns.jsonl")
    rule = next(r for r in read_jsonl("rule.jsonl") if r["rule_id"] == "R008")
    syllabi = read_jsonl("elective_syllabus.jsonl") + read_jsonl("core_syllabus.jsonl")
    rows = year_gate(columns, rule) + background(syllabi)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return rows, check(rows, columns)


if __name__ == "__main__":
    _, report = build()
    print(json.dumps(report, indent=1))
