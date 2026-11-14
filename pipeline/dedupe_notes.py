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
from paths import KG, WORK  # noqa: E402  kg/<graph>/ and work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
MIN_WORDS = 25  # shorter notes match too easily
THRESHOLD = 0.8


def grams(text):
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text.lower())
    w = re.findall(r"[a-z0-9]+", t)
    return {" ".join(w[i:i + 4]) for i in range(max(len(w) - 3, 0))}, len(w)


def find_duplicates(text, ids, th=THRESHOLD):
    """text: {note id: text}. ids: the note ids to compare. Returns ([(keep id, [(drop id, similarity)])], {drop id: keep id})."""
    g = {}
    for nid in ids:
        s, n = grams(text[nid])
        if n >= MIN_WORDS:
            g[nid] = (s, n)
    index = defaultdict(list)
    for nid, (s, _) in g.items():
        for x in s:
            index[x].append(nid)
    cand = set()
    for ids_ in index.values():
        if len(ids_) < 40:  # grams shared by many notes are boilerplate
            cand.update(combinations(sorted(ids_), 2))
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    sims = {}
    for a, b in cand:
        u = g[a][0] | g[b][0]
        j = len(g[a][0] & g[b][0]) / len(u) if u else 0
        if j >= th:
            sims[(a, b)] = j
            parent[find(a)] = find(b)
    groups = defaultdict(list)
    for nid in {x for p in sims for x in p}:
        groups[find(nid)].append(nid)
    clusters, drop_of = [], {}
    for members in groups.values():
        members.sort(key=lambda i: (-g[i][1], i))
        keep = members[0]
        clusters.append((keep, [(d, sims.get((min(d, keep), max(d, keep)), 0.0)) for d in members[1:]]))
        drop_of.update({d: keep for d in members[1:]})
    clusters.sort(key=lambda c: -len(c[1]))
    return clusters, drop_of


def main(th):
    text = json.loads((WORK / "06_text/notes.json").read_text(encoding="utf-8"))
    notes = {n["id"]: n for f in sorted(KG.glob("*/notes/*.json")) for n in json.loads(f.read_text(encoding="utf-8"))}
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
