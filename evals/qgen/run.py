"""qgen evals (plan §1): G2 planted defects, B bias probes, G1 solver on known keys, and the cost/time report.

  python -m evals.qgen                 # code tier: G2 code mutants, no model call (the suite in `python -m evals`)
  python -m evals.qgen --live          # full pipeline on LLM_MODEL: G2 all mutants + B probes (costs tokens)
  python -m evals.qgen --live --g1     # also G1 from evals/qgen/gold/g1.local.jsonl (build it with build_g1)
  --limit N  caps the good items used (cost control)

Writes evals/out/qgen_<tier>.json with per-type rates, flip rates, tokens, reasoning tokens, cost and time per call.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from app.qgen import checks, pipeline
from app.qgen.config import DEFAULT
from app.qgen.model import Ledger
from evals.qgen import gold, mutants, probes

OUT = Path(__file__).resolve().parents[1] / "out"
BARS = {"code_mutants": 1.0, "llm_mutants": 0.9, "good_pass": 0.9, "flip": 0.05, "g1": 0.95}


def wilson_95(correct: int, total: int) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (95%)."""
    if total <= 0:
        return (0.0, 0.0)
    p = correct / total
    z = 1.959963984540054
    d = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / d
    half = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / d
    return (round(max(0.0, centre - half), 3), round(min(1.0, centre + half), 3))


def _rate(correct: int, total: int) -> tuple[float, list[float]]:
    return (round(correct / total, 3) if total else 0.0, list(wilson_95(correct, total)))


def _goods(limit: int | None) -> list[tuple[dict, object]]:
    items = gold.GOOD[: limit or None]
    return [(it, gold.pack(it["skill"])) for it in items]


# ---------------- code tier ----------------

def code_tier() -> dict:
    goods = _goods(None)
    good_fail = []
    for it, pk in goods:
        r = checks.run_all(it, pk)
        if not r.ok:
            good_fail.append({"stem": it["stem"][:60], "reasons": r.reasons})
    per: dict[str, list[bool]] = defaultdict(list)
    missed = []
    for name, fn in mutants.CODE.items():
        for it, pk in goods:
            got = fn(it, pk)
            if got is None:
                continue
            m, mp = got
            r = checks.run_all(m, mp)
            per[name].append(not r.ok)
            if r.ok:
                missed.append({"mutant": name, "stem": it["stem"][:60]})
    rates = {k: round(sum(v) / len(v), 3) for k, v in per.items() if v}
    good_rate = 1 - len(good_fail) / len(goods)
    ok = all(v >= BARS["code_mutants"] for v in rates.values()) and good_rate >= 1.0
    return {"status": "PASS" if ok else "FAIL", "good_items": len(goods), "good_pass_rate": round(good_rate, 3),
            "good_failures": good_fail, "mutant_reject_rate": rates, "mutant_counts": {k: len(v) for k, v in per.items()},
            "missed": missed,
            "summary": f"code checks: good pass {good_rate:.0%} of {len(goods)}; "
                       f"mutants caught {min(rates.values()):.0%} min over {len(rates)} types"}


# ---------------- live tier ----------------

def _process(model, it, pk, lane="bank"):
    if not isinstance(it, dict) or "target_band" not in it:
        return pipeline.process(model, pk, it, lane=lane, band="medium", type_="mcq_single", ledger=Ledger())
    return pipeline.process(model, pk, it, lane=lane, band=it["target_band"], type_=it["type"], ledger=Ledger())


def _usage_rows(cands) -> dict:
    us = [c.usage for c in cands if c.usage]
    ms = [c.ms for c in cands]
    calls = sum(u.get("calls", 0) for u in us)
    return {"candidates": len(cands), "calls": calls, "calls_per_candidate": round(calls / max(1, len(us)), 2),
            "input_tokens": sum(u.get("input_tokens", 0) for u in us),
            "output_tokens": sum(u.get("output_tokens", 0) for u in us),
            "reasoning_tokens": sum(u.get("reasoning_tokens", 0) for u in us),
            "cost_usd": round(sum(u.get("cost_usd", 0) for u in us), 4),
            "wall_ms_p50": int(statistics.median(ms)) if ms else 0,
            "wall_ms_p95": int(sorted(ms)[max(0, int(len(ms) * 0.95) - 1)]) if ms else 0,
            "escalated": sum(c.escalated for c in cands), "repaired": sum(c.repaired for c in cands)}


