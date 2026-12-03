"""Build independently checked numeric founder quick checks for T192 chunk 08."""

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key
from datetime import date

FAMILY = "quick_rest_c08"


CRITERIA = {
    "Competing alternatives": "a person currently uses or pays for a substitute",
    "Doing things that don't scale": "the founder personally performs a manual task to learn or validate the service",
    "Early adopters": "a person has paid for or actively uses a workaround",
    "Follow-ups": "a dated next contact is due on or before 2026-12-03",
    "Communities": "a group has known target users and a stated route to invite or interview them",
    "MVP types (landing page)": "the behavior gathers signup interest without delivering the service",
    "MVP types (concierge MVP)": "a person manually delivers the promised service to trial users",
    "MVP types (Wizard of Oz)": "the interface appears automated while a person fulfills requests behind it",
    "Job statements": "the statement gives a specific audience, situation, and desired outcome",
}


def _case(skill, index, rule, records, expected_positions):
    # The predicate computes the key from raw scenario facts; the pinned positions
    # are an independently reasoned reference list for the same concrete cases.
    qualifying = [record for record in records if rule(record)]
    checked = len(expected_positions)
    result = len(qualifying)
    facts = "; ".join(records)
    return Case(
        f"{skill}: Count cases where {CRITERIA[skill]}. Cases: {facts}. How many qualify?",
        f"Qualifying cases are positions {', '.join(map(str, expected_positions))}; counting them gives {checked}.",
        result, checked, f"{skill} case enumeration",
        "Apply the criterion to each case separately.",
        "Count only cases whose stated facts satisfy the criterion.",
    )


def _alternatives():
    rows = (
        (("uses a spreadsheet every week", "pays a bookkeeper", "does nothing today"), (1, 2)),
        (("hired a consultant", "uses a free template", "has no current workaround"), (1, 2)),
        (("keeps a paper log", "uses a competing app", "plans to try something later"), (1, 2)),
    )
    for i, (facts, expected) in enumerate(rows, 1):
        yield _case("Competing alternatives", i, lambda x: x.startswith(("uses", "pays", "hired", "keeps")), facts, expected)


def _manual_learning():
    rows = (
        (("founder manually matches each request to a supplier to learn demand", "software automatically routes requests", "founder sends a generic newsletter"), (1,)),
        (("founder personally onboards each shop and records objections", "automated onboarding sends a fixed tutorial", "team postpones onboarding"), (1,)),
        (("founder performs the service by hand for five customers to learn the workflow", "a contractor builds full automation before trials", "customers self-serve an existing tool"), (1,)),
    )
    for i, (facts, expected) in enumerate(rows, 1):
        yield _case("Doing things that don't scale", i, lambda x: x.startswith("founder manually") or x.startswith("founder personally") or x.startswith("founder performs"), facts, expected)


def _early_adopters():
    rows = (
        (("paid for a workaround last month", "said the idea sounds useful", "uses a workaround every day"), (1, 3)),
        (("requested a demo but has not tried a solution", "bought a workaround", "uses a workaround weekly"), (2, 3)),
        (("is actively using a workaround", "plans to consider a purchase next year", "paid to solve the problem"), (1, 3)),
    )
    for i, (facts, expected) in enumerate(rows, 1):
        yield _case("Early adopters", i, lambda x: x.startswith(("paid", "uses", "bought", "is actively using")), facts, expected)


def _follow_ups():
    rows = (
        (("A next contact due 2026-12-03", "B next contact due 2026-12-05", "C next contact due 2026-12-02"), (1, 3)),
        (("A due 2026-12-03", "B due 2026-12-04", "C due 2026-12-01", "D has no agreed next-contact date"), (1, 3)),
        (("A due 2026-12-03", "B due 2026-12-06", "C due 2026-12-03", "D due 2026-12-08"), (1, 3)),
    )
    for i, (facts, expected) in enumerate(rows, 1):
        def due_by_today(record):
            token = record.rsplit(" ", 1)[-1]
            try:
                return date.fromisoformat(token) <= date(2026, 12, 3)
            except ValueError:
                return False
        yield _case("Follow-ups", i, due_by_today, facts, expected)


