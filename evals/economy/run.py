"""ECO-14 criteria and the CLI: python -m evals.economy [--seed N] [--out PATH]. Fails closed (exit 1 on any FAIL)."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from evals.economy.config import DEFAULT
from evals.economy.points import PrdReference
from evals.economy.sim import ASSUMPTIONS, DAYS, DEFAULT_INPUTS, GAP_END, AssumptionInputs, simulate

OUT = Path(__file__).resolve().parent.parent / "out" / "economy.json"
KINDS = ("steady", "light", "irregular", "lapsed", "crammer", "stayed")


def add_rules_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--rules", choices=("prd", "engine"), default="prd")
    parser.add_argument("--engine-root", type=Path, default=os.getenv("ECO14_ENGINE_ROOT"),
                        help="checkout containing T166 challenges (or set ECO14_ENGINE_ROOT)")


def load_rules(parser: argparse.ArgumentParser, args: argparse.Namespace):
    if args.rules == "prd":
        return PrdReference()
    if args.engine_root is None:
        parser.error("--rules engine requires --engine-root or ECO14_ENGINE_ROOT")
    from evals.economy.engine_rules import EngineRules

    try:
        return EngineRules(args.engine_root)
    except (ImportError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(f"ENGINE rules unavailable: {exc}")


def run_checks(seed: int = 7, rules=None, *, inputs: AssumptionInputs = DEFAULT_INPUTS) -> dict:
    rules = rules or PrdReference()
    cfg = DEFAULT
    sims = {k: simulate(k, seed, rules, inputs=inputs) for k in KINDS}
    long_steady = simulate("steady", seed, rules, days=200, inputs=inputs)
    verdicts = {}

    st = sims["steady"]
    wk = st.per_week()
    lo = cfg.steady_week_target * (1 - cfg.steady_week_tolerance)
    hi = cfg.steady_week_target * (1 + cfg.steady_week_tolerance)
    verdicts["1_steady_earns_about_1000_a_week"] = {"ok": lo <= wk <= hi, "measured": round(wk, 1), "needs": f"{lo:.0f} to {hi:.0f}"}

    cr = sims["crammer"]
    verdicts["2_crammer_fewer_points_per_check_than_steady"] = {
        "ok": cr.per_check() < st.per_check(),
        "measured": {"crammer": round(cr.per_check(), 1), "steady": round(st.per_check(), 1)}}

    la, tw = sims["lapsed"], sims["stayed"]
    # comebacks before the gap (e.g. day 15, the first Monday after a lone weekend) are CMB-01 artefacts, see receipt
    backs = [d for d in la.comeback_days if d > GAP_END]
    first_back = min(backs) if backs else None
    if first_back is None:
        verdicts["3_lapsed_rate_back_not_above_pre_lapse"] = {"ok": False, "measured": "no comeback detected"}
        verdicts["4_leaving_never_pays"] = {"ok": False, "measured": "no comeback detected"}
    else:
        pre = range(15, 29)  # two plateau weeks before the gap
        post = range(first_back, first_back + 3)

        def rate(s, ds):
            return sum(s.daily_check_points[d - 1] for d in ds) / max(1, sum(s.daily_checks[d - 1] for d in ds))

        # Item draws are identical for the lapsed student and its stayed twin on shared days (A1), so the twin on the
        # same three days is the pre-lapse rate with the sampling noise removed (a raw 14-day pre-lapse average of
        # ~42 checks vs 9 checks back differs by chance alone: seen +6.9% with identical formulas). Raw rate kept for info.
        pre_r, post_r, twin_r = rate(la, pre), rate(la, post), rate(tw, post)
        verdicts["3_lapsed_rate_back_not_above_pre_lapse"] = {
            "ok": post_r <= twin_r + 1e-9,
            "measured": {"first_3_days_back": round(post_r, 2), "same_days_if_stayed": round(twin_r, 2),
                         "raw_pre_lapse_14d_avg_info_only": round(pre_r, 2), "first_back_day": first_back}}
        lw = sum(la.daily_points[d - 1] for d in post)
        tww = sum(tw.daily_points[d - 1] for d in post)
        verdicts["4_leaving_never_pays"] = {
            "ok": lw <= tww and la.total() <= tw.total(),
            "measured": {"lapsed_return_window": lw, "stayed_same_days": tww, "lapsed_total": la.total(), "stayed_total": tw.total()}}

    t10 = long_steady.tier_day(rules)
    verdicts["5_steady_tier_10_between_day_55_and_80"] = {
        "ok": t10 is not None and cfg.tier10_day_min <= t10 <= cfg.tier10_day_max,
        "measured": t10 if t10 is not None else "not reached in 200 days", "needs": f"{cfg.tier10_day_min} to {cfg.tier10_day_max}"}

    packs = sims["light"].wallet_packs
    waits = [b - a for a, b in zip(packs, packs[1:])]
    worst = max(waits + ([packs[0]] if packs else [DAYS]))
    verdicts["6_light_buys_a_bronze_pack_every_week_or_two"] = {
        "ok": bool(packs) and worst <= cfg.pack_every_days_max,
        "measured": {"packs_in_70_days": len(packs), "longest_wait_days": worst}, "needs": f"longest wait <= {cfg.pack_every_days_max}"}

    return {"sims": sims, "verdicts": verdicts, "tier10_day": t10}


def receipt(seed: int = 7, rules=None) -> dict:
    rules = rules or PrdReference()
    r = run_checks(seed, rules)
    return {
        "suite": "economy ECO-14", "rules": rules.name, "seed": seed, "days": DAYS, "config_hash": DEFAULT.hash(),
        "weekly_points": {k: round(s.per_week(), 1) for k, s in r["sims"].items()},
        "points_per_check": {k: round(s.per_check(), 1) for k, s in r["sims"].items()},
        "tier10_day_by_kind": {k: r["tier10_day"] if k == "steady" else s.tier_day(rules) for k, s in r["sims"].items()},
        "tier10_observation_days": {k: 200 if k == "steady" else DAYS for k in KINDS},
        "verdicts": {k: {**v, "verdict": "PASS" if v["ok"] else "FAIL"} for k, v in r["verdicts"].items()},
        "assumptions": getattr(rules, "assumptions", ASSUMPTIONS),
        "comebacks_by_kind": {k: s.comeback_days for k, s in r["sims"].items()},
    }


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "sweep":
        from evals.economy.sweep import main as sweep_main

        return sweep_main(argv[1:])
    if argv and argv[0] == "comebacks":
        from evals.economy.comebacks import main as comebacks_main

        return comebacks_main(argv[1:])

    ap = argparse.ArgumentParser(prog="python -m evals.economy")
    ap.epilog = "Opt-in analyses: sweep and comebacks. Run either with --help for details."
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=str(OUT))
    add_rules_options(ap)
    a = ap.parse_args(argv)
    rc = receipt(a.seed, load_rules(ap, a))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rc, indent=2, sort_keys=True) + "\n")
    print(f"economy ECO-14 | rules: {rc['rules']} | seed {a.seed} | config {rc['config_hash']}")
    print("weekly points:", rc["weekly_points"])
    bad = 0
    for k, v in rc["verdicts"].items():
        print(f"{v['verdict']} {k}: {v['measured']}" + (f" (needs {v['needs']})" if "needs" in v else ""))
        bad += v["verdict"] != "PASS"
    print(f"{'FAIL' if bad else 'PASS'}: {len(rc['verdicts']) - bad}/{len(rc['verdicts'])} criteria")
    return 1 if bad else 0
