"""Completeness and integrity check of data/knowledge_base against seed data on several git refs.

Usage: python scripts/kb/verify.py data/knowledge_base REF[:PREFIX] ...   (PREFIX defaults to seed_data)
Prints counts only. Exit 1 on any hard failure (missing course, unparsable row, duplicate id, bad rules).
"""
from __future__ import annotations

import csv
import glob
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GRAPHS = ("common", "cs", "me", "econ", "design", "founder", "upsc")
FAIL: list[str] = []


def show(ref: str, path: str):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True)
    return json.loads(r.stdout.decode("utf8")) if r.returncode == 0 else None


def load_kb(kb: Path):
    shipped, ids, bad, dup = set(), Counter(), 0, 0
    for f in kb.glob("learning_resources/**/*.jsonl"):
        for ln, line in enumerate(f.open(encoding="utf8"), 1):
            try:
                r = json.loads(line)
            except ValueError:
                bad += 1
                continue
            if not r.get("text") or not r.get("doc_id") or r.get("licence_id") is None and r.get("status") != "internal":
                bad += 1
            if r.get("sha256"):
                shipped.add(r["sha256"]); shipped.add(r["sha256"][:12])
            ids[(f.parent.name, r.get("doc_id"))] += 1
    dup = sum(1 for v in ids.values() if v > 1)
    return shipped, {k[1] for k in ids}, bad, dup


def check_ref(spec: str, kb: Path, shipped, docids, cat, courses):
    ref, _, prefix = spec.partition(":")
    prefix = prefix or "seed_data"
    print(f"== {spec}")
    if show(ref, f"{prefix}/kg/cs/kg_courses.json") is None:
        print("   no seed at this prefix: skipped"); return
    have_cat = cat is not None
    cat = cat or {}
    miss_c, tot_c = [], 0
    docs = res = notes = nres = ndocs = nnotes = 0
    res_text = res_link = res_other = res_missing_cat = 0
    docs_text = docs_cat = 0
    notes_missing = 0
    for g in GRAPHS:
        for c in show(ref, f"{prefix}/kg/{g}/kg_courses.json") or []:
            tot_c += 1
            if (c.get("course_code") or c["id"]) not in courses:
                miss_c.append(c.get("course_code") or c["id"])
        for d in show(ref, f"{prefix}/kg/{g}/documents.json") or []:
            ndocs += 1
            docs_text += d["sha256"] in shipped or d["sha256"][:12] in shipped
        for r in show(ref, f"{prefix}/kg/{g}/kg_resources.json") or []:
            nres += 1
            if not have_cat:
                res_other += 1
            elif r["id"] not in cat:
                res_missing_cat += 1
            elif r.get("sha256") in shipped:
                res_text += 1
            elif cat[r["id"]] == "link":
                res_link += 1
            else:
                res_other += 1
        for fn in ("kg_notes.json", "kg_note_parts.json"):
            for n in show(ref, f"{prefix}/kg/{g}/{fn}") or []:
                nnotes += 1
                if len(re.sub(r"\s", "", n.get("note_text") or n.get("text") or "")) >= 50 and n["id"] not in docids:
                    notes_missing += 1
    print(f"   courses {tot_c}, missing from courses.csv: {len(set(miss_c))}")
    print(f"   documents {ndocs}, text shipped (by hash): {docs_text}")
    print(f"   resources {nres}: text shipped {res_text}, link-only {res_link}, listed no text {res_other}, missing from catalogue {res_missing_cat}")
    print(f"   notes {nnotes}, missing from lecture_notes: {notes_missing}")
    if miss_c:
        FAIL.append(f"{spec}: {len(set(miss_c))} courses missing")
    if res_missing_cat:
        FAIL.append(f"{spec}: {res_missing_cat} resources missing from catalogue")
    if notes_missing:
        FAIL.append(f"{spec}: {notes_missing} notes missing")


def main():
    kb = Path(sys.argv[1])
    shipped, docids, bad, dup = load_kb(kb)
    print(f"learning_resources: {len(docids)} distinct doc_ids, bad rows {bad}, duplicate (shard-dir, id) {dup}")
    if bad or dup:
        FAIL.append(f"bad rows {bad}, duplicates {dup}")
    moji = Counter()
    for f in kb.rglob("*"):
        if f.suffix in (".jsonl", ".csv", ".md") and f.is_file():
            t = f.read_text(encoding="utf8")
            moji["U+FFFD"] += t.count(chr(0xFFFD))
            if "\r" in t and f.suffix == ".jsonl":
                moji["CR_in_jsonl"] += 1
    print("encoding:", dict(moji))
    cat_file = Path(__file__).resolve().parents[2] / ".kb-work" / "resources_catalogue.csv"
    cat = {r["resource_id"]: r["corpus_status"] for r in csv.DictReader(cat_file.open(encoding="utf8"))} if cat_file.exists() else None
    if cat is None:
        print("NOTE: .kb-work/resources_catalogue.csv not found (build with --build); resource checks skipped")
    courses = {r["code"] for r in csv.DictReader((kb / "courses.csv").open(encoding="utf8"))}
    rules_md = (kb / "academic_rules.md").read_bytes()
    print("academic_rules.md bytes:", len(rules_md))
    if len(rules_md) < 1000:
        FAIL.append("academic_rules.md looks empty")
    for spec in sys.argv[2:]:
        check_ref(spec, kb, shipped, docids, cat, courses)
    print("RESULT:", "FAIL " + "; ".join(FAIL) if FAIL else "OK")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
