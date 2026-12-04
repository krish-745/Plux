"""CMB-01 cutoff audit on fixed proof schedules with no excluded days."""
from __future__ import annotations

import argparse
from dataclasses import replace

from evals.economy.config import DEFAULT
from evals.economy.points import ComebackRule, PrdReference
from evals.economy.sim import DAYS

PRD_LINES = {
    "every_day": ([1] * 9, 3),
    "every_other_day": ([2] * 9, 4),
    "twice_a_week": ([3, 4] * 5, 6),
    "weekend_only": ([1, 6] * 5, 8),
    "once_a_week": ([7] * 9, 9),
}
RETURN_DAY = 42


def _count(proof_days: list[int], rule: ComebackRule, rules: PrdReference) -> dict:
    history = []
    events = []
    startup_events = []
    for prev, day in zip(proof_days, proof_days[1:]):
        gap = day - prev
        if rule.reached(rules, gap, history) and (
            not events or day - events[-1] >= rules.cfg.comeback_once_in_days
        ):
            events.append(day)
            if len(history) < rules.cfg.lapse_min_gaps:
                startup_events.append(day)
        history.append(gap)
    return {"count": len(events), "days": events, "startup_days": startup_events}


def comeback_audit(weekend_target: int = DEFAULT.week_target) -> dict:
    days = range(1, DAYS + 1)
    schedules = {
        "steady": [day for day in days if (day - 1) % 7 < 5],
        "weekend_only": [day for day in days if (day - 1) % 7 >= 5],
        "twice_a_week": [day for day in days if (day - 1) % 7 in (0, 3)],
        "every_day": list(days),
        "lapsed": [day for day in days if day <= RETURN_DAY - 14 or day >= RETURN_DAY],
    }
    default = PrdReference()
    weekend = PrdReference(replace(DEFAULT, week_target=weekend_target))
    variants = {}
    for rule in ComebackRule:
        lines = {
            name: {"actual": rule.lapse_line(default, gaps), "expected": expected}
            for name, (gaps, expected) in PRD_LINES.items()
        }
        patterns = {
            name: _count(proofs, rule, weekend if name == "weekend_only" else default)
            for name, proofs in schedules.items()
        }
        rows_match = all(row["actual"] == row["expected"] for row in lines.values())
        lapse_once = patterns["lapsed"]["days"] == [RETURN_DAY]
        no_false_comebacks = all(patterns[name]["count"] == 0 for name in ("steady", "weekend_only"))
        variants[rule.value] = {
            "patterns": patterns,
            "prd_lines": lines,
            "prd_lines_match": rows_match,
            "real_lapse_once": lapse_once,
            "no_false_comebacks": no_false_comebacks,
            "verdict": "PASS" if no_false_comebacks and lapse_once and rows_match else "FAIL",
        }
    return variants


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m evals.economy comebacks")
    parser.add_argument("--weekend-target", type=int, choices=range(2, 8), default=DEFAULT.week_target)
    args = parser.parse_args(argv)
    report = comeback_audit(args.weekend_target)
    print(f"CMB-01 · {DAYS} days · weekend target {args.weekend_target} · other targets {DEFAULT.week_target}")
    print("Counts include startup events (shown in parentheses). Lapsed returns on day 42 after a 14-day difference.")
    print()
    print("| Rule | Mon–Fri | Weekend | Mon/Thu | Daily | Lapsed | PRD lines | Verdict |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |")
    for label, variant in report.items():
        counts = " | ".join(f"{p['count']} ({len(p['startup_days'])})" for p in variant["patterns"].values())
        lines = ", ".join(str(row["actual"]) for row in variant["prd_lines"].values())
        print(f"| {label} | {counts} | {lines} | {variant['verdict']} |")
    print("\nPRD line order: daily, alternate days, twice weekly, weekends, weekly. Expected: 3, 4, 6, 8, 9.")
    return int(not any(v["verdict"] == "PASS" for v in report.values()))
