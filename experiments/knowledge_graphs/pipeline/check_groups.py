"""Check one grouping-and-tagging output against its input batch, so the model doesn't certify its own work.

Usage: uv run pipeline/check_groups.py <TAG>/in/notes_X.md <TAG>/out/groups_X.jsonl
Fails unless every chunk is in exactly one group, in order, groups stay inside one file, groups of several chunks
total at most 600 words, skills are known leaves, weights sum to at most 1 and junk groups have no skills.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from link import leaf_ids  # noqa: E402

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


if __name__ == "__main__":
    errs = check(Path(sys.argv[1]).read_text(encoding="utf-8"), Path(sys.argv[2]).read_text(encoding="utf-8"), leaf_ids())
    print("\n".join(errs) or "ok")
    sys.exit(bool(errs))
