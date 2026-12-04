"""Seed the retrieval gold set deterministically from extracted pages (no LLM, nothing leaves the machine).

Every seeded row has review="seeded": a person confirms or edits it before it counts toward a bar.
Rows carry expected files (sha256) and pages, never raw page text, so the file is safe to keep small.
"""
import json
import random
import re
from pathlib import Path

import pandas as pd

HEAD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 ,:'()/&-]{12,90}$")


def _pages(extracted: Path, sha: str):
    p = extracted / f"{sha}.jsonl"
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _heading(text: str) -> str | None:
    for line in text.splitlines()[:8]:
        line = line.strip()
        if HEAD_RE.match(line) and len(line.split()) >= 3:
            return line
    return None


BOILERPLATE = re.compile(r"(assum|pen,|pencil|calculator|resume|marks|answer all|attempt|sharing|figure|plot|shown|following)", re.I)


def _question_line(text: str) -> str | None:
    for m in re.finditer(r"(?m)^\s*(?:Q\.?\s*)?\d{1,2}[.)]\s+([A-Z][^\n]{40,200})", text):
        words = m.group(1).split()[:12]
        line = " ".join(words)
        long_words = [w for w in words if len(w) > 6 and w.isalpha()]
        if BOILERPLATE.search(line) or len(long_words) < 2 or any(len(w) > 16 for w in words):
            continue
        return line
    return None


def seed(inv: pd.DataFrame, extracted: Path, courses_json: Path, seed_val: int = 7) -> list[dict]:
    rng = random.Random(seed_val)
    rows: list[dict] = []
    ok = inv[inv.canonical & inv.exclude_reason.isna() & inv.ext.eq(".pdf") & inv.course_code.notna()
             & inv.bucket.eq("structured")]

    # A. course facts (answered from the catalogue by SQL, not retrieval)
    courses = json.loads(courses_json.read_text(encoding="utf-8"))["data"]
    for c in rng.sample(courses, 8):
        rows.append({"kind": "course_fact", "query": f"How many credits is {c['courseCode']} {c['name'].strip()}?",
                     "expect": {"course_code": c["courseCode"], "credits": c["credits"]}, "review": "seeded"})

    # B. topic lookup: a mid-document heading from lecture slides or notes, one per course
    for kind, types, n in (("topic", {"LECTURE_SLIDE", "NOTES"}, 15), ("pyq_topic", {"PYQ", "QUESTION_BANK"}, 10)):
        pool = ok[ok.doc_type.isin(types)].sample(frac=1, random_state=rng.randint(0, 10**6))
        seen_courses, got = set(), 0
        for _, r in pool.iterrows():
            if got >= n:
                break
            if r.course_code in seen_courses:
                continue
            pages = _pages(extracted, r.sha256)
            rng.shuffle(pages)
            for pg in pages:
                q = _heading(pg["text"]) if kind == "topic" else _question_line(pg["text"])
                if q:
                    rows.append({"kind": kind, "query": q, "course_code": r.course_code,
                                 "expect": {"sha256": r.sha256, "page": pg["page"]}, "review": "seeded"})
                    seen_courses.add(r.course_code)
                    got += 1
                    break

    # C. rules: queries whose answer lives in the rules documents
    rules = inv[inv.bucket.eq("rules") & inv.canonical]
    rule_qs = ["maximum credits a student can register in a semester",
               "CGPA required to be eligible for a minor",
               "how many credits can be earned through NPTEL online courses",
               "NPTEL course credit transfer approval process",
               "minimum attendance requirement to appear in the end semester examination",
               "internship in place of a semester academic credits",
               "conditions for academic probation or deregistration"]
    for q in rule_qs:
        rows.append({"kind": "rule", "query": q,
                     "expect": {"sha256_any": rules.sha256.tolist()}, "review": "seeded"})
    return rows
