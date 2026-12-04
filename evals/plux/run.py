"""Fail-closed Plux suite entry points for the shared registry."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from evals.plux.build import check
from evals.plux.port import Adapter, load_adapter
from evals.plux.review import approved_count
from evals.plux.score import metrics, score
from evals.plux.spec import CASE_COUNTS, ROOT, encode, read_cases


def run(suite: str, *, root: Path = ROOT, adapter: Adapter | None = None) -> dict:
    result = {"status": "FAIL", "case_count": CASE_COUNTS[suite], "case_sha256": None, "reviewed": None,
              "metrics": {} if suite == "claims_hard" else metrics(suite), "failed_ids": [], "pending": {}}

    def done(status: str, reason: str) -> dict:
        observed = ", ".join(f"{key}={rate['numerator']}/{rate['denominator']}"
                             for key, rate in result["metrics"].items() if rate["numerator"] is not None)
        return {**result, "status": status,
                "summary": f"{reason}; sha256={result['case_sha256']}" + (f"; {observed}" if observed else "")}

    try:
        rows, result["case_sha256"] = read_cases(root, suite)
        check(suite, rows)
        result["reviewed"] = approved_count(root, suite, rows)
        result["pending"] = {row["id"]: row["expected"].get("pending", "human review pending")
                             for row in rows if row["expected"].get("status") == "UNLABELLED"}
    except FileNotFoundError as exc:
        return done("NOT_BUILT", f"missing fixture or graph input ({exc.filename})")
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        return done("FAIL", f"invalid fixture or review ({type(exc).__name__}: {exc})")

    if suite == "claims_hard":
        return done("UNLABELLED", "supplemental claim gold is pending review")
    if os.environ.get("LLM_FAKE") != "1":
        return done("NOT_BUILT", "runtime checks require LLM_FAKE=1")
    try:
        runtime = load_adapter() if adapter is None else adapter
        if runtime is None or not callable(getattr(runtime, suite, None)):
            return done("NOT_BUILT", f"Plux {suite} adapter missing; gold {result['reviewed']}/{len(rows)} reviewed")
        if result["reviewed"] != len(rows) or result["pending"]:
            return done("UNLABELLED", f"gold {result['reviewed']}/{len(rows)} reviewed")
        passed, result["metrics"], result["failed_ids"] = score(suite, rows, runtime)
    except NotImplementedError as exc:
        return done("NOT_BUILT", f"Plux {suite} observation unavailable ({exc})")
    except Exception as exc:  # Missing or broken runtime evidence must fail closed inside the registry.
        return done("FAIL", f"adapter error ({type(exc).__name__}: {exc})")
    return done("PASS" if passed else "FAIL", "all bars met" if passed else "one or more bars missed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=CASE_COUNTS)
    args = parser.parse_args()
    result = run(args.suite)
    print(encode(result))
    # evals/__main__.py is owned by T143. This entry provides red exit
    # status locally for any non-PASS, including NOT_BUILT and UNLABELLED.
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