def _communities():
    rows = (
        (("a trade forum has 40 target shop owners and permits a research invitation", "a large general chat has no known shop owners", "a local group has 12 target shop owners and permits an invitation"), (1, 3)),
        (("a professional group has 25 target buyers and allows member interviews", "a broad social feed has no verified target users", "a customer association has 8 target buyers and offers an introduction"), (1, 3)),
        (("an online group has 30 target operators and allows a survey", "a newsletter has an unknown audience", "a meetup list has 15 target operators and an organizer introduction"), (1, 3)),
    )
    for i, (facts, expected) in enumerate(rows, 1):
        yield _case("Communities", i, lambda x: "target" in x and ("permits" in x or "allows" in x or "offers" in x or "introduction" in x), facts, expected)


def _mvp_types():
    rows = (
        ("landing page", ("page gathers signup interest only", "trial operators visibly fulfill the promise by hand", "UI appears automated while operators fulfill it manually"), (1,)),
        ("concierge MVP", ("page gathers signup intent only", "founder manually delivers the promised service to trial users", "completed software automatically fulfills requests"), (2,)),
        ("Wizard of Oz", ("UI appears automated while operators fulfill requests manually", "operators tell users the service is manual", "page gathers signups without providing a service"), (1,)),
    )
    for i, (archetype, facts, expected) in enumerate(rows, 1):
        skill = f"MVP types ({archetype})"
        def matches(record):
            if archetype == "landing page":
                return "gathers signup" in record
            if archetype == "concierge MVP":
                return "manually delivers the promised service" in record
            return "UI appears automated" in record
        yield _case(skill, i, matches, facts, expected)


def _job_statements():
    rows = (
        ((("new parents", "when planning a weekly grocery trip", "to know nearby formula availability"),
          ("commuters", "when a train service is delayed", "to estimate arrival time"),
          ("small-shop owners", "when closing each day", "to reconcile cash receipts")), (1, 2, 3)),
        ((("freelance designers", "when preparing a client invoice", "to verify billed hours"),
          ("restaurant managers", "when a shift starts", "to see unstaffed stations"),
          ("people", "sometimes", "to make things better")), (1, 2)),
        ((("clinic receptionists", "when a patient cancels", "to fill the appointment slot"),
          ("field technicians", "when arriving at a job site", "to identify the replacement part"),
          ("teachers", "when planning a lesson", "to identify students needing practice")), (1, 2, 3)),
    )
    for index, (cases, expected) in enumerate(rows, 1):
        records = tuple(f"{audience} | {situation} | {outcome}" for audience, situation, outcome in cases)
        def complete(record):
            audience, situation, outcome = record.split(" | ")
            return audience not in {"people", "anyone", "everyone"} and situation.startswith("when ") and outcome != "to make things better"
        yield _case("Job statements", index, complete, records, expected)


BUILDERS = {
    "fnd_competing_alternatives": _alternatives,
    "fnd_doing_things_that_don_t_scale": _manual_learning,
    "fnd_early_adopters": _early_adopters,
    "fnd_follow_ups": _follow_ups,
    "fnd_getting_users_communities": _communities,
    "fnd_mvp_types_landing_page_concierge_wizard_of_oz": _mvp_types,
    "fnd_job_statements": _job_statements,
}


def generate():
    items = []
    for skill, build in BUILDERS.items():
        for index, case in enumerate(build(), 1):
            if case.result != case.checked:
                raise ValueError(f"{skill} variant {index}: {case.method} disagrees with its reference")
            answer = numeric_key(case.result)
            parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
                "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
                "format": "numeric", "answer": answer, "answer_value": float(answer), "tolerance": 0,
                "checked_by": case.method, "key_receipt": {"method": case.method, "value": numeric_key(case.checked)},
                "solution": f"{case.work} The result is {answer}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
