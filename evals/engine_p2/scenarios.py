"""Run AG Engine gold's answer sequences (scenarios.jsonl, drafts until the human accepts them) through prototype 2's
Core, the same math the app uses under P1_BELIEF=p2, and report where it agrees with the expected status.

    python -m evals.engine_p2.scenarios            # all rows; unsure rows reported, never counted as failures
    python -m evals.engine_p2.scenarios --strict   # exit 1 when an accepted, sure row disagrees

Questions in the rows are made up (q1, q2, ...), so their parameters come from the row's difficulty and format through
prototype 2's own item rules; the skill's reference difficulty and the starting guess come from the graph in Postgres.
"""

from __future__ import annotations

import argparse
import datetime as _datetime
import json
import os
import sys
from dataclasses import replace
# Python 3.9 has no datetime.UTC, while the prototype modules use it on import.
if not hasattr(_datetime, "UTC"):
    _datetime.UTC = _datetime.timezone.utc

from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).parent


def _rows() -> list[dict]:
    return [json.loads(x) for x in (HERE / "scenarios.jsonl").read_text().splitlines() if x.strip()]


def run_row(b, row: dict, card09: bool = True) -> str:
    from experiments.prototype_2 import evidence, item_params
    from experiments.prototype_2.engine import StudentContext
    from experiments.prototype_2.evidence import AggregateEvent, AnswerEvent
    from experiments.prototype_2.store import Facts
    from prototype.api import mastery_p2
    from prototype.api.mastery_p2 import at_day

    cfg, core = b.cfg, b.core
    skill = b.kg.canonical(row["skill"])
    ctx = StudentContext(Facts(), lambda k: None, lambda: {}, [])
    s = core.new_state("gold", skill, at_day(0), ctx, b.fsrs)
    ladder_rung = 0
    for k, a in enumerate(row["answers"]):
        at = at_day(a.get("day", 0)) + timedelta(minutes=k)
        if a.get("aggregate"):
            ev = AggregateEvent(f"e{k}", "gold", at, float(a.get("score", 0.0)), {skill: 1.0},
                                paper_weight=float(a.get("paper_weight", 1.0)),
                                difficulty=a.get("difficulty"))
            obs = evidence.from_aggregate(ev, {skill: s.b_ref}, cfg.c_open, cfg)
            single = False
        else:
            qid = a.get("question_id") or f"{row['id']}_q{k}"
            fmt = a.get("format")
            n_opt = 4 if fmt == "mcq" else None
            item = item_params.item_params(qid, a.get("difficulty"), fmt, n_opt, cfg)
            ev = AnswerEvent(f"e{k}", "gold", qid, bool(a["correct"]), at, hints=int(a.get("hints", 0)),
                             attempt=1 if a.get("first_try", True) else 2)
            obs = evidence.from_answer(ev, item, {skill: 1.0}, cfg)
            single = True
        for o in obs:
            if card09 and single:
                o = mastery_p2.card09(o, s, int(a.get("hints", 0)))
            before = s
            s, _ = core.step(s, o, at, single, b.fsrs)
            s, ladder_rung = mastery_p2.ladder_step(before, s, at, bool(o.passed), ladder_rung, counted=o.w > 0)
    read = at_day(row.get("read_day", row["answers"][-1].get("day", 0))) + timedelta(hours=23)
    return core.view(s, read, 1.0).status


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--raw", action="store_true", help="prototype 2 as tech-2 wrote it, without the app's CARD-09 rule")
    args = ap.parse_args()
    os.environ.setdefault("DATABASE_URL", "postgresql://funda:funda@127.0.0.1:5433/funda")
    from prototype.api import mastery_p2

    b = mastery_p2.Bridge(os.environ["DATABASE_URL"])
    sure_total = sure_pass = all_pass = 0
    out, bad, unsure_ids = [], [], []
    for row in _rows():
        try:
            got = run_row(b, row, card09=not args.raw)
        except TypeError as e:  # a row shape this runner doesn't know yet
            got = f"error: {e}"
        ok = got == row["expected_status"]
        unsure = bool(row.get("unsure")) or str(row.get("status", "")).lower() in {"unsure", "uncertain"}
        if not unsure:
            sure_total += 1
            sure_pass += ok
            all_pass += ok
        else:
            unsure_ids.append(row["id"])
        out.append(f"| {row['id']} | {row['expected_status']} | {got} | {'yes' if ok else 'NO'} | "
                   f"{'unsure' if unsure else ''} | {row['story'][:70]} |")
        if not ok and not unsure and row.get("status") == "accepted":
            bad.append(row["id"])
    print(f"sure-row pass rate: {sure_pass}/{sure_total} ({100 * sure_pass / max(1, sure_total):.1f}%)")
    print(f"all-row pass rate: {all_pass}/{len(out)} ({100 * all_pass / max(1, len(out)):.1f}%)")
    print(f"UNSURE {len(unsure_ids)}: {', '.join(unsure_ids) if unsure_ids else '-'}\n")
    print("| row | expected | prototype 2 | agrees | | story |\n| --- | --- | --- | --- | --- | --- |")
    print("\n".join(out))
    return 1 if (args.strict and (bad or unsure_ids)) else 0


if __name__ == "__main__":
    sys.exit(main())
