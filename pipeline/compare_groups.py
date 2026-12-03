"""Compare Haiku's chunk groups with the merge-by-skill-set rule groups, on the chunks in a batch folder.

Usage: uv run pipeline/compare_groups.py [work/05_tag_grp]
Reads <folder>/in/notes_*.md (the original small chunks), <folder>/out/groups_*.jsonl (Haiku) and work/04_chunks/ (merged by rule).
Checks the groups are valid (every chunk once, consecutive, same file, at most 600 words), then compares where each
puts a boundary: 'agree' = both cut or both join at that spot.
"""
import json, re, statistics as st, sys
from collections import defaultdict
from pathlib import Path
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
folder = REPO / sys.argv[1] if len(sys.argv) > 1 else WORK / "05_tag_grp"

chunks = defaultdict(list)  # sha -> [(pid, words, title)] in batch order
text = {}
for f in sorted((folder / "in").glob("notes_*.md")):
    for m in re.finditer(r"^=== chunk sha=(\w+) pid=(\w+) words=(\d+) pages=\[[^\]]*\] \| ([^\n]*)\n(.*?)(?=^=== chunk|\Z)", f.read_text(encoding="utf-8"), re.M | re.S):
        sha, pid, w, title, body = m.groups()
        batch_key = f.stem
        chunks[(batch_key, sha)].append((pid, int(w), title))
        text[(sha, pid)] = body.strip()
wanted = defaultdict(list)
for (_, sha), v in sorted(chunks.items()):  # a file can span two batches: r1 then r2
    wanted[sha] += [p for p, _, _ in v]
words = {(sha, p): w for (_, sha), v in chunks.items() for p, w, _ in v}

haiku = defaultdict(list)
for f in sorted((folder / "out").glob("groups_*.jsonl")):
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.strip():
            g = json.loads(line)
            haiku[g["sha"]].append(g)

rule = defaultdict(list)  # sha -> groups of original pids, from the merged chunk files
for f in (WORK / "04_chunks").glob("*.json"):
    d = json.loads(f.read_text(encoding="utf-8"))
    if d["sha"] in wanted:
        for p in d["pieces"]:
            rule[d["sha"]].append([p["pid"]] + p.get("merged_pids", []))

errors, stats = [], defaultdict(int)
agree = total = 0
cut_h = cut_r = both_cut = 0
diffs = []
for sha, order in wanted.items():
    gs = haiku.get(sha, [])
    flat = [p for g in gs for p in g["pids"]]
    order = [p for p in order if p in set(flat)] if flat else order  # only chunks that were actually sent to Haiku
    wanted[sha] = order
    if flat != order:
        errors.append(f"{sha[:6]}: groups do not cover the chunks once in order ({len(flat)} vs {len(order)})")
    for g in gs:
        n = sum(words.get((sha, p), 0) for p in g["pids"])
        if n > 600 and len(g["pids"]) > 1:
            errors.append(f"{sha[:6]}: group {g['pids'][0]} has {n} words")
    h_start = {g["pids"][0] for g in gs}
    r_start = {g[0] for g in rule[sha] if g[0] in set(order)}
    for i in range(1, len(order)):
        p = order[i]
        hc, rc = p in h_start, p in r_start
        total += 1; agree += hc == rc; cut_h += hc; cut_r += rc; both_cut += hc and rc
        if hc != rc:
            diffs.append((sha, order[i - 1], p, hc))
    stats["haiku_groups"] += len(gs); stats["rule_groups"] += len(r_start | {order[0]}); stats["original"] += len(order)
sizes = [sum(words.get((sha, p), 0) for p in g["pids"]) for sha, gs in haiku.items() for g in gs]
print("valid:", "yes" if not errors else errors)
print(dict(stats), "| median words per group (Haiku):", st.median(sizes) if sizes else None)
print(f"boundary agreement {agree}/{total} = {agree / max(total, 1):.0%} | Haiku cuts {cut_h}, rule cuts {cut_r}, both {both_cut}")
joined = [d for d in diffs if not d[3]]  # rule cut, Haiku joined
split = [d for d in diffs if d[3]]  # Haiku cut, rule joined
print(f"Haiku joined what the rule kept apart: {len(joined)} | Haiku cut what the rule joined: {len(split)}")
snip = lambda sha, p: re.sub(r"\s+", " ", re.sub(r"!\[.*?\]\(.*?\)", "", text[(sha, p)]))[:140]
for label, lst in (("JOINED by Haiku, cut by rule", joined[:3]), ("CUT by Haiku, joined by rule", split[:3])):
    for sha, a, b, _ in lst:
        print(f"\n{label}: {sha[:6]} {a} | {b}\n   before: {snip(sha, a)}\n   after : {snip(sha, b)}")
