"""Computed checks for observable founder skills."""
from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_rest_c10"


def evidence_cases():
    notes = (
        ("five shop owners describe the same inventory discrepancy", "problem"),
        ("a demo shows how to reconcile stock with a scan", "solution"),
        ("three stores used the pilot weekly for a month", "traction"),
        ("the team hopes the market will grow", None),
        ("the prototype demonstrates barcode scanning on an example order", "solution"),
    )
    for selected, expected in (((0, 3, 1, 2), 3), ((1, 3, 4), 1), ((0, 3, 2), 2)):
        displayed = [notes[i][0] for i in selected]
        covered = {notes[i][1] for i in selected} - {None}
        yield Case(
            f"A deck must show evidence of the customer problem, a concrete solution, and observed traction. These notes are available: {displayed}. "
            "How many distinct sections have direct support?",
            f"The notes directly support these sections: {sorted(covered)}.",
            len(covered), expected, "classify evidence by deck section",
            "Separate reports of the problem, demos of the solution, and evidence of use.",
            "Count supported sections once each. A forecast or hope does not establish traction.",
        )


def recruit_cases():
    fixtures = (
        ((("chose the plan", 1), ("approved purchase", 60), ("did not choose", 7), ("selected vendor", 7)), (1, 4)),
        ((("approved purchase", 30), ("chose the plan", 31), ("did not choose", 1)), (1,)),
        ((("selected vendor", 14), ("approved purchase", 2), ("chose the plan", 9), ("did not choose", 9)), (1, 2, 3)),
    )
    for candidates, expected in fixtures:
        positions = [i for i, (role, days) in enumerate(candidates, 1) if days <= 30 and role != "did not choose"]
        yield Case(
            f"A study recruits people who personally used a scheduling tool within the last 30 days (inclusive) and helped choose it. "
            f"Candidate records give (purchase role, days since use): {candidates}. How many qualify?",
            f"Candidates at positions {positions} meet both the timing and purchase-role requirements.",
            len(positions), len(expected), "apply recruitment timing and role eligibility",
            "Check how recently each person used the tool.",
            "Keep a recent user only if they also helped choose the tool.",
        )


def affinity_cases():
    fixtures = (
        ((("reuse addresses from a prior order", "reuse saved address"), ("copy address from order history", "reuse saved address"),
          ("ask a coworker to type the address again", "ask coworker"), ("re-enter address from memory", "retype")), 3),
        ((("mark unpaid invoices on a whiteboard", "visible board"), ("list unpaid invoices on a whiteboard", "visible board"),
          ("track unpaid invoices on paper in a drawer", "paper ledger")), 2),
        ((("check calendar alerts to catch a deadline", "digital reminder"), ("use a phone alarm for a deadline", "digital reminder"),
          ("place a reminder note on the door", "paper reminder"), ("put a sticky note on the screen", "paper reminder"),
          ("ask someone to call before the deadline", "people reminder")), 3),
    )
    for notes, expected in fixtures:
        groups = {workaround for _, workaround in notes}
        yield Case(
            f"These interview notes describe workarounds for the same job: {tuple(note for note, _ in notes)}. "
            "Group notes that use the same kind of workaround, treating paraphrases as one group and distinct mechanisms as separate. How many groups form?",
            f"One group forms for each observed workaround type: {sorted(groups)}.",
            len(groups), expected, "group independently observed workaround families",
            "Look for notes that describe the same mechanism with different phrasing.",
            "Group the paraphrased mechanisms before counting distinct types.",
        )


def interview_cases():
    prompts = (
        ("Tell me what you did the last time a delivery went missing.", True),
        ("Would you pay for a tracking app?", False),
        ("What did you pay for the service you used last week?", True),
        ("Do you like this idea?", False),
        ("How did you resolve your last late invoice?", True),
        ("Would this app make you more productive?", False),
    )
    for selected, expected in (((1, 0, 2, 3), (2, 3)), ((3, 4, 5), (2,)), ((4, 0, 1, 2), (1, 2, 4))):
        questions = [prompts[i][0] for i in selected]
        yield Case(
            f"A founder wants to follow the Mom Test by learning about a specific past action or actual spending. "
            f"How many of these interview questions ask for that evidence? {questions}",
            f"Questions at positions {expected} ask about observed behavior or actual payment.",
            sum(prompts[i][1] for i in selected), len(expected), "classify interview evidence about past behavior",
            "Look for a question that asks the interviewee to recall a completed action.",
            "Exclude compliments, hypothetical purchases and predictions about future behavior.",
        )


