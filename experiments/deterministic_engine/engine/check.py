"""check(plan): plan -> violations. Pure. The independent validator is the implementation (D009 section 4);
the caller loads `Facts` once (app.validator.check.load_facts) and passes them in.
"""

from __future__ import annotations

from app.domain import PlanContent, PlanRequest, Violation
from app.validator.check import Facts, validate


def check(plan: PlanContent, req: PlanRequest, facts: Facts) -> list[Violation]:
    """Empty list means valid. Sorted, so the same input gives the same list."""
    return validate(facts, req, plan)
