"""Build numeric checks for objective design constraints in T192 chunk 05."""

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_rest_c05"


def iterating_cases():
    fixtures = (
        ("error-state visibility", ((True, True), (False, True), (True, False), (True, True))),
        ("text contrast", ((4.5, 44), (4.49, 48), (7.0, 40), (5.1, 48))),
        ("grid alignment", ((0, True), (2, True), (1, False), (0, True))),
    )
    for issue, revisions in fixtures:
        if issue == "error-state visibility":
            qualifies = lambda row: row[0] and row[1]
            description = "(error shown, existing action still works)"
        elif issue == "text contrast":
            qualifies = lambda row: row[0] >= 4.5 and row[1] >= 44
            description = "(contrast ratio, target size in CSS pixels)"
        else:
            qualifies = lambda row: row[0] == 0 and row[1]
            description = "(grid offset in px, original task still works)"
        passing = sum(qualifies(row) for row in revisions)
        reference = len([row for row in revisions if
                         (row[0] is True and row[1] is True) if issue == "error-state visibility"])
        if issue == "text contrast":
            reference = sum(1 for contrast, target in revisions if contrast >= 4.5 for _ in [0] if target >= 44)
        elif issue == "grid alignment":
            reference = sum(1 for offset, task_works in revisions if offset == 0 and task_works)
        yield Case(
            f"A team iterates after a usability check found {issue}. Candidate revisions are {revisions}, {description}. "
            "A revision counts only if it fixes the planted issue and preserves the stated working behavior. How many pass?",
            f"Apply both checks to each candidate; {passing} revision(s) pass.",
            passing, reference, "independent revision constraint enumeration",
            "Each candidate must fix the planted issue and keep the existing behavior working.",
            "Check both values in every pair, then count only candidates that satisfy both.",
        )


def font_pairing_cases():
    fixtures = (
        (("Display A", "display", 0.62), ("Text A", "body", 0.51), ("Text B", "body", 0.48), ("Display B", "display", 0.55)),
        (("Text C", "body", 0.57), ("Display C", "display", 0.60), ("Display D", "display", 0.51), ("Text D", "body", 0.50)),
        (("Display E", "display", 0.54), ("Text E", "body", 0.49), ("Text F", "body", 0.53), ("Display F", "display", 0.58)),
    )
    for fonts in fixtures:
        pairs = tuple((fonts[index], fonts[index + 1]) for index in (0, 2))
        # Pair order follows the supplied list: (display candidate, body candidate).
        eligible = [pair for pair in pairs if pair[0][1] == "display" and pair[1][1] == "body" and pair[1][2] >= 0.50]
        value = len(eligible)
        reference = sum(1 for display, body in pairs if display[1] == "display" and body[1] == "body"
                        and DecimalHundredths(body[2]) >= 50)
        yield Case(
            f"A design system tests font pairs with metrics (name, role, x-height/em): {pairs}. "
            "Count a pair only when its first font is tagged display, its second is tagged body, "
            "and the body font's x-height is at least 0.50em. How many pairs qualify?",
            f"The role and minimum x-height checks leave {value} qualifying pair(s).",
            value, reference, "font role and x-height constraint count",
            "The display/body order matters; check the body font's x-height against 0.50em.",
            "Count pairs with display first, body second, and body x-height >= 0.50em.",
        )


def DecimalHundredths(value):
    """Compare the specified two-decimal metrics as integer hundredths."""
    return round(value * 100)


def handoff_cases():
    runs = (
        (("timeout", "handoff"), ("timeout", "retry"), ("ok", "complete"), ("ambiguous", "handoff")),
        (("permission denied", "handoff"), ("permission denied", "complete"), ("ok", "complete")),
        (("invalid result", "handoff"), ("valid result", "complete"), ("invalid result", "retry"), ("valid result", "handoff")),
    )
    for outcomes in runs:
        expected_action = {"timeout": "handoff", "permission denied": "handoff",
                           "invalid result": "handoff", "ambiguous": "handoff",
                           "ok": "complete", "valid result": "complete"}
        correct = sum(action == expected_action[result] for result, action in outcomes)
        reference = sum(1 for result, action in outcomes if
                        (result in ("timeout", "permission denied", "invalid result", "ambiguous") and action == "handoff")
                        or (result in ("ok", "valid result") and action == "complete"))
        yield Case(
            f"A scripted agent run records (tool result, next action) as {outcomes}. "
            "The harness requires handoff for timeout, permission denied, invalid or ambiguous results; "
            "valid results should complete. How many runs follow the policy?",
            f"Check each recorded action against the harness rule; {correct} run(s) comply.",
            correct, reference, "scripted failure and handoff policy enumeration",
            "Failures or unclear results require handoff; valid results complete normally.",
            "Compare the next action for every tool result with the stated harness policy.",
        )


