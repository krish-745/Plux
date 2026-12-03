"""Check one difficulty batch: every question rated once, in order, on all four criteria, with whole numbers 1 to 4.

Usage: uv run pipeline/check_difficulty.py <work/10_difficulty/in/diff_k.md> <work/10_difficulty/out/diff_k.jsonl>
Prints `ok` or the problems, and exits 1 on problems.
"""
import json
import sys
from pathlib import Path

CRITERIA = ("concepts", "steps", "insight", "computation")


def check(batch_text, out_text):
    want = [l[4:].split(" | ")[0].strip() for l in batch_text.splitlines() if l.startswith("=== ")]
    errors, got = [], []
    for n, line in enumerate(filter(str.strip, out_text.splitlines()), 1):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"line {n}: not JSON")
            continue
        got.append(r.get("id"))
        if set(r) != {"id", *CRITERIA}:
            errors.append(f"line {n}: keys must be id, {', '.join(CRITERIA)}")
        for c in CRITERIA:
            if not (isinstance(r.get(c), int) and not isinstance(r.get(c), bool) and 1 <= r[c] <= 4):
                errors.append(f"line {n}: {c} must be a whole number from 1 to 4")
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
