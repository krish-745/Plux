"""Rules an admin can change at run time, with their defaults. One dict for the whole pipeline.

DEFAULT_RULES are the mock seed's numbers (the unit tests rely on them). They are not the institute's. On real data
the institute's rules start unset (REAL_RULES) and are filled in from the ordinances.
"""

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

# The institute's own rules on the real-data path. None means "no rule set": nothing is invented.
# The values come from `ordinance.py`, which cites the clause for each.
from experiments.prototype_1_3.ordinance import real_rules  # noqa: E402

REAL_RULES = {"max_credits_per_sem": None, **real_rules()}