def tradeoff_cases():
    fixtures = (
        ("mobile onboarding", ((2, 12), (3, 8), (4, 13), (1, 6)), (1, 3, 4)),
        ("course search", ((2, 9), (3, 9), (1, 5), (4, 7)), (1, 3)),
        ("assignment upload", ((1, 10), (2, 14), (3, 18), (4, 15)), (1, 2, 3)),
    )
    for context, options, expected in fixtures:
        kept = [i for i, (days, points) in enumerate(options, 1)
                if not any(other_days <= days and other_points >= points and (other_days, other_points) != (days, points)
                           for other_days, other_points in options)]
        yield Case(
            f"For {context}, compare these design variants as (implementation days, measured task-completion gain): {options}. "
            "Discard a variant if another takes no longer, delivers at least as much gain, and is strictly better on either measure. How many variants remain?",
            f"Variants at positions {kept} still offer a trade-off. Every discarded variant has an alternative that matches or improves both measures.",
            len(kept), len(expected), "compare measured design trade-offs",
            "A lower day count and a higher gain are preferable.",
            "For each variant, search for another that matches or improves both measures and strictly improves one.",
        )


def conversation_cases():
    fixtures = (
        ("room booking", ((2, False, "clarify"), (1, True, "confirm"), (1, False, "answer"), (2, True, "confirm")), (1, 2, 3)),
        ("course selection", ((1, False, "clarify"), (3, True, "clarify"), (1, True, "answer")), (2,)),
        ("appointment scheduling", ((2, False, "answer"), (1, True, "confirm"), (3, False, "clarify"), (1, False, "confirm")), (2, 3)),
    )
    for context, turns, expected in fixtures:
        positions = [i for i, (matches, changes_data, reply) in enumerate(turns, 1)
                     if reply == ("clarify" if matches > 1 else "confirm" if changes_data else "answer")]
        yield Case(
            f"A {context} dialogue asks a disambiguating question when more than one intent matches. With exactly one intent "
            "it requests confirmation before changing data, and replies directly for an information-only request. "
            f"The logs contain (matched intents, changes data, reply type): {turns}. How many replies follow that dialogue rule?",
            f"Replies at positions {positions} match the branch selected by the dialogue rule.",
            len(positions), len(expected), "check dialogue turns against a state-dependent policy",
            "Decide if the dialogue needs to identify the intended action first.",
            "When exactly one intent remains, choose confirmation for a state change and a direct answer for an information request.",
        )


def design_thinking_cases():
    phase_by_activity = {
        "observe students trying the existing signup": "empathize",
        "synthesize observations into the core signup problem": "define",
        "sketch several ways to request the same information": "ideate",
        "build a clickable signup mock-up": "prototype",
        "give the mock-up to students and record task failures": "test",
    }
    activities = tuple(phase_by_activity)
    fixtures = (
        ((0, 1, 2, 4), "prototype", 3),
        ((0, 2, 3, 4), "define", 1),
        ((1, 0, 2, 3, 4), "test", 4),
    )
    order = ("empathize", "define", "ideate", "prototype", "test")
    for task_ids, phase, expected in fixtures:
        tasks = [activities[i] for i in task_ids]
        preceding = [task for task in tasks if order.index(phase_by_activity[task]) < order.index(phase)]
        count = len(preceding)
        yield Case(
            f"A team uses one pass of the design-thinking stages {order}. The signup project proposes these activities: {tasks}. "
            f"How many of them belong to a stage before {phase} in that pass?",
            f"By the nature of each activity, these belong to earlier stages: {preceding}.",
            count, expected, "classify activities and map them to design-thinking stage order",
            "Distinguish observing users, framing the problem, generating ideas, building a model, and testing it.",
            "Assign each activity to its stage, then count activities in stages before the named one.",
        )


BUILDERS = {
    "des_conversation_design": conversation_cases,
    "des_decisions_and_trade_offs": tradeoff_cases,
    "des_design_critique_round_iterating": iterating_cases,
    "des_design_thinking": design_thinking_cases,
    "des_failure_and_hand_off": handoff_cases,
    "des_font_pairing": font_pairing_cases,
}


def generate():
    items = []
    for skill, build in BUILDERS.items():
        for index, case in enumerate(build(), 1):
            if case.result != case.checked:
                raise ValueError(f"{skill} variant {index}: {case.method} disagrees with the key")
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
