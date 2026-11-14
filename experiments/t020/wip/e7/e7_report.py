"""Aggregate e7 raw.jsonl into tables (markdown to stdout). Paired against BASE on (student, seed)."""
import json, statistics as st, sys
from collections import defaultdict
raw = [json.loads(l) for l in open("experiments/t020/out/e7/raw.jsonl")]
M = [("proven", "proven"), ("false_proven_0.7", "fp<0.70"), ("false_proven_0.8", "fp<0.80"), ("goal_true_ge_0.7", "goal>=0.70"), ("mae_after", "MAE"), ("versions", "versions")]
by = defaultdict(dict)
for r in raw: by[r["cfg"]][(r["sid"], r["seed"])] = r
base = by["BASE"]
def mean(c, k, keys): return st.fmean(by[c][x].get(k, 0) for x in keys)
rows = []
for c in by:
    keys = [x for x in by[c] if x in base]
    if not keys: continue
    d = {k: mean(c, k, keys) for k, _ in M}; b = {k: mean("BASE", k, keys) for k, _ in M}
    rows.append((c, len(keys), d, b))
def rel(c):
    n, d, b = c[1], c[2], c[3]
    return st.fmean(abs(d[k] - b[k]) / (abs(b[k]) or 1) for k in ("proven", "false_proven_0.8", "goal_true_ge_0.7", "mae_after", "versions"))
sweep = defaultdict(list)
for r in rows:
    if r[0] != "BASE": sweep[r[0].split("@")[0]].append(r)
print("| Constant | move | n | proven | fp<0.70 | fp<0.80 | goal targets true>=0.70 | MAE | versions | impact |")
print("|---|---|---|---|---|---|---|---|---|---|")
b = next(r for r in rows if r[0] == "BASE")
print(f"| BASE | - | {b[1]} | " + " | ".join(f"{b[2][k]:.2f}" if k in ("mae_after",) else f"{b[2][k]:.1f}" for k, _ in M) + " | 0 |")
order = sorted(sweep, key=lambda n: -max(rel(r) for r in sweep[n]))
for n in order:
    for r in sorted(sweep[n], key=lambda r: r[0]):
        d, bb = r[2], r[3]
        cell = lambda k: (f"{d[k]:.3f} ({d[k]-bb[k]:+.3f})" if k == "mae_after" else f"{d[k]:.1f} ({d[k]-bb[k]:+.1f})")
        print(f"| {n} | {r[0].split('@')[1] if '@' in r[0] else ''} | {r[1]} | " + " | ".join(cell(k) for k, _ in M) + f" | {rel(r):.3f} |")
