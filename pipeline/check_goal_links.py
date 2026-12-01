"""Check one goal-rating batch: every skill rated exactly once, in order, for both goals, with allowed values only.

Usage: uv run pipeline/check_goal_links.py <work/09_goals/in/goals_k.md> <work/09_goals/out/goals_k.jsonl>
Prints `ok` or the problems, and exits 1 on problems.
"""
import json
import os
import sys
from pathlib import Path

GOALS = {"founder": ("founder",), "design": ("designer",)}.get(os.environ.get("FUNDA_GRAPH"), ("software_engineer", "ai_engineer"))  # D016: one goal per standalone graph
VALUES = {0, 0.2, 0.4, 0.7, 1.0}


def check(batch_text, out_text):
    want = [l.split(" | ")[0].strip() for l in batch_text.splitlines() if " | " in l and not l.startswith("#")]
    errors, got = [], []
    for n, line in enumerate(filter(str.strip, out_text.splitlines()), 1):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"line {n}: not JSON")
            continue
        got.append(r.get("id"))
        if set(r) != {"id", *GOALS}:
            errors.append(f"line {n}: keys must be id, {', '.join(GOALS)}")
        for g in GOALS:
            if r.get(g) not in VALUES:
                errors.append(f"line {n}: {g} must be one of {sorted(VALUES)}")
    if got != want:
        missing, extra = set(want) - set(got), set(got) - set(want)
        errors.append(f"ids differ from the batch (missing {len(missing)}, extra {len(extra)}, or out of order)"
                      + (f": e.g. {sorted(missing or extra)[:3]}" if missing or extra else ""))
    return errors


def main(argv):
    errors = check(Path(argv[0]).read_text(encoding="utf-8"), Path(argv[1]).read_text(encoding="utf-8"))
    print("\n".join(errors) if errors else "ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
