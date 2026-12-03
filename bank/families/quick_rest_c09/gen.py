"""Build objective, synthetic founder structure and tool checks."""

from dataclasses import dataclass

from bank.common import PARTS, write_items
from bank.families.quick_check import numeric_key

FAMILY = "quick_rest_c09"


@dataclass(frozen=True)
class Case:
    skill: str
    prompt: str
    work: str
    result: int
    checked: int
    method: str
    nudge: str
    step: str


def no_code_tool_cases():
    fixtures = (
        (("A", (1, 1, 1)), ("B", (1, 0, 1)), ("C", (1, 1, 0)), ("D", (1, 1, 1))),
        (("North", (1, 0, 1)), ("East", (1, 1, 1)), ("South", (0, 1, 1)), ("West", (1, 1, 0))),
        (("Maple", (1, 1, 1)), ("Cedar", (0, 1, 1)), ("Birch", (1, 1, 0)), ("Pine", (1, 0, 1)), ("Elm", (1, 1, 1))),
    )
    for tools in fixtures:
        count = sum(all(capabilities) for _, capabilities in tools)
        yield Case(
            "fnd_no_code_tools",
            f"A synthetic no-code comparison lists (tool, supports drag-and-drop, CSV export, built-in sign-in): {tools}. "
            "How many tools satisfy all three explicit needs?",
            f"Check each capability tuple against (1, 1, 1); qualifying tools: "
            f"{[name for name, capabilities in tools if all(capabilities)]}.",
            count,
            len([1 for name in ("A", "B", "C", "D", "East", "Maple", "Elm")
                 if name in {tool for tool, capabilities in tools if capabilities == (1, 1, 1)}]),
            "capability conjunction count",
            "A tool qualifies only when every listed need is supported.",
            "Inspect each tuple and count those with three true entries.",
        )


def paper_prototype_cases():
    fixtures = (
        (("welcome", "browse", "details", "contact"), ("welcome", "browse", "details", "contact")),
        (("start", "search", "results", "empty", "profile"), ("start", "search", "results", "empty")),
        (("home", "catalog", "item", "cart", "confirmation"), ("home", "catalog", "item", "cart", "confirmation")),
    )
    for required, included in fixtures:
        # The synthetic prototype provides an explicit checklist; count present required screens.
        count = sum(screen in included for screen in required)
        pinned = len(set(required).intersection(included))
        yield Case(
            "fnd_paper_prototypes",
            f"A paper-prototype brief explicitly requires screens {required}. A learner's synthetic prototype contains "
            f"screens {included}. How many required screens are present?",
            f"Match the required screen labels against the prototype: {count} required screens are present.",
            count,
            pinned,
            "explicit prototype screen checklist",
            "Compare labels with the brief's required screen list.",
            "Count required labels that also appear in the prototype.",
        )


def pitch_deck_structure_cases():
    template = ("problem", "customer", "solution", "evidence", "business_model", "ask")
    decks = (
        ("problem", "customer", "solution", "evidence", "business_model", "ask"),
        ("problem", "solution", "customer", "evidence", "ask", "business_model"),
        ("customer", "problem", "solution", "ask", "evidence", "business_model"),
    )
    for deck in decks:
        positions = sum(expected == actual for expected, actual in zip(template, deck, strict=True))
        # Independent reference: enumerate the fixed position pairs, rather than summing zipped equality.
        checked_positions = [index for index in range(len(template)) if template[index] == deck[index]]
        yield Case(
            "fnd_pitch_deck_structure",
            f"An explicit deck template requires slide order {template}. A synthetic deck has slide order {deck}. "
            "How many positions contain the template's required slide type?",
            f"Positions matching the explicit template are {[index + 1 for index in checked_positions]}; "
            f"there are {positions}.",
            positions,
            len(checked_positions),
            "explicit slide-position comparison",
            "Compare each slide with the template at the same position.",
            "Count matching positions; do not grade the pitch or the quality of its content.",
        )


