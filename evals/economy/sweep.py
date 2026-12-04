"""ECO-14 sensitivity to three simulation assumptions on a crossed, paired-seed grid."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from itertools import product
from pathlib import Path
from statistics import median

from evals.economy.config import DEFAULT
from evals.economy.points import PrdReference
from evals.economy.run import KINDS, OUT, add_rules_options, load_rules, run_checks
from evals.economy.sim import ASSUMPTIONS, DAYS, AssumptionInputs

SWEEP_OUT = OUT.with_name("economy-sweep.json")
SEEDS = tuple(range(30))
GRID = {
    "hint_share": (0.10, 0.25, 0.40),
    "level_up_chance": (0.05, 0.10, 0.20),
    "p_mean": (0.50, 0.60, 0.70),
}
PRD_WEEKLY_ABOUT = {"steady": 1000, "light": 200, "crammer": 450}  # 03d, ECO-10


def distribution(values: list) -> dict:
    return {"n": len(values), "min": min(values), "median": median(values), "max": max(values)}


def sweep_receipt(seeds: tuple[int, ...] = SEEDS, rules=None) -> dict:
    if not seeds:
        raise ValueError("sweep requires at least one seed")

    rules = rules or PrdReference()
    engine = hasattr(rules, "commit")
    measurements = defaultdict(lambda: defaultdict(list))
    weekly = {kind: [] for kind in KINDS}
    tier_days = {kind: [] for kind in KINDS}
    comebacks = {kind: [] for kind in KINDS}
    cells = []
    criterion_names = {}
    for combination in product(*GRID.values()):
        parameters = dict(zip(GRID, combination))
        inputs = AssumptionInputs(**parameters)
        passes = defaultdict(int)
        for seed in seeds:
            result = run_checks(seed, rules, inputs=inputs)
            for criterion, verdict in result["verdicts"].items():
                criterion_names[criterion] = None
                passes[criterion] += verdict["ok"] is True
                measured = verdict["measured"]
                metrics = measured if isinstance(measured, dict) else {"value": measured}
                for metric, value in metrics.items():
                    if type(value) in (int, float):
                        measurements[criterion][metric].append(value)
            for kind, sim in result["sims"].items():
                weekly[kind].append(round(sim.per_week(), 1))
                comebacks[kind].append(len(sim.comeback_days))
                day = result["tier10_day"] if kind == "steady" else sim.tier_day(rules)
                if day is not None:
                    tier_days[kind].append(day)
        cells.append({"inputs": parameters, "runs": len(seeds), "passes": dict(passes)})

    runs = len(cells) * len(seeds)
    criteria = {}
    for criterion in criterion_names:
        passed = sum(cell["passes"].get(criterion, 0) for cell in cells)
        criteria[criterion] = {
            "passes": passed, "runs": runs, "pass_rate": passed / runs,
            "verdict": "PASS" if passed == runs else "FAIL",
            "measurements": {k: distribution(v) for k, v in measurements[criterion].items()},
            "by_assumption": {
                axis: [
                    {
                        "value": value,
                        "passes": sum(c["passes"].get(criterion, 0) for c in cells if c["inputs"][axis] == value),
                        "runs": sum(c["runs"] for c in cells if c["inputs"][axis] == value),
                    }
                    for value in values
                ]
                for axis, values in GRID.items()
            },
        }
    return {
        "suite": "economy ECO-14 sensitivity sweep",
        "rules": rules.name,
        "config_hash": DEFAULT.hash(),
        "days": DAYS,
        "seeds": seeds,
        "grid": GRID,
        "runs": runs,
        "fixed_assumptions": [a for a in getattr(rules, "assumptions", ASSUMPTIONS)
                              if not a.startswith(("A2 ", "A3 ", "A4 "))],
        "varied_assumptions": [
            "A2 p mean varies; standard deviation 0.15, clamp 0.2–0.95, weights 60/30/10",
            "A3 hint share varies; no answer-shown passes",
            ("A4 level-up chance varies; ENGINE pays the Advanced award after the third level-up" if engine else
             "A4 level-up chance varies; reward cycle and milestone frequency unchanged"),
        ],
        "verdict": "PASS" if len(criteria) == 6 and all(c["verdict"] == "PASS" for c in criteria.values()) else "FAIL",
        "criteria": criteria,
        "cells": cells,
        "weekly_points": {
            kind: {**distribution(values), "prd_about": PRD_WEEKLY_ABOUT.get(kind)}
            for kind, values in weekly.items()
        },
        "tier10_day_by_kind": {
            kind: {"observed_through": 200 if kind == "steady" else DAYS,
                   "reached": len(values), "runs": runs, "day": distribution(values) if values else None}
            for kind, values in tier_days.items()
        },
        "comeback_count_by_kind": {kind: distribution(values) for kind, values in comebacks.items()},
    }


def _range(stats: dict) -> str:
    return " / ".join(f"{stats[key]:g}" for key in ("min", "median", "max"))


def markdown(report: dict) -> str:
    lines = [
        f"ECO-14 sweep · {report['runs']} runs · {report['verdict']}",
        "",
        "| Criterion | Passes | Measurements (min / median / max) |",
        "| --- | ---: | --- |",
    ]
    for name, criterion in report["criteria"].items():
        rate = f"{criterion['passes']}/{criterion['runs']} ({criterion['pass_rate']:.1%})"
        values = "; ".join(f"{key}: {_range(stats)}" for key, stats in criterion["measurements"].items())
        lines.append(f"| {name} | {rate} | {values or 'unavailable'} |")
    lines += ["", "| Pattern | Weekly points (min / median / max) | PRD about |", "| --- | ---: | ---: |"]
    for kind, stats in report["weekly_points"].items():
        lines.append(f"| {kind} | {_range(stats)} | {stats['prd_about'] or '—'} |")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m evals.economy sweep")
    parser.add_argument("--out", type=Path, default=SWEEP_OUT)
    add_rules_options(parser)
    args = parser.parse_args(argv)
    report = sweep_receipt(rules=load_rules(parser, args))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(markdown(report))
    return int(report["verdict"] != "PASS")
