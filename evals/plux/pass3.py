"""pass^k: a case passes only if every one of k runs passes (tau-bench, arXiv 2406.12045; R-276)."""
from __future__ import annotations

from typing import Callable

from evals.plux.spec import RUNS


def pass_k(run_once: Callable[[], tuple[bool, str]], k: int = RUNS) -> tuple[bool, list[str]]:
    """run_once returns (ok, why). Stops at the first failing run; the reasons say which run failed."""
    why = []
    for n in range(1, k + 1):
        ok, reason = run_once()
        if not ok:
            why.append(f"run {n} of {k}: {reason}")
            return False, why
    return True, why
