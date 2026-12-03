"""Write work/10_difficulty/ratings.json ({question id: raw score 4 to 16}) from the checked batches.

Usage: uv run pipeline/apply_difficulty.py
Refuses to write if any batch fails pipeline/check_difficulty.py or has no output. The raw score is the sum of the
four criteria in pipeline/DIFFICULTY.md; kg/build.py --load ranks it into the 1 to 10 difficulty.
"""
import json
import sys

from check_difficulty import CRITERIA, check
from paths import WORK as _W  # noqa: E402  work/<graph>/, see paths.py

WORK = _W / "10_difficulty"


def main():
    batches = sorted((WORK / "in").glob("diff_*.md"))
    if not batches:
        sys.exit("no batches: run pipeline/prep_difficulty.py first")
    ratings = {}
    for b in batches:
        out = WORK / "out" / (b.stem + ".jsonl")
        if not out.exists():
            sys.exit(f"{out.name}: missing")
        errors = check(b.read_text(encoding="utf-8"), out.read_text(encoding="utf-8"))
        if errors:
            sys.exit(f"{out.name}: " + "; ".join(errors[:3]))
        for line in filter(str.strip, out.read_text(encoding="utf-8").splitlines()):
            r = json.loads(line)
            ratings[r["id"]] = sum(r[c] for c in CRITERIA)
    (WORK / "ratings.json").write_text(json.dumps(ratings, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(ratings)} questions rated -> {WORK / 'ratings.json'}")


if __name__ == "__main__":
    main()
