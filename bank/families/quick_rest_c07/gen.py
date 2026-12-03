"""Build deterministic numeric quick checks for T192 chunk 07."""

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_rest_c07"


def uncertainty_cases():
    scenarios = (
        (
            "source labels",
            (("retrieved handbook clause", "Verified: handbook §2"),
             ("model suggestion", "Suggestion: try a shorter label"),
             ("retrieved row", "Likely match"),
             ("model estimate", "Verified: around 12")),
            (1, 2),
        ),
        (
            "stale search results",
            (("no matching records", "No matching records in the 2025–2026 logs; broaden the search"),
             ("yesterday's snapshot", "The snapshot is from yesterday; confirm against the live source"),
             ("no matching records", "No matching records"),
             ("partial results", "The answer is definitely 14")),
            (1, 2),
        ),
        (
            "stakes and next steps",
            (("high", "This security claim is unverified; have a reviewer check it before release"),
             ("high", "This is probably safe; run it now"),
             ("low", "Pick one of these three subject-line drafts"),
             ("low", "Confidence is exactly 63.000%")),
            (1, 3),
        ),
    )
    for topic, candidates, expected_positions in scenarios:
        count = sum(_uncertainty_policy_applies(topic, candidate) for candidate in candidates)
        reference = len(expected_positions)
        yield Case(
            f"A design review checks four response displays for {topic}: {candidates}. "
            f"Rule: {_uncertainty_rule(topic)} How many displays apply the rule correctly?",
            f"Displays at positions {expected_positions} apply the stated policy; there are {reference}.",
            count, reference, f"{topic} policy case classification",
            "Apply the stated source, freshness, or stakes rule to each display.",
            "Mark each display that meets the rule, then count the marked positions.",
        )


def _uncertainty_policy_applies(topic, candidate):
    state, display = candidate
    if topic == "source labels":
        return (state == "model suggestion" and display.startswith("Suggestion:")) or (
            state == "retrieved handbook clause" and display.startswith("Verified:")
        )
    if topic == "stale search results":
        return state in ("no matching records", "yesterday's snapshot") and (
            "No matching records" in display and "broaden" in display
            or "yesterday" in display and "confirm" in display
        )
    return (state == "high" and "unverified" in display and "reviewer" in display
            or state == "low" and "these three" in display)


def _uncertainty_rule(topic):
    return {
        "source labels": "Mark retrieved facts as verified and model suggestions as suggestions.",
        "stale search results": "State when records are missing or stale and give a concrete verification or search next step.",
        "stakes and next steps": "For high-stakes claims, flag uncertainty and require human review; for low-stakes work, offer 2–3 lightweight options.",
    }[topic]


def capability_cases():
    scenarios = (
        (
            "course assistant",
            ("search course handbooks", "compare timetable options", "save draft schedules",
             "read seat counts refreshed nightly at 02:00"),
            ("search course handbooks", "submit official registration", "save draft schedules",
             "read live seat counts"),
            (1, 3),
        ),
        (
            "invoice assistant",
            ("search saved invoices", "draft replies for review"),
            ("search saved invoices", "issue refunds", "read bank statements", "draft replies for review"),
            (1, 4),
        ),
        (
            "calendar assistant",
            ("read calendar events", "send meeting invites"),
            ("read calendar events", "delete calendar events", "send meeting invites", "read contacts"),
            (1, 3),
        ),
    )
    for scope, contract, claims, expected_positions in scenarios:
        count = sum(claim in contract for claim in claims)
        reference = len(expected_positions)
        yield Case(
            f"An onboarding card describes an agent for {scope}. Its contract allows these tasks: {contract}. "
            f"Which listed candidate claims are within that contract: {claims}? How many are allowed?",
            f"Claims at positions {expected_positions} appear in the contract; there are {reference}.",
            count, reference, f"{scope} capability-contract comparison",
            "Check task scope, read versus write effects, and any stated data limits.",
            "Compare each claimed match with the contract, then count the matching descriptions.",
        )


