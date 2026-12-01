"""Find near-duplicate notes (the same slides in several decks) and say which copy to keep.

Usage: uv run pipeline/dedupe_notes.py [threshold, default 0.8]
link.py calls find_duplicates() and writes `duplicate_of` on the weaker copies, so rerunning link.py keeps the marks.
This command only reports: it reads kg/*/notes/*.json and work/06_text/notes.json and writes work/duplicates.json.
Similarity = Jaccard over word 4-grams of the lowercased text with images and markdown marks removed.
Keep rule: the longest text; ties go to the smaller id.
"""
import json, re, sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from paths import WORK, kg_glob  # noqa: E402  kg/<graph>/ and work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kb" / "src"))
from kb.ingest.tags import MIN_WORDS, THRESHOLD, find_duplicates, grams  # noqa: E402,F401  shared with live uploads


def main(th):
    text = json.loads((WORK / "06_text/notes.json").read_text(encoding="utf-8"))
    notes = {n["id"]: n for f in kg_glob("*/notes/*.json") for n in json.loads(f.read_text(encoding="utf-8"))}
    clusters, drop_of = find_duplicates(text, list(notes), th)
    top = lambda i: max(notes[i]["covers"], key=lambda c: c["w"])["skill"]
    out = [{"keep": k, "keep_course": notes[k]["course_id"], "drop": [
        {"id": d, "course": notes[d]["course_id"], "pages": notes[d]["pages"], "sim": round(s, 2), "same_top_skill": top(d) == top(k)}
        for d, s in ds]} for k, ds in clusters]
    (WORK / "duplicates.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"threshold {th}: {len(out)} clusters, {len(drop_of)} notes marked as duplicates of {len(notes)}; "
          f"{sum(notes[d]['course_id'] != notes[k]['course_id'] for d, k in drop_of.items())} are in a different course than the kept copy")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else THRESHOLD)
