"""Planning settings and the startup snapshot of the academic rule release."""

import os
from pathlib import Path

from experiments.prototype_1_3.academic_rules import RuleRelease

DEFAULT_RULES = {
    # extra credits a student can take beyond their programme, per semester after the next one
    "max_credits_per_sem": 8,
    # total credits and contact hours a semester may carry, the programme's own courses included; None = no limit
    "max_total_credits_per_sem": None,
    "max_contact_hours_per_sem": None,
    # when a completed-but-unproven topic lets its dependents start (T3): routine | proven | bridge_pass
    "t3_unlock": "routine",
    # share of the week for the current semester's courses; the goal gets the rest, and unused time flows across
    "academic_share": 0.60,
}
T3_UNLOCK_MODES = ("routine", "proven", "bridge_pass")

DEFAULT_RULES_DIR = Path(__file__).resolve().parents[2] / "seed" / "rules"


def load_real_rules(path: Path | None = None) -> dict:
    directory = Path(path) if path is not None else Path(os.getenv("FUNDA_RULES_DIR") or DEFAULT_RULES_DIR)
    return {"max_credits_per_sem": None, "academic_rules": RuleRelease.load(directory)}


REAL_RULES = load_real_rules()
