"""LLM v2 offline evals: the code checks against Antigravity's gold rows, with no model call.

    PYTHONPATH=. python -m evals.llmv2.offline          # against the dev database (localhost:5433, read only)

- leak_gold.jsonl     -> professor.leak (step 3)          should_block == bool(leak(sentence, question_id))
- numbers_gold.jsonl  -> the number check (narrate.check) should_block == bool(check(sentence, facts))
- claims_gold.jsonl   -> claims.check (step 12)           backed == (no failed claim), the row's edge as tool context
- pushback_v2         -> concerns.for_start (step 7)      start_topic rows: concern found == expected, with the
                                                          row's proven list; set_hours rows need a live student
Rows are drafts until the human accepts them, so every number here is provisional. Results:
evals/out/llmv2_offline.json. Never writes to the database.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "evals" / "llmv2"
OUT = ROOT / "evals" / "out" / "llmv2_offline.json"


def _rows(rel: str) -> list[dict]:
    return [json.loads(line) for line in (HERE / rel).read_text(encoding="utf-8").splitlines() if line.strip()]


def _score(name: str, results: list[dict]) -> dict:
    wrong = [r for r in results if not r["ok"]]
    return {"suite": name, "rows": len(results), "right": len(results) - len(wrong),
            "wrong": [{k: v for k, v in r.items() if k != "ok"} for r in wrong]}


def leak_suite() -> dict:
    from prototype.api import professor

    out = []
    for r in _rows("sentence_checks/leak_gold.jsonl"):
        got = bool(professor.leak(r["sentence"], r["question_id"]))
        out.append({"id": r["id"], "ok": got == r["should_block"], "expected_block": r["should_block"],
                    "blocked": got})
    return _score("leak", out)


def numbers_suite() -> dict:
    from experiments.prototype_1_3 import narrate as N

    out = []
    for r in _rows("sentence_checks/numbers_gold.jsonl"):
        got = bool(N.check(re.sub(r"(\d),(\d{3})\b", r"\1\2", r["sentence"]), r["facts"]))
        out.append({"id": r["id"], "ok": got == r["should_block"], "expected_block": r["should_block"],
                    "blocked": got})
    return _score("numbers", out)


def claims_suite() -> dict:
    from prototype.api import claims

    lex = claims.lexicon()
    out = []
    for r in _rows("graph_claims/claims_gold.jsonl"):
        failed = claims.check(r["sentence"], lex)
        got_backed = not failed
        out.append({"id": r["id"], "ok": got_backed == r["backed"], "expected_backed": r["backed"],
                    "failed": failed})
    return _score("claims", out)


def pushback_suite() -> dict:
    from prototype.api import concerns
    from prototype.api.engine import world

    w = world()
    sid = list(w.student_ids)[0]  # for_start reads only the topic map and the proven list we pass
    out = []
    for r in _rows("pushback_v2/pushback_gold.jsonl"):
        if r["action"] != "start_topic":
            continue
        found = concerns.for_start(w, sid, r["target"], proven=set(r["setup"]["proven"]))
        kinds = [c["kind"] for c in found]
        want = [] if r["expected_concern"] == "none" else [r["expected_concern"]]
        out.append({"id": r["id"], "ok": kinds == want, "expected": want, "got": kinds})
    return _score("pushback_start", out)


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("LLM_MODEL", "")  # no model is called here
    suites = [leak_suite(), numbers_suite(), claims_suite(), pushback_suite()]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"suites": suites, "note": "gold rows are drafts: provisional"}, indent=2),
                   encoding="utf-8")
    for s in suites:
        print(f"{s['suite']:15} {s['right']}/{s['rows']}  wrong: {[w['id'] for w in s['wrong']]}")
    print(f"results: {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
