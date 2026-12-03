"""Real course code -> the graph's alias (an experiment, stream 5).

Stream 4's graph now uses invented aliases (CSX02), but stream 2's students still carry real codes (CS1101). The
alias table is internal to stream 4 and not in git, so this derives the map from the graph itself: the last graph
that still had real codes (commit OLD_REF) and the current one describe the same courses, matched on name,
semester and credits. Written to git-ignored data/real/course_alias.json. A course that matches nothing, or
matches two, is reported and left out.

    python -m experiments.prototype_1_3.course_alias
"""

from __future__ import annotations

import json
import subprocess
from collections import defaultdict

from experiments.prototype_1_3.realdata import ALIAS_FILE, ROOT

OLD_REF = "f8fc44e"  # stream 4's last commit with real codes in kg/<programme>/out/graph.json
BASE = ROOT / "experiments" / "kg" / "base" / "cs"


def _key(c: dict) -> tuple:
    return (c["course_name"].strip().lower(), c["semester"], c["credits"])


def build() -> dict[str, str]:
    out: dict[str, set[str]] = defaultdict(set)
    for prog in ("cse", "aids"):
        old = json.loads(
            subprocess.check_output(["git", "show", f"{OLD_REF}:kg/{prog}/out/graph.json"], cwd=ROOT, text=True)
        )["courses"]
        new = json.loads((BASE / prog / "out" / "graph.json").read_text())["courses"]
        by_key: dict[tuple, list[str]] = defaultdict(list)
        for c in new:
            by_key[_key(c)].append(c["course_id"])
        for c in old:
            out[c["course_id"]].update(by_key.get(_key(c), []))
    bad = {k: sorted(v) for k, v in out.items() if len(v) != 1}
    if bad:
        print("not mapped one-to-one:", bad)
    return {k: next(iter(v)) for k, v in sorted(out.items()) if len(v) == 1}


if __name__ == "__main__":
    m = build()
    ALIAS_FILE.parent.mkdir(parents=True, exist_ok=True)
    ALIAS_FILE.write_text(json.dumps(m, indent=1) + "\n")
    print(f"wrote {len(m)} codes to {ALIAS_FILE}")
