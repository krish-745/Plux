"""CLI runner for the T046 review-timing simulation.

Usage:
    python -m experiments.t046.run --seeds 46,146,246 --out experiments/t046/out
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.t046.policies import ARM_NAMES
from experiments.t046.profiles import DEFAULT_COHORT_ROOT, load_dev_profiles
from experiments.t046.report import aggregate_results, render_table_md
from experiments.t046.sim import FROZEN_SEEDS, run_experiment


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run T046 review-timing simulation on simulated students.")
    parser.add_argument(
        "--seeds",
        type=str,
        default=",".join(str(s) for s in FROZEN_SEEDS),
        help="Comma-separated integer seeds (frozen SPEC.md default: 46,146,246).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("experiments/t046/out"),
        help="Output directory for results.json and table.md.",
    )
    parser.add_argument(
        "--cohort-root",
        type=Path,
        default=DEFAULT_COHORT_ROOT,
        help="Read-only cohort150 checkout root containing evals/students/.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="Number of worker processes (default: 8).",
    )
    parser.add_argument(
        "--limit-students",
        type=int,
        default=0,
        help="Optional smoke-test limit on number of students (0 = all 132).",
    )
    parser.add_argument(
        "--revision-share",
        type=float,
        default=0.10,
        help="Fraction of weekly hours allocated to revision (frozen SPEC.md default: 0.10).",
    )
    parser.add_argument(
        "--unlimited",
        action="store_true",
        help="POST-HOC sensitivity: remove per-day capacity cap (attendance misses and holiday still apply).",
    )
    parser.add_argument(
        "--grid-min",
        type=int,
        default=-6,
        help="Minimum j for personal scale grid s = 2^(j/4) (frozen SPEC.md default: -6; max is +6).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    seeds = tuple(int(tok.strip()) for tok in args.seeds.split(",") if tok.strip())
    if not seeds:
        raise ValueError("At least one seed must be provided.")
    if args.revision_share <= 0:
        raise ValueError("--revision-share must be > 0.")
    if args.grid_min > 6:
        raise ValueError("--grid-min must be <= 6.")

    profiles = load_dev_profiles(args.cohort_root)
    if args.limit_students > 0:
        profiles = profiles[: args.limit_students]

    exp = run_experiment(
        profiles=profiles,
        seeds=seeds,
        arms=ARM_NAMES,
        workers=args.workers,
        revision_share=args.revision_share,
        unlimited=args.unlimited,
        grid_min=args.grid_min,
    )
    results = aggregate_results(
        exp=exp,
        profiles=profiles,
        seeds=seeds,
        arms=ARM_NAMES,
        revision_share=args.revision_share,
        unlimited=args.unlimited,
        grid_min=args.grid_min,
    )
    table_md = render_table_md(results)

    args.out.mkdir(parents=True, exist_ok=True)
    results_path = args.out / "results.json"
    table_path = args.out / "table.md"
    results_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    table_path.write_text(table_md, encoding="utf-8")

    rt = results["runtime"]
    print(
        f"T046 done: {rt['completed_jobs']} jobs, {rt['scored_rows']} rows, "
        f"{rt['total_card_days']:,} card-days in {rt['elapsed_seconds']:.2f}s "
        f"({rt['workers']} workers) -> {results_path}, {table_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