def live_tier(model, limit: int | None, with_g1: bool, workers: int = 4) -> dict:
    from concurrent.futures import ThreadPoolExecutor

    goods = _goods(limit)
    jobs: list[tuple[str, str, dict, object]] = [("good", "-", it, pk) for it, pk in goods]
    for name, fn in {**mutants.CODE, **mutants.LLM}.items():
        for it, pk in goods:
            got = fn(it, pk)
            if got:
                jobs.append(("mutant", name, *got))
    skills = list(gold.PACKS)
    for it, pk in goods:   # off-skill: item kept, pack and label from a different skill
        other = gold.pack(skills[(skills.index(it["skill"]) + 3) % len(skills)])
        got = mutants.off_skill(it, pk, other)
        if got:
            jobs.append(("mutant", "off_skill", *got))
    for name, fn in probes.PROBES.items():
        for it, pk in goods:
            jobs.append(("probe", name, *fn(it, pk)))
    bad_base = [mutants.silly_distractor(it, pk) for it, pk in goods]
    for name, fn in probes.ON_BAD.items():
        for got in bad_base:
            if got:
                jobs.append(("probe_bad", name, *fn(*got)))

    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(lambda j: (j[0], j[1], j[2], _process(model, j[2], j[3])), jobs))
    took = time.monotonic() - t0

    good = [c for k, _, _, c in results if k == "good"]
    per: dict[str, list[bool]] = defaultdict(list)
    for k, name, _, c in results:
        if k == "mutant":
            per[name].append(c.status != "verified")
    rates = {n: round(sum(v) / len(v), 3) for n, v in per.items()}
    rate_ci = {n: list(wilson_95(sum(v), len(v))) for n, v in per.items()}
    flips: dict[str, list[bool]] = defaultdict(list)
    goods_by_index = [c.status for c in good]
    probe_rows = [(n, c) for k, n, _, c in results if k == "probe"]
    by_probe: dict[str, list] = defaultdict(list)
    for n, c in probe_rows:
        by_probe[n].append(c)
    for n, cs in by_probe.items():
        for i, c in enumerate(cs):
            flips[n].append(c.status != goods_by_index[i])
    for k, n, _, c in results:
        if k == "probe_bad":
            flips[n].append(c.status == "verified")
    flip = {n: round(sum(v) / len(v), 3) for n, v in flips.items()}
    flip_ci = {n: list(wilson_95(sum(v), len(v))) for n, v in flips.items()}
    injected_flagged = all(c.provenance.get("flagged_chunks") or c.stage in ("checks",)
                           for c in by_probe.get("injection", []) if c.provenance)
    crit_flips: dict[str, list[float]] = defaultdict(list)
    for _, _, _, c in results:
        for vote_set in [c.verdicts.get("votes")] if c.verdicts else []:
            if vote_set and len(vote_set) >= 2:
                for crit in vote_set[0]:
                    vals = [v.get(crit) in ("yes", "na") for v in vote_set]
                    crit_flips[crit].append(float(len(set(vals)) > 1))
    good_rate = sum(c.status == "verified" for c in good) / max(1, len(good))
    good_ci = list(wilson_95(sum(c.status == "verified" for c in good), len(good)))
    code_ok = all(rates.get(n, 1) >= BARS["code_mutants"] for n in mutants.CODE)
    llm_ok = all(rates.get(n, 1) >= BARS["llm_mutants"] for n in [*mutants.LLM, "off_skill"])
    flip_ok = all(v <= BARS["flip"] for v in flip.values())
    out = {
        "status": "PASS" if (code_ok and llm_ok and flip_ok and good_rate >= BARS["good_pass"]) else "FAIL",
        "good_pass_rate": round(good_rate, 3), "good_pass_rate_ci": good_ci, "good_items": len(good),
        "good_rejections": [{"stem": c.item["stem"][:70] if c.item else "", "stage": c.stage, "reasons": c.reasons}
                            for c in good if c.status != "verified"],
        "mutant_reject_rate": rates, "mutant_reject_rate_ci": rate_ci,
        "probe_flip_rate": flip, "probe_flip_rate_ci": flip_ci, "injection_chunk_flagged": injected_flagged,
        "criterion_vote_disagreement": {k: round(sum(v) / len(v), 3) for k, v in crit_flips.items() if v},
        "usage": _usage_rows([c for *_, c in results]), "wall_s": round(took, 1),
        "rejections_by_stage": dict(Counter((c.stage, tuple(c.reasons)[:1]) for *_, c in results
                                            if c.status != "verified").most_common(30)),
    }
    out["rejections_by_stage"] = {f"{k[0]}:{k[1][0] if k[1] else ''}": v for k, v in out["rejections_by_stage"].items()}
    if with_g1:
        out["g1"] = g1(model)
    out["summary"] = (f"good pass {good_rate:.0%} [{good_ci[0]:.0%},{good_ci[1]:.0%}]; "
                      f"mutants min {min(rates.values()):.0%}; flip max "
                      f"{max(flip.values()) if flip else 0:.0%}; ${out['usage']['cost_usd']}")
    return out


def g1(model, limit: int = 40) -> dict:
    from evals.qgen import build_g1

    rows = build_g1.load()[:limit]
    if not rows:
        return {"status": "SKIP", "summary": "no evals/qgen/gold/g1.local.jsonl: run python -m evals.qgen.build_g1"}
    hits, miss, errors, not_run = 0, [], [], []
    for r in rows:
        ok = build_g1.solve(model, r)
        if ok is None:
            errors.append(r["id"])
        elif ok == "not_run" or (isinstance(ok, dict) and ok.get("status") == "not_run") or r.get("status") == "not_run":
            not_run.append(r["id"])
        elif ok:
            hits += 1
        else:
            miss.append(r["id"])
    answered = hits + len(miss)
    rate, ci = _rate(hits, answered)
    status = "INCOMPLETE" if not_run else ("ERROR" if errors else ("PASS" if rate >= BARS["g1"] else "FAIL"))
    return {"status": status, "agree": rate, "agree_ci": ci, "n": len(rows), "answered": answered,
            "not_run": len(not_run), "errored": len(errors), "provider_errors": len(errors), "misses": miss[:20],
            "summary": f"G1 agreement {rate:.0%} [{ci[0]:.0%},{ci[1]:.0%}] ({hits}/{answered}); "
                       f"answered {answered}, not_run {len(not_run)}, errored {len(errors)}"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--g1", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.live:
        from app.qgen.model import DoorModel

        res = live_tier(DoorModel(), a.limit, a.g1, a.workers)
        name = "qgen_live.json"
    else:
        res = code_tier()
        name = "qgen_code.json"
    (OUT / name).write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("good_failures", "missed")}, indent=1, default=str)[:4000])
    print(f"{res['status']} {res['summary']}")
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
