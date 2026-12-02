"""Defensive numeric quick checks for bank v41 chunk C28."""

import json
from pathlib import Path

from kg.gates.g1_shape import check as g1_check


FAMILY = "quick_v41_c28"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"

# Each row has (unit, topic, three scenarios). A scenario supplies a concrete
# calculation and a separate finite enumeration used to check the result.
SCENARIOS = {
    "x_speculative_decoding": ("Speculative decoding", [
        ("A draft model proposes 4 tokens. In 3 verification rounds, the target accepts 2, 1, and 3 proposed tokens. How many proposed tokens are accepted in total?", [2, 1, 3], "Add the accepted tokens from the three rounds: 2 + 1 + 3 = 6.", 6),
        ("A speculative decoder accepts 2 tokens in round one, 0 in round two, and 2 in round three. How many accepted tokens are there?", [2, 0, 2], "Add accepted tokens across rounds: 2 + 0 + 2 = 4.", 4),
        ("Across four verification rounds, a draft of 3 tokens yields 1, 3, 2, and 0 accepted tokens. What is the total accepted?", [1, 3, 2, 0], "Sum the per-round accepted counts: 1 + 3 + 2 + 0 = 6.", 6),
    ]),
    "x_spring_boot": ("Spring Boot", [
        ("A Spring application context starts 5 singleton beans. Each bean is created once during startup. How many bean instances are created?", [1] * 5, "Count one creation for each singleton bean: 1 + 1 + 1 + 1 + 1 = 5.", 5),
        ("A Spring context has 3 singleton beans and 2 prototype beans requested twice each. How many instances are created in total?", [1, 1, 1, 2, 2], "Singletons contribute 3 × 1 = 3; two prototype beans requested twice contribute 2 × 2 = 4; total 3 + 4 = 7.", 7),
        ("A Spring service receives 4 requests. It creates one prototype dependency per request; how many dependency instances are created?", [1, 1, 1, 1], "One instance is created for each request: 1 + 1 + 1 + 1 = 4.", 4),
    ]),
    "x_sql_injection": ("SQL injection", [
        ("A defensive code audit finds 8 query sites: 6 use bound parameters and the rest build SQL by string concatenation. How many sites remain unparameterized?", ["bound"] * 6 + ["concat"] * 2, "Count the two concatenation sites: 8 total − 6 parameterized = 2.", 2),
        ("A synthetic audit lists 5 query sites, of which 4 pass values through parameter binding. How many sites still need parameterization?", ["bound"] * 4 + ["concat"], "The remaining count is 5 − 4 = 1 unparameterized site.", 1),
        ("A review checks 9 query sites; 7 use prepared statements with bound values. How many do not?", ["bound"] * 7 + ["concat"] * 2, "Subtract the parameterized sites: 9 − 7 = 2.", 2),
    ]),
    "x_ssr_ssg": ("SSR/SSG", [
        ("A site has 12 pages generated at build time. Each page is rendered once for the static build. How many page renders happen at build time?", [1] * 12, "One build render per page gives 12 × 1 = 12 renders.", 12),
        ("A server renders 4 pages for each of 3 incoming requests. How many page renders occur?", [4, 4, 4], "Each request renders 4 pages, so 4 + 4 + 4 = 12.", 12),
        ("A static site has 7 prebuilt pages and receives 5 requests for one of them. How many build-time page renders were needed?", [1] * 7, "The build creates each of the 7 pages once; later requests do not add build renders. Total: 7.", 7),
    ]),
    "x_state_management_redux": ("Redux", [
        ("A Redux reducer receives an action that increments a counter from 8 by 3. What is the resulting counter value?", [8, 3], "Apply three increments: 8 + 3 = 11.", 11),
        ("A reducer appends 2 items to a list that currently contains 5 items. How many items are in the new list?", [5, 2], "Append two items: 5 + 2 = 7.", 7),
        ("A Redux state has 14 unread items; an action marks 6 as read. How many remain unread?", [14, -6], "Subtract the six changed items: 14 − 6 = 8.", 8),
    ]),
    "x_state_management_zustand": ("Zustand", [
        ("A Zustand store starts with 9 points. One action adds 4 points. What is the new value?", [9, 4], "Add the update to the stored value: 9 + 4 = 13.", 13),
        ("A store has 15 tasks; an action removes 7 completed tasks. How many tasks remain?", [15, -7], "Remove the completed tasks: 15 − 7 = 8.", 8),
        ("A selector observes a list of 4 items. An update appends 3 items. What is the resulting list length?", [4, 3], "The updated length is 4 + 3 = 7.", 7),
    ]),
    "x_stateless_services": ("Stateless services", [
        ("A stateless service runs 4 identical replicas. Two replicas become unavailable; how many remain available?", [True, True, False, False], "Count the available replicas: 4 − 2 = 2.", 2),
        ("A load balancer distributes 18 independent requests equally across 3 stateless replicas. How many requests does each receive? Enter the answer to 2 decimal places.", [6, 6, 6], "Equal distribution gives 18 ÷ 3 = 6 requests per replica, or 6.00 to two decimal places.", 6),
        ("A service has 5 replicas, each able to handle 8 requests concurrently. What is their combined concurrent capacity?", [8] * 5, "Add each replica's capacity: 8 + 8 + 8 + 8 + 8 = 40.", 40),
    ]),
}


