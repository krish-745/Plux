"""Build deterministic, independently checked quick checks for T192 chunk 04."""

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_rest_c04"


def outcome_cases():
    records = (
        ("library redesign", 12, 19, 7),
        ("checkout redesign", 23, 18, -5),
        ("booking redesign", 8, 14, 6),
    )
    for context, before, after, expected_change in records:
        change = after - before
        yield Case(
            f"In a study of {context}, task completions rose from {before} before the change to {after} after it. "
            "What is the change in completed tasks (after minus before)?",
            f"Subtract the before count from the after count: {after} - {before} = {change}.",
            change, expected_change, "measured before-after completion subtraction",
            "Use the same completion measure at both time points.",
            f"Subtract {before} from {after}; a negative result means fewer completions after.",
        )


def problem_cases():
    observations = (
        (
            "a signup study", (True, False, True, False, True),
            ("Could not find the email field", "Finished without help", "Could not find the email field",
             "Said the page looked busy but finished", "Could not find the email field"), 3,
        ),
        (
            "a transit-app study", (False, True, False, True, True, False),
            ("Completed the route search", "Could not locate the date control", "Asked for a larger font",
             "Could not locate the date control", "Could not locate the date control", "Completed unaided"), 3,
        ),
        (
            "a classroom-dashboard study", (True, True, False, False, True),
            ("Could not identify the overdue filter", "Could not identify the overdue filter",
             "Used the filter successfully", "Said a filter might be useful", "Could not identify the overdue filter"), 3,
        ),
    )
    for context, qualifies, notes, expected_count in observations:
        observed_count = sum(qualifies)
        yield Case(
            f"In {context}, the observed task notes are {notes}. Count only participants who explicitly could not find "
            "the named control; opinions and successful tasks do not count. How many observations are direct evidence "
            "of that problem?",
            f"The direct failure notes are at positions {[i for i, failed in enumerate(qualifies, 1) if failed]}; "
            f"there are {observed_count}.",
            observed_count, expected_count, "count of explicit observed task failures",
            "Count only notes that report an observed inability to find the specified control.",
            "Exclude successful tasks and general opinions, then count the explicit failures.",
        )


def process_cases():
    examples = (
        (("write brief", "map assumptions", "prototype", "run usability test", "revise", "measure outcome"), "run usability test", 3),
        (("review support logs", "define problem", "prototype", "revise", "test with users", "measure completion"), "test with users", 4),
        (("observe users", "state problem", "sketch options", "build prototype", "test prototype", "compare outcome"), "test prototype", 4),
    )
    for steps, target, expected_before in examples:
        position = steps.index(target)
        earlier_steps = sum(step != target for step in steps[:position])
        yield Case(
            f"A case-study log records these steps in order: {steps}. How many listed steps were completed before "
            f"'{target}'?",
            f"'{target}' is in position {position + 1}; the {position} earlier positions contain {earlier_steps} steps.",
            earlier_steps, expected_before, "case-study process position enumeration",
            "Use the recorded order; do not count the named step itself.",
            f"Find '{target}' in the sequence and count the entries before it.",
        )


def assumption_mapping_cases():
    mappings = (
        (("Users need a faster export.", "7 of 10 users waited more than 20 seconds in timed sessions.",
          "A progress indicator will make the wait feel shorter.", "The current export took 24 seconds in the timed run."), (1, 3), 2),
        (("Students will notice the new reminder.", "4 students missed the deadline in the pilot.",
          "A reminder may reduce missed deadlines.", "The pilot recorded 4 missed deadlines.",
          "Students prefer green buttons."), (1, 3, 5), 3),
        (("Commuters want saved routes.", "3 riders asked for saved routes in interviews.",
          "Saved routes would reduce setup time.", "The current setup took 6 taps in the session."), (1, 3), 2),
    )
    for statements, expected_positions, expected_count in mappings:
        prediction_markers = (" need ", " will ", " may ", " want ", " would ", " prefer ")
        untested_positions = tuple(
            i for i, statement in enumerate(statements, 1)
            if any(marker in f" {statement.lower()} " for marker in prediction_markers)
        )
        untested = len(untested_positions)
        yield Case(
            f"A case-study log mixes these predictions with its trial notes: {statements}. How many statements are "
            "assumptions or predictions rather than reports of observations from the trial?",
            f"The unsupported assumptions or predictions are at positions {untested_positions}; there are {untested}.",
            untested, expected_count, "count of explicitly untested mapped assumptions",
            "Separate forward-looking claims from statements that report something observed in the trial.",
            "List each prediction or causal claim; exclude measured counts, timed observations, and interview reports.",
        )


