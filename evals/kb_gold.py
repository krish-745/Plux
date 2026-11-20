"""KB retrieval gold set check (T012): evals/kb/gold/queries.jsonl.

Checks the file offline: every row has a known kind, the expect fields that kind needs, hashes that
look like sha256, a checked review, and no duplicate queries. Scoring needs the KB index
(`python -m kb.eval.retrieval_eval`, stream 3's DB), so this reports which rows the scorer covers.
The file lands with wbs/3.1-kb-ingest; until then this check reports SKIP, never FAIL.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

GOLD = Path(__file__).resolve().parent / "kb" / "gold" / "queries.jsonl"
SHA = re.compile(r"^[0-9a-f]{64}$")
NEEDS = {  # kind -> expect fields every row of that kind must carry
    "course_fact": {"course_code", "credits"},
    "topic": {"sha256", "page"},
    "pyq_topic": {"sha256", "page"},
    "rule": {"sha256_any", "page"},
    "rule_unanswerable": {"sha256_any"},
    "multi_page": {"pages"},
    "summarise_module": {"sha256", "key_pages"},
}
SCORED = {"topic", "pyq_topic", "rule", "course_fact"}  # what retrieval_eval.py scores today


def _hashes(expect):
    hs = [expect["sha256"]] if "sha256" in expect else []
    hs += expect.get("sha256_any", [])
    for p in expect.get("pages", []) + expect.get("alt_pages", []) + expect.get("key_pages", []):
        if isinstance(p, (list, tuple)) and p:  # [sha256, page]
            hs.append(p[0])
        elif isinstance(p, dict) and "sha256" in p:
            hs.append(p["sha256"])
    return hs


def check(path: Path = GOLD):
    """Returns (fails, summary). fails is None when the file is absent (SKIP)."""
    if not path.exists():
        return None, "evals/kb/gold/queries.jsonl not on this branch yet (lands with wbs/3.1-kb-ingest)"
    fails, rows = [], []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append((i, json.loads(line)))
        except json.JSONDecodeError as e:
            fails.append(f"line {i}: not JSON ({e.msg})")
    seen = {}
    for i, r in rows:
        kind, expect = r.get("kind"), r.get("expect") or {}
        if kind not in NEEDS:
            fails.append(f"line {i}: unknown kind {kind!r}")
            continue
        if missing := NEEDS[kind] - set(expect):
            fails.append(f"line {i}: {kind} needs expect.{', expect.'.join(sorted(missing))}")
        if bad := [h for h in _hashes(expect) if not SHA.match(str(h))]:
            fails.append(f"line {i}: not a sha256: {bad[0]!r}")
        if r.get("review") != "checked":
            fails.append(f"line {i}: review is {r.get('review')!r}, needs 'checked' to count")
        q = str(r.get("query", "")).strip().lower()
        if not q:
            fails.append(f"line {i}: empty query")
        elif q in seen:
            fails.append(f"line {i}: same query as line {seen[q]}")
        seen.setdefault(q, i)
    kinds = collections.Counter(r.get("kind") for _, r in rows)
    scored = sum(n for k, n in kinds.items() if k in SCORED)
    summary = {"rows": len(rows), "scored_by_retrieval_eval": scored, "need_scorer": len(rows) - scored,
               "kinds": dict(kinds)}
    return fails, summary


if __name__ == "__main__":
    f, s = check(Path(sys.argv[1]) if len(sys.argv) > 1 else GOLD)
    print(s if f is None else ("PASS " if not f else "FAIL ") + json.dumps(s))
    for x in f or []:
        print("  " + x)
    sys.exit(1 if f else 0)
