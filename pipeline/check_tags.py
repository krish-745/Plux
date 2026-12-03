"""Check one tagger output against its input batch, so agents don't certify their own work.

Usage: uv run pipeline/check_tags.py work/05_tag/in/notes_X.md work/05_tag/out/notes_X.jsonl
Fails unless every chunk in the batch has exactly one line, in order, with known leaf skills and
weights that sum to at most 1.
"""
import json, re, sys
from pathlib import Path

from link import leaf_ids


def check(batch_text, out_text, leaves):
    want = re.findall(r"^=== chunk sha=(\w+) pid=(\w+)", batch_text, re.M)
    errors, got = [], []
    for n, line in enumerate(filter(str.strip, out_text.splitlines()), 1):
        try:
            r = json.loads(line)
        except ValueError:
            errors.append(f"line {n}: not JSON")
            continue
        got.append((r.get("sha"), r.get("pid")))
        covers = r.get("covers") or []
        errors += [f"line {n}: unknown skill '{c.get('skill')}'" for c in covers if c.get("skill") not in leaves]
        if sum(c.get("w", 0) for c in covers) > 1.01:
            errors.append(f"line {n}: weights sum to more than 1")
        if r.get("junk") and covers:
            errors.append(f"line {n}: junk chunk has covers")
    if got != want:
        errors.append(f"chunks differ: batch has {len(want)}, output has {len(got)}, "
                      f"first mismatch at {next((i + 1 for i, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)) + 1)}")
    return errors


if __name__ == "__main__":
    errs = check(Path(sys.argv[1]).read_text(encoding="utf-8"), Path(sys.argv[2]).read_text(encoding="utf-8"), leaf_ids())
    print("\n".join(errs) or "ok")
    sys.exit(bool(errs))