def open_interview_cases():
    choices = (
        ("What happened the last time an invoice was late?", "open"),
        ("Did the invoice arrive on time?", "closed"),
        ("How do you decide which invoice to pay first?", "open"),
        ("Was the reminder sent by email or text?", "closed"),
        ("Walk me through your most recent supplier payment.", "open"),
        ("How satisfied are you on a scale from one to five?", "closed"),
        ("Which of the three payment plans did you choose?", "closed"),
    )
    fixtures = (((0, 1, 2, 3), (1, 3)), ((5, 4, 6, 3), (2,)), ((4, 2, 5, 0), (1, 2, 4)))
    for selected, expected in fixtures:
        prompts = [choices[i][0] for i in selected]
        count = sum(choices[i][1] == "open" for i in selected)
        yield Case(
            "fnd_open_ended_questions",
            f"A founder is preparing a customer interview. How many of these prompts invite an explanation or narrative "
            f"without asking for a yes/no, a fixed choice, or a numerical rating? {prompts}",
            f"Prompts at positions {expected} ask for an explanation or narrative in the interviewee's own words.",
            count, len(expected), "classify interview prompt response formats",
            "Consider what kind of response each question invites.",
            "Exclude binary questions, fixed options, and ratings.",
        )


def problem_evidence_cases():
    signals = (
        ("a buyer paid a contractor to handle the issue last week", True),
        ("a buyer said a mock-up looked attractive", False),
        ("a team has a weekly manual workaround requiring 45 minutes", True),
        ("a team says it would probably try a feature someday", False),
        ("a buyer stopped taking orders for an hour after the issue recurred", True),
        ("a buyer picked their favorite color for a sample screen", False),
    )
    fixtures = (((0, 1, 2, 3), (1, 3)), ((3, 4, 5), (2,)), ((0, 4, 5, 2), (1, 2, 4)))
    for selected, expected in fixtures:
        evidence = [signals[i][0] for i in selected]
        count = sum(signals[i][1] for i in selected)
        yield Case(
            "fnd_pain_vs_nice_to_have",
            "A founder records evidence about a customer problem. The review treats an actual payment, a recurring "
            f"time-consuming workaround, or a demonstrated interruption as evidence of pain. How many records qualify? {evidence}",
            f"Records at positions {expected} contain observed costs or disruption.",
            count, len(expected), "distinguish observed customer pain from stated preferences",
            "Look for an action or a realized consequence.",
            "Apply the stated evidence rule separately to each record.",
        )


def problem_solution_fit_cases():
    trials = (
        ("missed shift reminders", "roster alert", 40, 15, 5),
        ("slow invoice lookup", "indexed archive", 8, 4, 6),
        ("duplicate bookings", "slot reservation", 14, 2, 9),
        ("failed returns", "printed instructions", 18, 16, 7),
        ("incomplete applications", "field validation", 15, 5, 8),
    )
    fixtures = (((0, 1, 2), 10, 8, (3,)), ((2, 3, 4), 10, 8, (1, 3)), ((0, 1, 2, 4), 4, 5, (1, 2, 3, 4)))
    for selected, reduction, repeats, positions in fixtures:
        observations = [trials[i] for i in selected]
        passing = [i for i, (_, _, before, after, returned) in enumerate(observations, 1)
                   if before - after >= reduction and returned >= repeats]
        yield Case(
            "fnd_problem_solution_fit",
            "A pilot logs (customer problem, tested solution, problem occurrences before, occurrences after, customers who used it again). "
            f"The pilot considers fit demonstrated for its test only when incidents fall by at least {reduction} and at least {repeats} "
            f"customers use the solution again. How many pilots meet both criteria? {observations}",
            f"Pilots at positions {passing} meet both the reduction and repeat-use threshold.",
            len(passing), len(positions), "apply pilot thresholds to measured problem–solution fit",
            "Compute the drop in problem occurrences separately from repeat use.",
            "Check both thresholds for each tested solution.",
        )


BUILDERS = {
    "fnd_no_code_tools": no_code_tool_cases,
    "fnd_open_ended_questions": open_interview_cases,
    "fnd_pain_vs_nice_to_have": problem_evidence_cases,
    "fnd_paper_prototypes": paper_prototype_cases,
    "fnd_pitch_deck_structure": pitch_deck_structure_cases,
    "fnd_problem_solution_fit": problem_solution_fit_cases,
}


def generate():
    items = []
    for skill, build in BUILDERS.items():
        for index, case in enumerate(build(), 1):
            if case.skill != skill or case.result != case.checked:
                raise ValueError(f"{skill} variant {index}: independent reference disagrees with key")
            answer = numeric_key(case.result)
            parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "question_text": case.prompt,
                "source_kind": "generated",
                "needs_figure": False,
                "format": "numeric",
                "answer": answer,
                "answer_value": float(answer),
                "tolerance": 0,
                "checked_by": case.method,
                "key_receipt": {"method": case.method, "value": numeric_key(case.checked)},
                "solution": f"{case.work} The result is {answer}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