def hierarchy_cases():
    scenarios = (
        ((("heading", 24, 700), ("body", 14, 400), ("button", 18, 600), ("caption", 14, 400)), (1,)),
        ((("price", 18, 600), ("page title", 24, 700), ("helper", 14, 400), ("nav", 18, 600)), (2,)),
        ((("alert title", 24, 700), ("alert body", 18, 600), ("button", 18, 600), ("footnote", 14, 400)), (1,)),
    )
    for elements, expected_positions in scenarios:
        count = sum((size, weight) == (24, 700) for _, size, weight in elements)
        reference = len(expected_positions)
        yield Case(
            f"A design system fixes hierarchy tokens as primary 24 px/700, secondary 18 px/600, tertiary 14 px/400. "
            f"The measured elements (name, font size, weight) are {elements}. How many use the primary token?",
            f"Element positions {expected_positions} use 24 px/700, so the count is {reference}.",
            count, reference, "fixed-scale primary hierarchy token count",
            "Use the fixed scale: primary means exactly 24 px at weight 700.",
            "Compare each element's measured size and weight with the primary token, then count matches.",
        )


def mom_test_cases():
    scenarios = (
        (("When did you last pay to solve this problem?", "Would you pay for an app that solved it?",
          "What did you do the last time the problem happened?", "Imagine this feature existed; would you use it?"), (1, 3)),
        (("Tell me about the last time you changed providers.", "Would a lower price make you switch?",
          "How would you handle this next month?", "What did you do after the last delivery was late?"), (1, 4)),
        (("What did you do the last time your team missed a deadline?", "Do you like this idea?",
          "When did you last use a workaround, and what was it?", "Would you recommend a tool like this?"), (1, 3)),
    )
    for questions, expected_positions in scenarios:
        count = sum(_asks_about_past_behavior(question) for question in questions)
        reference = len(expected_positions)
        yield Case(
            f"A qualifying Mom Test question asks about a specific past action or event; hypothetical interest and "
            f"reactions to an idea do not qualify. Questions: {questions}. How many qualify?",
            f"Questions at positions {expected_positions} ask about specific past behavior; there are {reference}.",
            count, reference, "specific past-behavior question classification",
            "Look for an actual past event or action, not a hypothetical future or opinion.",
            "Count questions asking what happened or what the person did in a specific past instance.",
        )


def _asks_about_past_behavior(question):
    return question.startswith(("When did you last", "What did you do the last time",
                                "What did you do after the last", "Tell me about the last time"))


def iteration_cases():
    scenarios = (
        ((("A", 42, 55, 3, 3), ("B", 50, 61, 2, 2), ("C", 45, 60, 1, 2)), (1, 2)),
        ((("A", 60, 70, 4, 4), ("B", 60, 69, 3, 2), ("C", 35, 48, 2, 2)), (1, 3)),
        ((("A", 71, 80, 0, 0), ("B", 48, 59, 5, 6), ("C", 20, 30, 1, 1)), (3,)),
    )
    for variants, expected_positions in scenarios:
        count = sum(after - before >= 10 and errors_after <= errors_before
                    for _, before, after, errors_before, errors_after in variants)
        reference = len(expected_positions)
        yield Case(
            f"Accept an iteration when task completion rises by at least 10 percentage points and critical errors "
            f"do not increase. Measured variants (name, completion before/after, errors before/after): {variants}. "
            "How many pass?",
            f"Variants at positions {expected_positions} meet both criteria; there are {reference}.",
            count, reference, "measured iteration acceptance rule",
            "Check the completion-point change and compare critical-error counts.",
            "Count variants with a gain of at least 10 points and no increase in critical errors.",
        )


