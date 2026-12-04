"""Checks for the minor, rule and elective tables (T033; PRD v2 06 §6.10 DQ-01, DQ-02, DQ-06, DQ-12, DQ-14).

    python3 seed/rules/check.py            # fails on any broken row; lists rows still waiting for a person
    python3 seed/rules/check.py --release  # also fails while any row has no verified_by (DQ-06)
    python3 seed/rules/check.py --evidence # also writes dq_evidence.json for evals/data_quality.py

Standard library only, so the planner, the loader and CI can all run it.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NP = "not published"
RULE_STATUS = {"published", "team-confirmed", NP}
SLOT_KIND = {"required", "choose"}
ELECTIVE_TYPE = {"DE", "IDE", "HSS", "SPEC"}
COURSE_TYPE = ELECTIVE_TYPE | {"Core", "minor"}
ELECTIVE_SLOT = re.compile(r"^((DE|IDE|HSS)-[IVX]+|SPEC:.+)$")
# DQ-12: the four rules Adobe's guidelines name, each present or marked "not published"
DQ12 = {"credit limit": {"credit_max_sem"}, "minor eligibility": {"minor_cgpa"},
        "online credit": {"online_credit_cap"}, "prerequisite": {"prerequisite"}}
COURSE = re.compile(r"^[A-Z]{2}\d{4}$")
# NPTEL's recommended credits by course length (source NC); a split or odd duration has none
ONLINE_CREDITS = {4: 2, 8: 3, 12: 4}
MATCH_STATUS = "suggested: needs DAPC earmark (R020)"
URL = re.compile(r"https?://|www\.|\.ac\.in|\.edu\b", re.I)


def load(name: str, here: Path = HERE) -> list[dict]:
    return [json.loads(line) for line in (here / name).read_text().splitlines() if line.strip()]


def check(release: bool = False, here: Path = HERE) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    waiting: list[str] = []
    sources = {r["source_key"]: r for r in csv.DictReader((here / "sources.csv").open())}
    minors, rules = load("minor.jsonl", here), load("rule.jsonl", here)

    # DQ-14: every source row has a title, a section and a hash or an explicit "not on file"
    for k, s in sources.items():
        for f in ("title", "section_or_pages", "retrieved", "sha256", "locator"):
            if not s.get(f):
                errors.append(f"sources.csv {k}: empty {f}")
        if s["sha256"] not in ("not on file", "in repo") and not re.fullmatch(r"[0-9a-f]{64}", s["sha256"]):
            errors.append(f"sources.csv {k}: sha256 is neither a hash nor 'not on file'")

    # DQ-01 and DQ-02 for minors
    seen = set()
    for m in minors:
        mid = m.get("minor_id")
        for f in ("minor_id", "title", "offering_dept", "excluded_programmes", "cgpa_min", "credits_total", "slots",
                  "max_seats", "source", "page", "as_of"):
            if f not in m:
                errors.append(f"minor {mid}: missing {f}")
        if mid in seen:
            errors.append(f"minor {mid}: duplicate id")
        seen.add(mid)
        if not (isinstance(m.get("cgpa_min"), (int, float)) or m.get("cgpa_min") == NP):
            errors.append(f"minor {mid}: cgpa_min must be a number or '{NP}'")
        codes, total = [], 0.0
        for s in m.get("slots", []):
            if s.get("kind") not in SLOT_KIND:
                errors.append(f"minor {mid}: slot kind {s.get('kind')!r}")
            cs = s.get("courses") or []
            if s.get("kind") == "choose" and not (isinstance(s.get("choose"), int) and 0 < s["choose"] < len(cs)):
                errors.append(f"minor {mid}: a choose slot needs 0 < choose < its course count")
            for c in cs:
                if not COURSE.match(str(c.get("code"))):
                    errors.append(f"minor {mid}: bad course code {c.get('code')!r}")
                if not isinstance(c.get("credits"), (int, float)) or c["credits"] <= 0:
                    errors.append(f"minor {mid}: {c.get('code')} has no credits")
                codes.append(c.get("code"))
            picked = sorted((c["credits"] for c in cs), reverse=True)
            total += sum(picked if s.get("kind") == "required" else picked[: s.get("choose") or 0])
        if len(codes) != len(set(codes)):
            errors.append(f"minor {mid}: a course appears twice")
        if m.get("credits_basis") == "sum of rows" and abs(total - m["credits_total"]) > 1e-9:
            errors.append(f"minor {mid}: credits_total {m['credits_total']} is not the sum {total}")
        for k in m.get("source", []):
            if k not in sources:
                errors.append(f"minor {mid}: source {k} not in sources.csv")
        if not m.get("verified_by"):
            waiting.append(f"minor {mid}")

    # DQ-01, DQ-02, DQ-06 and DQ-14 for rules
    ids = set()
    for r in rules:
        rid = r.get("rule_id")
        for f in ("rule_id", "kind", "value", "applies_to", "clause_ref", "quoted_text", "status", "as_of"):
            if f not in r:
                errors.append(f"rule {rid}: missing {f}")
        if rid in ids:
            errors.append(f"rule {rid}: duplicate id")
        ids.add(rid)
        if r.get("status") not in RULE_STATUS:
            errors.append(f"rule {rid}: status {r.get('status')!r}")
        if r.get("status") == NP and r.get("value") != NP:
            errors.append(f"rule {rid}: status says not published but a value is set")
        ref = r.get("clause_ref") or {}
        if ref.get("source") not in sources:
            errors.append(f"rule {rid}: source {ref.get('source')!r} not in sources.csv")
        if not ref.get("clause"):
            errors.append(f"rule {rid}: no clause or section")
        if not (r.get("quoted_text") or "").strip():
            errors.append(f"rule {rid}: no quoted_text")
        if not r.get("verified_by"):
            waiting.append(f"rule {rid} ({r.get('kind')})")

    # DQ-01, DQ-02, DQ-06 and DQ-14 for elective courses (open_elective.jsonl, from the curriculum PDFs)
    electives = load("open_elective.jsonl", here) if (here / "open_elective.jsonl").exists() else []
    eids, titles = set(), {}
    for e in electives:
        eid = e.get("elective_id")
        for f in ("elective_id", "course_code", "title", "offering_dept", "slot", "course_type", "open_to",
                  "excluded_for", "semester", "parity", "credits", "mode", "prerequisites", "source", "page", "as_of"):
            if f not in e:
                errors.append(f"elective {eid}: missing {f}")
        if eid in eids:
            errors.append(f"elective {eid}: duplicate id")
        eids.add(eid)
        if e.get("course_type") not in ELECTIVE_TYPE:
            errors.append(f"elective {eid}: course_type {e.get('course_type')!r}")
        if not COURSE.match(str(e.get("course_code"))):
            errors.append(f"elective {eid}: bad course code {e.get('course_code')!r}")
        if not ELECTIVE_SLOT.match(str(e.get("slot"))):
            errors.append(f"elective {eid}: slot {e.get('slot')!r}")
        if e.get("course_type") in ("DE", "SPEC") and not e.get("programme"):
            errors.append(f"elective {eid}: a departmental elective needs its programme")
        if not (isinstance(e.get("semester"), int) and 1 <= e["semester"] <= 8 or e.get("semester") == NP):
            errors.append(f"elective {eid}: semester {e.get('semester')!r}")
        if e.get("parity") not in ("odd", "even", NP):
            errors.append(f"elective {eid}: parity {e.get('parity')!r}")
        if not isinstance(e.get("credits"), (int, float)) or e["credits"] <= 0:
            errors.append(f"elective {eid}: no credits")
        if e.get("source") not in sources:
            errors.append(f"elective {eid}: source {e.get('source')!r} not in sources.csv")
        if not isinstance(e.get("page"), int):
            errors.append(f"elective {eid}: no page")
        titles.setdefault(e.get("course_code"), set()).add(str(e.get("title")).lower())
        if not e.get("verified_by"):
            waiting.append(f"elective {eid}" + (f" ({e['parse_note']})" if e.get("parse_note") else ""))
    for code, ts in sorted(titles.items()):
        same = [e for e in electives if e.get("course_code") == code]
        seen = all(e.get("verified_by") and "two titles" in (e.get("parse_note") or "") for e in same)
        if len(ts) > 1 and not seen:  # a person must note and sign off a source typo before release
            waiting.append(f"course {code} has {len(ts)} titles in the PDFs: {sorted(ts)}")

    # T033 step 3: the new course columns (course_columns.jsonl). Unchecked rows are counted, not release-blocking:
    # they stay proposed until a person checks them, and the kg load reads verified_by.
    courses = load("course_columns.jsonl", here) if (here / "course_columns.jsonl").exists() else []
    cids = set()
    for c in courses:
        cid = (c.get("course_code"), c.get("programme"))
        for f in ("course_code", "title", "programme", "course_type", "mode", "semester", "semester_offered",
                  "source", "page", "as_of", "verified_by"):
            if f not in c:
                errors.append(f"course {cid}: missing {f}")
        if cid in cids:
            errors.append(f"course {cid}: duplicate (course_code, programme)")
        cids.add(cid)
        if not COURSE.match(str(c.get("course_code"))):
            errors.append(f"course {cid}: bad course code")
        if c.get("course_type") not in COURSE_TYPE:
            errors.append(f"course {cid}: course_type {c.get('course_type')!r}")
        if c.get("semester_offered") not in ("odd", "even", "both", NP):
            errors.append(f"course {cid}: semester_offered {c.get('semester_offered')!r}")
        if not all(isinstance(x, int) and 1 <= x <= 8 for x in c.get("semester") or []):
            errors.append(f"course {cid}: semester {c.get('semester')!r}")
        if c.get("source") not in sources:
            errors.append(f"course {cid}: source {c.get('source')!r} not in sources.csv")
    unchecked = sum(1 for c in courses if not c.get("verified_by"))

    # Elective syllabi (elective_syllabus.jsonl, from the course pages of the curriculum PDFs): one row per elective
    # code. Unchecked rows are counted, not release-blocking, like the course columns.
    syllabi = load("elective_syllabus.jsonl", here) if (here / "elective_syllabus.jsonl").exists() else []
    if syllabi:
        by_code = {}
        for r in syllabi:
            code = r.get("course_code")
            for f in ("course_code", "title", "elective_ids", "objectives", "outline", "status", "source", "as_of",
                      "verified_by"):
                if f not in r:
                    errors.append(f"syllabus {code}: missing {f}")
            if code in by_code:
                errors.append(f"syllabus {code}: duplicate course code")
            by_code[code] = r
            if r.get("status") not in ("published", NP):
                errors.append(f"syllabus {code}: status {r.get('status')!r}")
            if r.get("status") == "published" and not (isinstance(r.get("page"), int) and r.get("source") in sources):
                errors.append(f"syllabus {code}: a published syllabus needs its source and page")
            if r.get("status") == "published" and r.get("objectives") == NP and r.get("outline") == NP:
                errors.append(f"syllabus {code}: published with neither objectives nor outline")
            if r.get("status") == NP and any(r.get(f) != NP for f in ("objectives", "outline")):
                errors.append(f"syllabus {code}: status not published but has text")
            for f in ("objectives", "outline", "description", "outcomes"):
                if re.search(r"\.ac\.in|<institute-host>", str(r.get(f))):
                    errors.append(f"syllabus {code}: {f} has an institute address")
        missing = {e["course_code"] for e in electives} - set(by_code)
        if missing:
            errors.append(f"elective_syllabus.jsonl lacks {len(missing)} elective codes; rerun syllabus_extract.py")
    syllabus_unchecked = sum(1 for r in syllabi if not r.get("verified_by"))

    # Online courses (online_course.jsonl, NPTEL's list for one semester) and the suggested matches
    # (online_match.jsonl). Matches are suggestions: the DAPC earmarks a course before it counts (R020).
    online = load("online_course.jsonl", here) if (here / "online_course.jsonl").exists() else []
    oids = set()
    for o in online:
        oid = o.get("nptel_course_id")
        for f in ("nptel_course_id", "nptel_id", "title", "discipline", "weeks", "credits", "credits_source", "level",
                  "semester", "status", "source", "as_of"):
            if f not in o:
                errors.append(f"online {oid}: missing {f}")
        if oid in oids:
            errors.append(f"online {oid}: duplicate id")
        oids.add(oid)
        if not re.fullmatch(r"noc\d{2}-[a-z]+\d+", str(oid)):
            errors.append(f"online {oid}: bad NPTEL course id")
        if o.get("status") != "listed":
            errors.append(f"online {oid}: status {o.get('status')!r} (only 'listed'; approval is the DAPC's)")
        want = ONLINE_CREDITS.get(o.get("weeks"), NP)
        if o.get("credits") != want:
            errors.append(f"online {oid}: {o.get('weeks')} weeks should give credits {want!r}, not {o.get('credits')!r}")
        for k in (o.get("source"), o.get("credits_source")):
            if k != NP and k not in sources:
                errors.append(f"online {oid}: source {k!r} not in sources.csv")
    matches = load("online_match.jsonl", here) if (here / "online_match.jsonl").exists() else []
    kinds_by_code: dict[str, set] = {}
    for c in courses:
        kinds_by_code.setdefault(c.get("course_code"), set()).add(c.get("course_type"))
    for m in matches:
        mid = (m.get("course_code"), m.get("nptel_course_id"))
        for f in ("course_code", "nptel_course_id", "rank", "score", "confidence", "status", "verdict", "verified_by"):
            if f not in m:
                errors.append(f"online match {mid}: missing {f}")
        if m.get("nptel_course_id") not in oids:
            errors.append(f"online match {mid}: NPTEL course not in online_course.jsonl")
        types = kinds_by_code.get(m.get("course_code"))
        if not types:
            errors.append(f"online match {mid}: course code not in course_columns.jsonl")
        elif types == {"Core"}:
            errors.append(f"online match {mid}: a Core course can't be substituted (R019)")
        if m.get("status") != MATCH_STATUS or "approved" in json.dumps(m).lower():
            errors.append(f"online match {mid}: must stay a suggestion ({MATCH_STATUS!r}), never approved")
        if m.get("verified_by") and m.get("verdict") not in ("good", "weak", "wrong"):
            errors.append(f"online match {mid}: a checked match needs verdict good, weak or wrong")

    # DQ-12
    kinds = {r["kind"] for r in rules}
    for name, need in DQ12.items():
        if not need & kinds:
            errors.append(f"DQ-12: no row for {name}")

    # Anonymity: no real address anywhere in these tables (sources.csv masks the host)
    for f in ("minor.jsonl", "rule.jsonl", "sources.csv", "open_elective.jsonl", "course_columns.jsonl",
              "online_course.jsonl", "online_match.jsonl"):
        if not (here / f).exists():
            continue
        for i, line in enumerate((here / f).read_text().splitlines(), 1):
            if URL.search(line):
                errors.append(f"{f}:{i}: looks like a real web address; mask it as <institute-host>/…")

    # The planner's rule.csv must match rule.jsonl
    import export_planner
    csv_path = here / "rule.csv"
    if not csv_path.exists() or csv_path.read_text() != export_planner.render(rules):
        errors.append("rule.csv is out of date; run python3 seed/rules/export_planner.py")
    if electives and export_planner.with_oe(rules, electives) != rules:
        errors.append("the OE- open_elective rows in rule.jsonl are out of date; run python3 seed/rules/export_planner.py")

    if release:
        errors += [f"DQ-06: {w} has no verified_by" for w in waiting]
    if courses:
        waiting_courses[:] = [unchecked, len(courses)]
    if matches:
        waiting_online[:] = [len(online), len(matches), len({m["course_code"] for m in matches}),
                             sum(bool(m.get("verified_by")) for m in matches)]
    if syllabi:
        waiting_syllabi[:] = [syllabus_unchecked, len(syllabi), sum(r.get("status") == "published" for r in syllabi)]
    return errors, waiting


waiting_courses: list[int] = []
waiting_syllabi: list[int] = []
waiting_online: list[int] = []


RULE_FILES = ("course_columns.jsonl", "course_prereq.jsonl", "core_syllabus.jsonl", "elective_syllabus.jsonl",
              "minor.jsonl", "open_elective.jsonl", "rule.jsonl")


def evidence(here: Path = HERE) -> dict:
    """Counts the DQ suite can read: one block per check tech-3 owns or shares (DQ-02 to 06, 10, 13, 14)."""
    sys.path.insert(0, str(here))
    import course_prereq  # noqa: PLC0415  stdlib only

    columns = load("course_columns.jsonl", here)
    prereq = load("course_prereq.jsonl", here)
    with (here / "course_code_map.csv").open(encoding="utf-8", newline="") as f:
        mapping = list(csv.DictReader(f))
    with (here / "reconcile.csv").open(encoding="utf-8", newline="") as f:
        diffs = list(csv.DictReader(f))
    with (here / "sources.csv").open(encoding="utf-8", newline="") as f:
        sources = {r["source_key"]: r for r in csv.DictReader(f)}
    files = {name: load(name, here) for name in RULE_FILES}

    def resolves(row):
        src = row.get("source") or row.get("clause_ref") or {}
        keys = [src] if isinstance(src, str) else src if isinstance(src, list) else [src.get("source") or src.get("rule_id")]
        return bool(keys) and all(k in sources or k in rule_ids for k in keys)

    rule_ids = {r["rule_id"] for r in files["rule.jsonl"]}

    return {
        "code_map": {"graph_courses": len(mapping), "matched": sum(r["status"] in ("matched", "paired") for r in mapping),
                     "paired": sum(r["status"] == "paired" for r in mapping)},
        "prerequisites": course_prereq.check(prereq, columns),
        "reconcile": {"compared": sum(r["status"] in ("matched", "paired") for r in mapping),
                      "differences": {f: sum(d["field"] == f for d in diffs) for f in ("title", "semester", "credits")}},
        "verified": {name: {"rows": len(rows), "verified_by": sum(bool(r.get("verified_by")) for r in rows)}
                     for name, rows in files.items()},
        "course_fields": {"rows": len(columns), "mode_stated": sum(r.get("mode") not in (None, NP) for r in columns),
                          "mode_not_published": sum(r.get("mode") == NP for r in columns)},
        "as_of": {name: sum(bool(r.get("as_of")) for r in rows) for name, rows in files.items()},
        "provenance": {
            "sources": len(sources),
            "sources_with_locator_licence_as_of": sum(bool(r.get("locator") and r.get("licence") and r.get("as_of"))
                                                      for r in sources.values()),
            "rows_with_resolving_source": {name: sum(resolves(r) for r in rows) for name, rows in files.items()},
        },
    }


def main() -> int:
    if "--evidence" in sys.argv:
        (HERE / "dq_evidence.json").write_text(json.dumps(evidence(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    errors, waiting = check("--release" in sys.argv)
    for e in errors:
        print("FAIL", e)
    if waiting:
        print(f"WAIT {len(waiting)} rows have no verified_by yet (a person checks each against its source)")
    if not errors:
        print(f"PASS {len(load('minor.jsonl'))} minors, {len(load('rule.jsonl'))} rules, "
              f"{len(load('open_elective.jsonl'))} elective rows, DQ-12 4 of 4")
        if waiting_courses:
            print(f"INFO course_columns: {waiting_courses[1] - waiting_courses[0]} of {waiting_courses[1]} rows hand-checked")
        if waiting_syllabi:
            u, n, pub = waiting_syllabi
            print(f"INFO elective_syllabus: {pub} of {n} elective codes have a course page; {n - u} of {n} hand-checked")
        if waiting_online:
            n, k, codes, done = waiting_online
            print(f"INFO online: {n} NPTEL courses; {k} suggestions for {codes} 4th-year electives; {done} of {k} hand-checked")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
