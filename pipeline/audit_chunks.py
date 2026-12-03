"""Audit note chunks: size, generic titles, tag status, and neighbours that share a skill set.

Usage: uv run pipeline/audit_chunks.py
Writes work/audit.json (outside 04_chunks, which link.py globs) and prints counts.
Tag status per chunk: tagged (has covers), junk, nofit (full-text tag, empty covers), v1only (title pass only), untagged.
"""
import json, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from link import CHUNK_DIR, TIERS, WORK, note_tags  # noqa: E402

GENERIC = re.compile(r"^(untitled|and so on|contd|continued|summary|example|examples|questions?|thank you|outline|agenda|references?)\W*$|^\W*\d*\W*$", re.I)
MAX_W, MIN_W = 900, 40


def status(tag):
    if tag is None:
        return "untagged"
    r, _, tier = tag
    if r.get("junk"):
        return "junk"
    if r.get("covers"):
        return "tagged" if tier == "full_text" else "v1only"
    return "nofit" if tier == "full_text" else "v1only"


def audit():
    tags = note_tags(TIERS)
    rows = []
    for f in sorted(CHUNK_DIR.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["kind"] != "notes":
            continue
        prev = None
        for p in d["pieces"]:
            t = tags.get((d["sha"], p["pid"]))
            skills = frozenset(c["skill"] for c in (t[0].get("covers") or [])) if t else frozenset()
            row = {"sha": d["sha"], "pid": p["pid"], "course": d["course_hint"], "title": p["title"],
                   "words": len(p["text"].split()), "status": status(t), "skills": sorted(skills),
                   "generic": bool(GENERIC.match(p["title"].strip())),
                   "same_as_prev": bool(prev and skills and prev == skills)}
            rows.append(row)
            prev = skills
    return rows


if __name__ == "__main__":
    rows = audit()
    (WORK / "audit.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("chunks", len(rows), dict(Counter(r["status"] for r in rows)))
    print("over", MAX_W, "words:", sum(r["words"] > MAX_W for r in rows), "| under", MIN_W, ":", sum(r["words"] < MIN_W for r in rows),
          "| generic title:", sum(r["generic"] for r in rows), "| same skills as previous:", sum(r["same_as_prev"] for r in rows))
    print("under 40 by status:", dict(Counter(r["status"] for r in rows if r["words"] < MIN_W)))
    print("untagged by course:", dict(Counter(r["course"] for r in rows if r["status"] == "untagged")))