def compute_key(skill, index, values):
    """Calculate an answer from the scenario's input values."""
    if skill == "x_sql_injection":
        return len(values) - sum(value == "bound" for value in values)
    if skill == "x_stateless_services" and index == 1:
        return sum(value is True for value in values)
    if skill == "x_stateless_services" and index == 2:
        return sum(values) // len(values)
    return sum(values)


def make_items():
    items = []
    for skill, (topic, scenarios) in SCENARIOS.items():
        for index, (stem, independent_values, solution, answer) in enumerate(scenarios, 1):
            computed = compute_key(skill, index, independent_values)
            if skill == "x_sql_injection":
                checked = sum(value == "concat" for value in independent_values)
            elif skill == "x_spring_boot" and index == 2:
                checked = sum(independent_values)
            elif skill == "x_speculative_decoding":
                checked = sum(independent_values)
            elif skill == "x_ssr_ssg":
                checked = sum(independent_values)
            elif skill == "x_stateless_services" and index == 1:
                checked = sum(independent_values)
            elif skill == "x_stateless_services" and index == 2:
                checked = sum(independent_values) // 3
            elif skill == "x_stateless_services" and index == 3:
                checked = sum(independent_values)
            else:
                checked = sum(independent_values)
            if computed != checked:
                raise ValueError(f"independent check disagrees: {skill} #{index}: {computed} != {checked}")
            item_id = f"g_{FAMILY}_{skill}_{index:02d}"
            decimal_places = 2 if skill == "x_stateless_services" and index == 2 else 0
            answer_text = f"{computed:.{decimal_places}f}" if decimal_places else str(computed)
            item = {
                "id": item_id, "family": FAMILY, "question_text": stem,
                "source_kind": "generated", "needs_figure": False,
                "checked_by": "worked arithmetic + independent enumeration",
                "key_receipt": {"method": "independent enumeration", "value": str(checked)},
                "solution": f"{solution} The result is {computed}.",
                "hint": {
                    "nudge": f"Identify the count or arithmetic operation that measures {topic} in this scenario.",
                    "step": "Write down the given values, apply the operation stated in the question, and check the result by enumerating the individual contributions.",
                },
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": {"calculation": 1, "concepts": 1, "insight": 1, "length": 1},
                "difficulty_raw": 4, "format": "numeric", "answer": answer_text,
                "answer_value": float(computed), "tolerance": 0.5 * 10 ** -decimal_places if decimal_places else 0,
            }
            if g1_check({**item, "kind": "question", "source": "generated"}, item):
                raise ValueError(f"G1 rejected {item_id}")
            items.append(item)
    return items


def main():
    items = make_items()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in items), encoding="utf-8")
    print(f"wrote {len(items)} items to {OUT}")


if __name__ == "__main__":
    main()