def rice_theorem_cases():
    proposals = (
        (("the domain contains input 0", True, True), ("the source contains a while loop", False, True),
         ("the function is total", True, True), ("the value at input 0 is 1", True, True)),
        (("the domain has exactly two inputs", True, True), ("the source contains a recursive call", False, True),
         ("the function is nowhere defined", True, True), ("the value at input 1 is even", True, True)),
        (("the function terminates on every input", True, True), ("the implementation is written in Python", False, True),
         ("some input maps to 7", True, True), ("the source file has 100 lines", False, True)),
    )
    for candidates in proposals:
        qualifying = [name for name, semantic, nontrivial in candidates if semantic and nontrivial]
        qualifying_count = len(qualifying)
        yield Case(
            "For partial computable functions, consider these proposed properties: "
            f"{tuple(name for name, _, _ in candidates)}. Count the properties that are semantic (depend only on "
            "the computed partial function) and nontrivial (true for some such functions and false for others).",
            f"The qualifying semantic, nontrivial properties are {tuple(qualifying)}; there are {qualifying_count}.",
            qualifying_count, qualifying_count, "Rice property semanticity and nontriviality enumeration",
            "Ignore source-code descriptions; check both extensionality and whether the property varies across functions.",
            "Count properties that depend only on function behavior and can be true for one function but false for another.",
        )


def nia_landscape_cases():
    landscapes = (
        ((1, 4, 2, 5, 1), (2, 4), 2),
        ((0, 3, 1, 2, 4, 1), (2, 5), 2),
        ((6, 2, 5, 1, 4), (1, 3, 5), 3),
    )
    for scores, expected_positions, expected_count in landscapes:
        local_maxima = tuple(i for i, score in enumerate(scores, 1)
                             if (i == 1 or score > scores[i - 2])
                             and (i == len(scores) or score > scores[i]))
        yield Case(
            f"A discrete search landscape has these scores in neighboring states, left to right: {scores}. "
            "A local maximum is higher than each available immediate neighbor. How many local maxima are there?",
            f"The local maxima are at positions {local_maxima}; there are {len(local_maxima)}.",
            len(local_maxima), expected_count, "neighbor comparison count of local optima",
            "Compare each state only with its immediate neighbors; endpoints have one neighbor.",
            "Mark a position only when its score exceeds every available adjacent score, then count the marks.",
        )


def minor_order_cases():
    fixtures = (
        ((("P", 3), ("C", 4), ("P", 5), ("C", 3)), 3),
        ((("K", 4), ("C", 3), ("P", 3), ("K", 3)), 2),
        ((("C", 5), ("P", 4), ("K", 3), ("P", 5), ("K", 5)), 5),
    )
    for graphs, expected in fixtures:
        positions = []
        for i, (small, vertices) in enumerate(graphs):
            for j, (large, capacity) in enumerate(graphs[i + 1:], i + 1):
                if vertices > capacity:
                    continue
                if small == "P" or large == "K" or (large == "C" and (small == "C" or vertices == 3)):
                    positions.append((i + 1, j + 1))
        labels = ", ".join(f"{kind}{size}" for kind, size in graphs)
        yield Case(
            f"In the graph sequence ({labels}), Pn is the path, Cn the cycle, and Kn the complete graph on n vertices. "
            "How many pairs of positions i < j witness the minor ordering, with graph i obtainable from graph j by vertex deletion, edge deletion, or edge contraction?",
            f"The witnessing position pairs are {positions}. A path has no cycle minor, and a cycle contracts to a triangle but cannot give a larger clique.",
            len(positions), expected, "independent witness enumeration for graph-minor ordering",
            "Discard pairs where the earlier graph has more vertices.",
            "For the remaining pairs, use deletions and contractions to test whether the earlier shape is obtainable.",
        )


BUILDERS = {
    "graph_minors_wqo": minor_order_cases,
    "des_a_case_study_outcome": outcome_cases,
    "des_a_case_study_problem": problem_cases,
    "des_a_case_study_process": process_cases,
    "des_assumption_mapping": assumption_mapping_cases,
    "rice_theorem": rice_theorem_cases,
    "nia_motivation": nia_landscape_cases,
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