def clickable_mockup_cases():
    fixtures = (
        ("Cart", {"Cart": {"checkout": "Address"}, "Address": {"next": "Payment"}, "Payment": {"buy": "Done"}},
         (("checkout", "next", "buy"), ("checkout", "buy"), ("checkout", "next")), "Done", (1,)),
        ("Home", {"Home": {"browse": "List"}, "List": {"first": "Detail", "second": "Detail"},
                  "Detail": {"save": "Saved"}},
         (("browse", "first", "save"), ("browse", "second", "save"), ("first", "save")), "Saved", (1, 2)),
        ("Start", {"Start": {"join": "Email", "help": "Help"}, "Email": {"send": "Code"},
                   "Code": {"confirm": "Done"}, "Help": {"back": "Start"}},
         (("help", "back", "join", "send", "confirm"), ("join", "send", "confirm"),
          ("join", "confirm"), ("help", "confirm")), "Done", (1, 2)),
    )
    for start, links, paths, goal, positions in fixtures:
        reached = []
        for path in paths:
            frame = start
            for button in path:
                frame = links.get(frame, {}).get(button)
                if frame is None:
                    break
            reached.append(frame)
        yield Case(
            f"A Figma prototype starts on {start}. Its only On click → Navigate to interactions are "
            f"{links}, listed as frame → (button → destination). An unavailable button fails the test path. "
            f"How many of these independent click paths end on {goal}? {paths}",
            f"The final frames are {reached} in the listed order (None marks a broken path). "
            f"Paths {positions} reach {goal}.",
            reached.count(goal), len(positions), "simulate Figma prototype links against independently traced paths",
            "Start each path on the stated initial frame.",
            "After each click, use the destination frame's own links for the next button.",
        )


def feedback_cases():
    records = (
        ("watched the participant tap Back twice and lose their application", True),
        ("the prototype is awesome", False),
        ("participant went to Settings when asked to download their receipt", True),
        ("I might use it in the future", False),
        ("participant missed the invite control and searched Help", True),
        ("give it a nicer vibe", False),
    )
    fixtures = (((0, 1, 2, 3), (1, 3)), ((4, 3, 5), (1,)), ((2, 4, 5, 0), (1, 2, 4)))
    for selected, positions in fixtures:
        notes = [records[i][0] for i in selected]
        yield Case(
            f"A prototype observer saves raw notes: {notes}. How many record an action a participant actually took on a named "
            "part of the prototype, so the team can locate what happened during the test?",
            f"Notes at positions {positions} describe observed actions on a named part of the prototype.",
            sum(records[i][1] for i in selected), len(positions), "distinguish observed prototype behavior from opinions",
            "Identify notes that describe what the participant actually did.",
            "An opinion or a hypothetical future action does not identify an observed prototype interaction.",
        )


def investor_question_cases():
    fixtures = (
        ("customer acquisition cost", ("How much do you spend to win one paying customer?",
         "How much revenue did customers renew?", "How much cash is in the bank?"), (1,)),
        ("cash runway", ("How many months until your current cash runs out?", "How long is the typical sales cycle?",
         "At this monthly burn, when do you exhaust cash?"), (1, 3)),
        ("retention", ("How many paid users from last year's cohort are still paying?",
         "How many new prospects entered the funnel?", "What share renewed a second year?",
         "How much did the last round raise?"), (1, 3)),
    )
    for topic, questions, positions in fixtures:
        markers = {"customer acquisition cost": ("spend to win",), "cash runway": ("cash runs out", "exhaust cash"),
                   "retention": ("still paying", "renewed")}
        count = sum(any(marker in question for marker in markers[topic]) for question in questions)
        yield Case(
            f"An investor asks the founder these questions: {questions}. How many are asking about {topic}?",
            f"Questions at positions {positions} ask about {topic}.",
            count, len(positions), "identify the requested business metric in investor questions",
            "Identify the business quantity each question asks for.",
            "Count only the questions whose requested quantity is the topic named in the prompt.",
        )


BUILDERS = {
    "des_showing_uncertainty": uncertainty_cases,
    "des_size_and_weight": hierarchy_cases,
    "des_the_mom_test": mom_test_cases,
    "des_tool_and_capability_descriptions": capability_cases,
    "fnd_a_first_version_iterating": iteration_cases,
    "fnd_clickable_mockups_figma": clickable_mockup_cases,
    "fnd_collecting_feedback": feedback_cases,
    "fnd_common_investor_questions": investor_question_cases,
}


def generate():
    items = []
    for skill, build in BUILDERS.items():
        for index, case in enumerate(build(), 1):
            if case.result != case.checked:
                raise ValueError(f"{skill} variant {index}: {case.method} disagrees with key")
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
