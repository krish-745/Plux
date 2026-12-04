"""Dedicated replay runner for shrunk fixtures under ``evals/compare/fixtures/``.

Imports only stdlib and ``evals.compare.shrink`` (namespace-safe, no dependency
on other files in ``evals/compare/``).

Entrypoint::

    python -m evals.compare.shrink_replay --help
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping

from evals.compare.shrink import (
    DEFAULT_FIXTURES_DIR,
    ReplayResult,
    RuleFn,
    RuleRegistry,
    replay_directory,
    replay_fixture,
)


def replay_all(
    fixtures_dir: Path | str = DEFAULT_FIXTURES_DIR,
    *,
    registry: RuleRegistry | None = None,
    rules: Mapping[str, RuleFn] | None = None,
) -> dict[str, Any]:
    """Replay all fixtures in ``fixtures_dir`` and return a structured summary."""
    results = replay_directory(fixtures_dir, registry=registry, rules=rules)
    violated = [r for r in results if r.violated]
    reproduced = [r for r in results if r.violated and r.matches_recorded_failure]
    passed = [r for r in results if r.passed]
    return {
        "fixtures_dir": str(fixtures_dir),
        "total": len(results),
        "violated_count": len(violated),
        "matched_count": len(reproduced),
        "passed_count": len(passed),
        "all_reproduced": bool(results) and len(reproduced) == len(results),
        "all_passed": bool(results) and len(passed) == len(results),
        "results": [r.to_dict() for r in results],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m evals.compare.shrink_replay",
        description="Replay saved shrunk fixtures against deterministic verifier rules.",
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=str(DEFAULT_FIXTURES_DIR),
        help="Fixture JSON file or directory to replay (default: evals/compare/fixtures).",
    )
    parser.add_argument(
        "--mode",
        choices=("verify-planted", "regression"),
        default="verify-planted",
        help=(
            "verify-planted: exit 0 when every fixture reproduces its failure; "
            "regression: exit 0 when every fixture passes."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    target = Path(args.target)

    if target.is_file():
        results: list[ReplayResult] = [replay_fixture(target)]
    else:
        results = replay_directory(target)

    if args.mode == "verify-planted":
        ok = bool(results) and all(r.violated and r.matches_recorded_failure for r in results)
    else:
        ok = bool(results) and all(r.passed for r in results)

    payload = {
        "mode": args.mode,
        "ok": ok,
        "total": len(results),
        "results": [r.to_dict() for r in results],
    }

    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        for r in results:
            label = "FAIL" if r.violated else "PASS"
            print(
                f"{label} fixture={r.fixture_id} rule={r.rule_id} "
                f"seed={r.seed} matches={r.matches_recorded_failure} reason={r.reason}"
            )
        if not results:
            print(f"NO_FIXTURES target={target}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
