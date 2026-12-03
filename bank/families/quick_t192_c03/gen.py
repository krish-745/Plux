"""Build deterministic quick checks for T192 chunk 03."""

from collections import Counter

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_t192_c03"


def system_prompt_cases():
    examples = (
        ("numbered lines", 2, 5,
         (("1. oak", "2. pine"), ("1. oak", "2. pine", "3. elm"), ("1. ash", "2. oak"), ("alpha", "beta")), (1, 3)),
        ("comma-separated values", 3, 2,
         (("red", "blue", "green"), ("red", "blue"), ("a", "b", "c", "d"), ("black", "white", "gray")), (1, 4)),
        ("JSON objects", 1, 2,
         (({"k": 1},), ({"k": 1}, {"m": 2}), (), ({"z": 0},)), (1, 4)),
    )
    for output_type, required, user_count, outputs, expected_positions in examples:
        def complies(output):
            if output_type == "numbered lines":
                return len(output) == required and all(
                    line.startswith(f"{index}. ") for index, line in enumerate(output, 1)
                )
            if output_type == "comma-separated values":
                return len(output) == required and all(output)
            return len(output) == required and all(isinstance(value, dict) for value in output)

        accepted = sum(complies(output) for output in outputs)
        yield Case(
            f"A formatting task has System: produce exactly {required} {output_type}; "
            f"User: produce exactly {user_count} {output_type}. Candidate outputs, encoded as ordered sequences, "
            f"are {outputs}. Following system priority and its format requirement, how many candidates comply?",
            f"The system requirement takes priority. Candidates at positions {expected_positions} match its count and format.",
            accepted, len(expected_positions), "structured candidate requirement comparison",
            "Use the system instruction to decide which requirement applies.",
            "Compare each candidate with the active system count and format constraint.",
        )


def matplotlib_cases():
    examples = ((2, 3, 4), (3, 2, 5), (2, 4, 6))
    for rows, columns, flat_index in examples:
        row, column = divmod(flat_index, columns)
        row_by_enumeration = [r for r in range(rows) for _ in range(columns)][flat_index]
        yield Case(
            f"In Matplotlib, `fig, axes = plt.subplots({rows}, {columns})` creates a row-major axes grid. "
            f"For `axes.ravel()[{flat_index}]`, what is the zero-based row index of that subplot?",
            f"The flattened position is {flat_index}; dividing by {columns} columns places it in row {row}.",
            row, row_by_enumeration, "row-major subplot index arithmetic",
            "Flattened axes are ordered left to right, then top to bottom.",
            f"Divide the flattened index {flat_index} by the number of columns {columns}; take the quotient.",
        )


def plotly_cases():
    fixtures = (
        (("red", True), ("red", False), ("blue", True), ("blue", False), ("green", False)),
        (("north", True), ("south", False), ("north", False), ("west", False)),
        (("a", True), ("a", True), ("b", True), ("c", True), ("c", False), ("b", False)),
    )
    for traces in fixtures:
        visible = [group for group, showlegend in traces if showlegend]
        entries = len(visible)
        yield Case(
            f"A Plotly graph_objects configuration has traces with (legendgroup, showlegend) settings {traces}. "
            "Each trace with `showlegend=True` gets a legend entry; sharing a legendgroup does not merge entries. "
            "How many legend entries are displayed?",
            f"Count the traces whose `showlegend` flag is true: {entries}.",
            entries, sum(flag for _, flag in traces), "visible-trace legend enumeration",
            "A legend group links traces for group interactions, while `showlegend` controls each entry.",
            "Count the true flags in the supplied settings; entries are per trace.",
        )


def seaborn_cases():
    datasets = (
        (("cat", "dog", "cat", "dog", "cat"), 2),
        (("A", "B", "B", "D", "A", "C", "D"), 4),
        (("low", "mid", "high", "mid", "low", "high", "high", "mid"), 3),
    )
    for labels, _ in datasets:
        groups = set(labels)
        yield Case(
            f"A Seaborn `sns.scatterplot(data=df, x='x', y='y', hue='kind', legend='full')` call receives rows whose "
            f"nonmissing `kind` values, in order, are {labels}. How many hue-category entries appear?",
            f"The hue categories are {sorted(groups)}; the legend has one category entry for each, for {len(groups)} entries.",
            len(groups), len(Counter(labels)), "distinct-hue-category set count",
            "Seaborn maps each distinct hue category to a visual group.",
            "Count the distinct nonmissing values in the `kind` column.",
        )


BUILDERS = {
    "x_system_prompts": system_prompt_cases,
    "x_visualization_matplotlib": matplotlib_cases,
    "x_visualization_plotly": plotly_cases,
    "x_visualization_seaborn": seaborn_cases,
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
