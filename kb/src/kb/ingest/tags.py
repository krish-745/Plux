"""Check and tidy the AI's grouping and tags, and find near-duplicate notes: shared by the offline pipeline and live
uploads. Moved unchanged from pipeline/check_groups.py (check), pipeline/link.py (links) and pipeline/dedupe_notes.py
(grams, find_duplicates); those scripts import from here. Standard library only.
"""
import json
import re
from collections import defaultdict
from itertools import combinations

MAX_WORDS = 600


def check(batch_text, out_text, leaves):
    chunks = [(m[0], m[1], int(m[2])) for m in re.findall(r"^=== chunk sha=(\w+) pid=(\w+) words=(\d+)", batch_text, re.M)]
    words = {(s, p): w for s, p, w in chunks}
    errors, flat = [], []
    for n, line in enumerate(filter(str.strip, out_text.splitlines()), 1):
        try:
            g = json.loads(line)
        except ValueError:
            errors.append(f"line {n}: not JSON")
            continue
        pids = g.get("pids") or []
        flat += [(g.get("sha"), p) for p in pids]
        if not pids:
            errors.append(f"line {n}: no pids")
        if len(pids) > 1 and sum(words.get((g.get("sha"), p), 0) for p in pids) > MAX_WORDS:
            errors.append(f"line {n}: group of {len(pids)} chunks has more than {MAX_WORDS} words")
        covers = g.get("covers") or []
        errors += [f"line {n}: unknown skill '{c.get('skill')}'" for c in covers if c.get("skill") not in leaves]
        if sum(c.get("w", 0) for c in covers) > 1.01:
            errors.append(f"line {n}: weights sum to more than 1")
        if g.get("junk") and covers:
            errors.append(f"line {n}: junk group has covers")
        if not str(g.get("title", "")).strip():
            errors.append(f"line {n}: no title")
    want = [(s, p) for s, p, _ in chunks]
    if flat != want:
        errors.append(f"chunks differ: batch has {len(want)}, groups cover {len(flat)}; "
                      f"first mismatch at {next((i + 1 for i, (a, b) in enumerate(zip(want, flat)) if a != b), min(len(want), len(flat)) + 1)}")
    return errors


def links(raw, leaves, dropped, where, total_is_one):
    keep = [l for l in raw or [] if l.get("skill") in leaves and isinstance(l.get("w"), (int, float)) and l["w"] > 0]
    dropped["unknown_skill"] += len(raw or []) - len(keep)
    seen, out = set(), []
    for l in keep:
        if l["skill"] not in seen:
            seen.add(l["skill"])
            out.append({"skill": l["skill"], "w": float(l["w"])})
    s = sum(l["w"] for l in out)
    if out and (total_is_one or s > 1):  # normalise so build.py's weight rules hold
        dropped["weights_rescaled"] += abs(s - 1) > 0.01
        out = [{"skill": l["skill"], "w": round(l["w"] / s, 3)} for l in out]
        out[-1]["w"] = round(1 - sum(l["w"] for l in out[:-1]), 3) if total_is_one else out[-1]["w"]
    return out


# ---------- near-duplicate notes (pipeline/dedupe_notes.py) ----------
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
