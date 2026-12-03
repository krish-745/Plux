"""The 13 measures of docs/product/measures-risks-decisions.md section 13, each with an honest status.

Status is one of: a number, "not wired: needs ...", or "not automatable: ...". Never a placeholder number.
"""
from __future__ import annotations

from evals.adapters import engine

MEASURES = [  # id, name, target, status when not measured
    ("M-01", "Readiness gained per student per week (north star)", "report", "not wired: needs stream 6/7 time machine + stream 5 forecast"),
    ("M-02", "Time from sign-up to first proof", "< 10 min", "not automatable: hallway test, 5 students"),
    ("M-03", "Plans valid against every rule", "100%", "not wired: needs stream 5 plan() + check() on main"),
    ("M-04", "Recommendations that exist in the KB", "100%", "not wired: needs stream 5 plan() + stream 3/4 catalogue"),
    ("M-05", "Mastered content reassigned", "0", "not wired: needs stream 5 plan()/next_step() on main"),
    ("M-06", "Same input, same plan", "100%", "not wired: needs stream 5 plan()"),
    ("M-07", "Questions to a usable diagnosis", "<= 12", None),
    ("M-08", "Same answer, same grade", "10 of 10", "not wired: needs stream 6 open-answer grader (EXP M1)"),
    ("M-09", "8.5 events producing a change with a reason", "11 of 11", "not wired: needs stream 5 adapt() (EXP A4); cases ready in evals/events.yaml"),
    ("M-10", "Changes approved without 'Not this'", "report", "not automatable: hallway tests"),
    ("M-11", "Students following their plan 4+ weeks", "report", "not automatable: needs real users"),
    ("M-12", "Student-rated usefulness", "report", "not automatable: hallway tests, survey"),
    ("M-13", "Guardrails (autonomy, sessions ending in a check, flags)", "report", "not wired: needs app session logs"),
]


def table(hidden):
    rows = []
    for mid, name, target, status in MEASURES:
        value = None
        if mid == "M-07":
            r = engine.m07(hidden)
            if r is None:
                status = "not wired: set ENGINE_PATH to a checkout with stream 5 engine/"
            else:
                value = r
                status = (f"median {r['median_questions']} questions (max {r['max_questions']}); usable at stop "
                          f"{r['usable_share']:.0%} vs {r['baseline_share']:.0%} for a no-question baseline "
                          f"[{r['usable_definition']}, proposed; {r['cards']} one-leaf cards; engine {r['engine_commit']}]")
        rows.append({"id": mid, "measure": name, "target": target, "status": status, "value": value})
    return rows
