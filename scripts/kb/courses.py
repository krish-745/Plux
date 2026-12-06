"""Build data/knowledge_base/courses.csv: one row per KG course, anonymised codes only.

Usage: python scripts/kb/courses.py --seed origin/wbs/4-submission:prototype/seed_data --out data/knowledge_base
Reads the final seed data only (course_facts.json and kg/*/kg_*.json). The department comes from the code prefix.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from relevant import GRAPHS, git_json  # noqa: E402
from scrub import Scrubber  # noqa: E402

PROG = {"aids": "Artificial Intelligence and Data Science", "cse": "Computer Science and Engineering",
        "me": "Mechanical Engineering", "econ": "BS Economics"}
# Department from the real code prefix (the department that offers the course).
DEPT = {"CS": "Computer Science and Engineering", "ME": "Mechanical Engineering",
        "HS": "Humanities and Social Sciences", "MA": "Mathematics", "PH": "Physics", "CH": "Chemistry",
        "CE": "Civil Engineering", "EE": "Electrical Engineering", "EC": "Electronics and Communication Engineering",
        "MM": "Metallurgical and Materials Engineering", "CB": "Chemical Engineering", "EP": "Engineering Physics",
        "IK": "Indian Knowledge Systems"}  # IK: named after the course, the seed does not give a department
COLS = ["code", "title", "programmes", "department", "course_type", "semester", "semester_offered", "ltpc",
        "credits", "mode", "prerequisites", "syllabus_topics", "skills", "skill_count", "graphs", "url", "licence", "as_of", "source"]
REAL = re.compile(r"\b[A-Z]{2}\d{3,4}\b")


def jl(p: Path):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()]


def short(*parts: str, n: int = 400) -> str:
    t = re.sub(r"\s+", " ", " ".join(p for p in parts if p and p != "not published")).strip()
    if len(t) <= n:
        return t
    return t[:n].rsplit(" ", 1)[0] + "..."


def source_index():
    """data/sources.csv rows by normalised title and by MIT OCW course number, to date external courses."""
    f = Path(__file__).resolve().parents[2] / "data" / "sources.csv"
    by_t, by_ocw = {}, {}
    if f.exists():
        for x in csv.DictReader(f.open(encoding="utf8", newline="")):
            by_t.setdefault(re.sub(r"[^a-z0-9]+", " ", x["title"].lower()).strip(), x)
            m = re.search(r"mit-ocw-(\d+)-(\d+)", x["source_id"])
            if m:
                by_ocw.setdefault(m.groups(), x)
    return by_t, by_ocw


def find_source(title: str, idx):
    by_t, by_ocw = idx
    hit = by_t.get(re.sub(r"[^a-z0-9]+", " ", title.lower()).strip())
    m = re.search(r"ocw\s*(\d+)[.\- ](\d+)", title, re.I)
    return hit or (by_ocw.get(m.groups()) if m else None)


def build(seed: str):
    """Rows from the final seed only. `seed` is REF:PREFIX, for example origin/wbs/4-submission:prototype/seed_data."""
    ref, _, prefix = seed.partition(":")
    prefix = prefix or "seed_data"
    sc = Scrubber(internal=True, code_map={})
    sidx = source_index()
    facts = {f["course_code"]: f for f in git_json(ref, f"{prefix}/course_facts.json")}
    skills: dict[str, list[str]] = defaultdict(list)
    topics: dict[str, list[str]] = defaultdict(list)
    courses: dict[str, dict] = {}
    for g in GRAPHS:
        base = f"{prefix}/kg/{g}"
        tname = {t["id"]: t["name"] for t in git_json(ref, f"{base}/kg_topics.json")}
        kind = {n["id"]: n["kind"] for n in git_json(ref, f"{base}/kg_nodes.json")}
        for e in git_json(ref, f"{base}/kg_edges.json"):
            if e["type"] == "part_of" and kind.get(e["src"]) == "topic" and kind.get(e["dst"]) == "course" and e["src"] in tname:
                if tname[e["src"]] not in topics[e["dst"]]:
                    topics[e["dst"]].append(tname[e["src"]])
        for s in git_json(ref, f"{base}/kg_skills.json"):
            if s.get("course_id") and s.get("name") and s["name"] not in skills[s["course_id"]]:
                skills[s["course_id"]].append(s["name"])
        for c in git_json(ref, f"{base}/kg_courses.json"):
            code = c.get("course_code") or c["id"]
            row = courses.setdefault(code, {"c": c, "graphs": []})
            row["graphs"].append(g)
            for k, v in c.items():
                if row["c"].get(k) in (None, "", []) and v not in (None, "", []):
                    row["c"][k] = v

    out, stats = [], Counter()
    for code in sorted(courses):
        c = courses[code]["c"]
        f = facts.get(code, {})
        external = c.get("course_type") == "External"
        prefix_letters = re.match(r"[A-Z]+?(?=X\d)", code)
        dept = DEPT.get(prefix_letters.group(0), "") if prefix_letters and not external else ""
        offered = (c.get("semester_offered") or f.get("semester_offered") or "").lower()
        mode = c.get("mode") or ("online" if external else f.get("delivery_mode") or "")
        pre = f.get("prerequisites")
        prereq = "; ".join(pre) if isinstance(pre, list) else ""  # a string means "not published"
        names = [sc.scrub(n) for n in skills.get(code, [])]
        tops = [sc.scrub(n) for n in topics.get(code, [])]
        src = find_source(c.get("name") or c.get("title") or "", sidx) if external else None
        loc = src["locator"] if src and src["locator"].startswith("http") else ""
        row = {
            "code": code, "title": sc.scrub(c.get("name") or c.get("title") or ""),
            "programmes": "; ".join(PROG[p] for p in (c.get("programmes") or []) if p in PROG),
            "department": dept, "course_type": c.get("course_type") or "",
            "semester": c.get("semester") or f.get("semester") or "", "semester_offered": offered,
            "ltpc": c.get("ltpc") or "", "credits": c.get("credits") if c.get("credits") is not None else "",
            "mode": mode, "prerequisites": prereq or ("" if external else "none listed"),
            "syllabus_topics": short("; ".join(tops), n=500), "skills": "; ".join(names[:10]),
            "skill_count": len(names) if names else "",
            "graphs": "; ".join(courses[code]["graphs"]),
            "url": (c.get("url") or loc) if external else "", "licence": (c.get("licence") or (src or {}).get("licence", "")) if external else "",
            "as_of": c.get("as_of") or ((src or {}).get("retrieved", "") if external else ""), "source": "external" if external else "internal",
        }
        out.append(row)
        stats["rows"] += 1
        stats["with_department"] += bool(dept)
        stats["with_prereq"] += bool(prereq)
        stats["with_topics"] += bool(tops)
        stats["with_skills"] += bool(names)
        stats["external_dated"] += bool(external and row["as_of"])
        stats["with_offered"] += bool(offered)
        stats["mode_published"] += mode not in ("", "not published")
    return out, stats, sc


def check(rows, sc: Scrubber):
    for r in rows:
        for k, v in r.items():
            if REAL.search(str(v)):
                raise SystemExit(f"real-looking code in {k} of {r['code']}")
            bad = sc.residual(str(v))
            if bad:
                raise SystemExit(f"{bad} in {k} of {r['code']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", default="origin/wbs/4-submission:prototype/seed_data")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows, stats, sc = build(a.seed)
    check(rows, sc)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "courses.csv").open("w", encoding="utf8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(dict(stats), dict(Counter(r["course_type"] for r in rows)), dict(sc.counts))


if __name__ == "__main__":
    main()
