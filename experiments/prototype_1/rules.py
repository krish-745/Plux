"""Rules an admin can change at run time, with their defaults. One dict for the whole pipeline."""

DEFAULT_RULES = {
    # extra credits a student can take beyond their programme, per semester after the next one
    "max_credits_per_sem": 8,
    # when a completed-but-unproven topic lets its dependents start (T3): routine | proven | bridge_pass
    "t3_unlock": "routine",
}
T3_UNLOCK_MODES = ("routine", "proven", "bridge_pass")