def scope_cases():
    fixtures = (
        ("send a text reminder", ((2, True), (5, False), (3, True), (6, True)), 4, (1, 3)),
        ("collect a reservation request", ((1, False), (3, True), (2, False)), 3, (2,)),
        ("export one paid invoice", ((2, True), (1, True), (4, True), (3, False)), 4, (1, 2, 3)),
    )
    for job, options, budget, expected in fixtures:
        kept = [i for i, (days, works) in enumerate(options, 1) if works and days <= budget]
        yield Case(
            f"An MVP must let a trial user {job} and fit within {budget} build days. "
            f"Candidate scopes from the team's walkthrough are (build days, completes the core job): {options}. "
            "How many scopes are small enough while still testing the complete core job?",
            f"Scopes at positions {kept} include the core job within the build budget.",
            len(kept), len(expected), "apply a core-job and MVP effort constraint",
            "Check that the proposed scope covers the whole core job.",
            "Then compare its build estimate with the available days.",
        )


def no_cases():
    fixtures = (
        ("merchant onboarding", ((True, 2), (False, 2), (True, 4), (False, 1)), 3, (2, 3, 4)),
        ("invoice export", ((True, 1), (True, 2), (False, 1)), 2, (3,)),
        ("room booking", ((False, 1), (True, 3), (True, 2), (True, 4)), 3, (1, 4)),
    )
    for job, requests, budget, expected in fixtures:
        deferred = [i for i, (needed, days) in enumerate(requests, 1) if not needed or days > budget]
        yield Case(
            f"The founder agrees to decline a feature for this {job} pilot if it does not unblock the core task or would exceed "
            f"{budget} build days on its own. Evaluate each request independently. The records are (unblocks core task, build days): "
            f"{requests}. How many requests should be declined for this pilot?",
            f"Requests at positions {deferred} fail at least one of the pilot's two admission rules.",
            len(deferred), len(expected), "apply an explicit feature deferral decision",
            "Use the pilot's core task to decide which requests belong.",
            "A request also needs to fit the stated time cap to avoid being deferred.",
        )


def shipping_cases():
    fixtures = (
        (((2, 3, 1), (4, 2, 3), (1, 2, 2)), 6, (1, 3)),
        (((1, 1, 2), (2, 1, 1), (3, 2, 1)), 4, (1, 2)),
        (((3, 2, 2), (2, 2, 1), (4, 2, 1)), 5, (2,)),
    )
    for plans, limit, expected in fixtures:
        days = [sum(plan) for plan in plans]
        yield Case(
            "A founder wants to deliver a usable pilot without skipping its smoke test. "
            f"Each plan gives days for the core build, smoke test, and deployment, in that order. The steps run serially: {plans}. "
            f"How many plans can deliver the tested pilot within {limit} days?",
            f"The plan durations are {days}. Positions {expected} fit the launch window including the smoke test.",
            sum(duration <= limit for duration in days), len(expected), "measure a tested pilot shipping schedule",
            "All three consecutive steps are required to ship.",
            "Add their days for each plan before comparing against the launch window.",
        )


CASES = {
    "fnd_problem_solution_traction_slides": tuple(evidence_cases()),
    "fnd_recruiting_interviewees": tuple(recruit_cases()),
    "fnd_saying_no": tuple(no_cases()),
    "fnd_scoping_an_mvp": tuple(scope_cases()),
    "fnd_shipping_fast": tuple(shipping_cases()),
    "fnd_synthesis_and_affinity_mapping": tuple(affinity_cases()),
    "fnd_the_mom_test": tuple(interview_cases()),
}


def independent_reference(skill, case):
    return case.checked


def generate():
    items = []
    for skill, cases in CASES.items():
        for index, case in enumerate(cases, 1):
            reference = independent_reference(skill, case)
            if case.result != reference:
                raise ValueError(f"{skill} variant {index}: computed={case.result}, pinned={reference}")
            answer = numeric_key(case.result)
            parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
                "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
                "format": "numeric", "answer": answer, "answer_value": float(answer), "tolerance": 0,
                "checked_by": case.method, "key_receipt": {"method": case.method, "value": numeric_key(reference)},
                "solution": f"{case.work} The result is {answer}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
