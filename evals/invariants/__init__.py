"""Planner and evaluation invariants: R-013 determinism, R-008 style twins, R-051 held-out seal."""
from __future__ import annotations

__all__ = ["run"]


def __getattr__(name: str):
    if name == "run":
        from evals.invariants.run import run

        return run
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
