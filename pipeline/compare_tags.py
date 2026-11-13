"""Compare a model run's tags against the first (Sonnet) run on the same chunks and questions.

Usage: uv run pipeline/compare_tags.py <tag folder, e.g. work/05_tag_pilot> [work/05_tag]
Notes: matched on (sha, pid). Papers: matched on (sha, question number). Prints, per kind:
  primary  = both pick the same highest-weight skill
  contains = the first run's primary skill is anywhere in the other's skill set
  overlap  = mean Jaccard of the two skill sets
and the disagreements, so a person can look at them.
"""
import json, sys
from pathlib import Path
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent


def top(links, key="w"):
    return max(links, key=lambda l: l[key])["skill"] if links else None


def notes(folder):
    out = {}
    for f in sorted((folder / "out").glob("notes_*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                out[(r["sha"], r["pid"])] = r
    return out


def papers(folder):
    out = {}
    for f in sorted((folder / "out").glob("papers_*.json")):
        for p in json.loads(f.read_text(encoding="utf-8")):
            for it in p.get("items", []):
                for x in (it.get("children") or [it]):
                    out[(p["sha"], str(x.get("number")))] = x
    return out


def score(a, b, label, tags):
    keys = [k for k in a if k in b and a[k].get(tags) and b[k].get(tags)]
    prim = sum(top(a[k][tags]) == top(b[k][tags]) for k in keys)
    cont = sum(top(a[k][tags]) in {l["skill"] for l in b[k][tags]} for k in keys)
    jac = [len({l["skill"] for l in a[k][tags]} & {l["skill"] for l in b[k][tags]}) /
           len({l["skill"] for l in a[k][tags]} | {l["skill"] for l in b[k][tags]}) for k in keys]
    print(f"{label}: {len(keys)} compared | primary {prim}/{len(keys)} = {prim / max(len(keys), 1):.0%} | "
          f"first-run primary in other's set {cont / max(len(keys), 1):.0%} | overlap {sum(jac) / max(len(jac), 1):.0%}")
    for k in keys:
        if top(a[k][tags]) != top(b[k][tags]):
            print("   differs", k[0][:6], k[1], "| new:", top(a[k][tags]), "| first run:", top(b[k][tags]))
    return keys


if __name__ == "__main__":
    new = REPO / sys.argv[1]
    old = REPO / sys.argv[2] if len(sys.argv) > 2 else WORK / "05_tag"
    nn, on = notes(new), notes(old)
    score(nn, on, "notes", "covers")
    junk = [k for k in nn if k in on]
    print(f"junk flag agrees on {sum(bool(nn[k].get('junk')) == bool(on[k].get('junk')) for k in junk)}/{len(junk)} chunks; "
          f"{sum(not nn[k].get('covers') and not nn[k].get('junk') for k in nn)} left with no skill")
    score(papers(new), papers(old), "questions", "tests")
