"""Numeric quick checks for three AI and systems concepts in bank v41 chunk 32."""
from bank.common import PARTS, write_items


FAMILY = "quick_v41_c32"

WEIGHT_CASES = [
    {
        "weights": [2, -1, 3], "inputs": [4, 2, 1], "bias": 2, "places": None,
        "label": "A linear unit computes y = b + sum(w_i x_i).",
    },
    {
        "weights": [-2, 3, 1], "inputs": [3, 2, 5], "bias": -1, "places": None,
        "label": "A linear unit computes y = b + sum(w_i x_i).",
    },
    {
        "weights": [1, -2, 4], "inputs": [3, 2, 1], "bias": 1, "places": 1,
        "label": "A linear unit computes y = b + sum(w_i x_i). Report the result rounded to 1 decimal place.",
    },
]

MEMORY_CASES = [
    [("write", "A", 5), ("write", "B", 2), ("read", "A", None), ("write", "A", 3)],
    [("write", "X", 4), ("write", "Y", 7), ("write", "X", 1), ("read", "Y", None), ("write", "Z", 6)],
    [("write", "P", 8), ("read", "P", None), ("write", "Q", 2), ("write", "P", 5), ("write", "Q", 4)],
]

SHOT_CASES = [
    [("cat", "animal"), ("dog", "animal")],
    [],
    [("red", "warm"), ("blue", "cool"), ("green", "middle"), ("gold", "warm")],
]


def _weight_case(index, spec):
    products = [w * x for w, x in zip(spec["weights"], spec["inputs"], strict=True)]
    result = spec["bias"] + sum(products)
    # Independent check: add each product by repeated unit increments.
    enumerated = spec["bias"]
    for product in products:
        direction = 1 if product >= 0 else -1
        for _ in range(abs(product)):
            enumerated += direction
    places = spec["places"]
    answer = f"{result:.{places}f}" if places is not None else str(result)
    tolerance = 0 if places is None else 0.5 * 10 ** (-places)
    question = (
        f"Weights & Biases: {spec['label']} The weights are {spec['weights']}, "
        f"the inputs are {spec['inputs']}, and the bias is {spec['bias']}. "
        "What is y?"
    )
    if places is not None:
        question += " The requested precision sets the answer tolerance; the half-step boundary is accepted."
    solution = (
        f"Multiply corresponding entries: {spec['weights']} · {spec['inputs']} = {products}. "
        f"Add the bias: {spec['bias']} + ({' + '.join(map(str, products))}) = {result}. "
        f"Rounded as requested, y = {answer}. The independent repeated-addition check also gives {enumerated}."
    )
    return {
        "id": f"g_{FAMILY}_x_weights_and_biases_{index:02d}",
        "family": FAMILY,
        "skill": "x_weights_and_biases",
        "question_text": question,
        "answer": answer,
        "answer_value": float(answer),
        "format": "numeric",
        "tolerance": tolerance,
        "source_kind": "generated",
        "needs_figure": False,
        "checked_by": "weighted sum compared with repeated-addition enumeration",
        "key_receipt": {"method": "repeated-addition enumeration", "value": str(enumerated)},
        "solution": solution,
        "hint": {
            "nudge": "Pair each weight with the input in the same position; the bias is added once.",
            "step": f"Compute the three products {products}, add them, then add the bias {spec['bias']}.",
        },
        "tests": [{"skill": "x_weights_and_biases", "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
        "difficulty_raw": 6,
        "_independent": enumerated,
        "_places": places,
    }


def _write_through_case(index, operations):
    memory = {}
    writes_to_memory = 0
    for op, address, value in operations:
        if op == "write":
            memory[address] = value
            writes_to_memory += 1
        else:
            _ = memory.get(address)
    result = sum(memory.values())
    # Independent check: find each address's last write, then sum those final values.
    addresses = {address for op, address, _ in operations if op == "write"}
    last_values = {}
    for address in addresses:
        for op, written_address, value in reversed(operations):
            if op == "write" and written_address == address:
                last_values[address] = value
                break
    checked = sum(last_values.values())
    ops_text = ", ".join(
        f"{op}({address}{'' if value is None else ', ' + str(value)})"
        for op, address, value in operations
    )
    result_line = " + ".join(f"{address}:{value}" for address, value in sorted(last_values.items()))
    return {
        "id": f"g_{FAMILY}_x_write_through_{index:02d}",
        "family": FAMILY,
        "skill": "x_write_through",
        "question_text": (
            "Write-through cache: every write updates backing memory immediately; reads do not change it. "
            f"Starting with empty backing memory, apply operations in order: {ops_text}. "
            "What is the sum of the final values stored at all written addresses?"
        ),
        "answer": str(result),
        "answer_value": float(result),
        "format": "numeric",
        "tolerance": 0,
        "source_kind": "generated",
        "needs_figure": False,
        "checked_by": "sequential write-through simulation compared with last-write enumeration",
        "key_receipt": {"method": "last-write enumeration", "value": str(checked)},
        "solution": (
            f"Each write immediately replaces that address's backing-memory value; reads leave it unchanged. "
            f"The final values are {result_line}, so their sum is {result}. "
            f"Sequential simulation records {writes_to_memory} backing-memory writes and agrees."
        ),
        "hint": {
            "nudge": "Track one current value per address. A read changes no stored value.",
            "step": "For each address, keep its most recent write; then add those final values.",
        },
        "tests": [{"skill": "x_write_through", "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
        "difficulty_raw": 6,
        "_independent": checked,
        "_places": None,
    }


def _shot_case(index, examples):
    shots = len(examples)
    # Independent check: count the explicitly labeled demonstrations by enumeration.
    checked = sum(1 for position, (input_value, label) in enumerate(examples) if label is not None)
    rendered = "; ".join(f"{input_value} → {label}" for input_value, label in examples) or "(no labeled demonstrations)"
    return {
        "id": f"g_{FAMILY}_x_zero_few_shot_{index:02d}",
        "family": FAMILY,
        "skill": "x_zero_few_shot",
        "question_text": (
            "Zero/few-shot prompting: a shot is one labeled input-output demonstration before the query; "
            "the query itself is not a shot. The prompt contains these demonstrations: "
            f"{rendered}. How many shots does it contain?"
        ),
        "answer": str(shots),
        "answer_value": float(shots),
        "format": "numeric",
        "tolerance": 0,
        "source_kind": "generated",
        "needs_figure": False,
        "checked_by": "demonstration list length compared with labeled-example enumeration",
        "key_receipt": {"method": "labeled-example enumeration", "value": str(checked)},
        "solution": (
            f"Count the labeled input-output examples before the query: {len(examples)} examples, "
            f"so this is a {('zero-shot' if shots == 0 else 'few-shot')} prompt with {shots} shots."
        ),
        "hint": {
            "nudge": "A shot is a labeled example before the query; do not count the query.",
            "step": "Count each displayed input-output pair once, including none when the list is empty.",
        },
        "tests": [{"skill": "x_zero_few_shot", "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
        "difficulty_raw": 6,
        "_independent": checked,
        "_places": None,
    }


def generate():
    items = [
        *(_weight_case(i, spec) for i, spec in enumerate(WEIGHT_CASES, 1)),
        *(_write_through_case(i, operations) for i, operations in enumerate(MEMORY_CASES, 1)),
        *(_shot_case(i, examples) for i, examples in enumerate(SHOT_CASES, 1)),
    ]
    for item in items:
        if float(item["answer"]) != item["_independent"]:
            raise ValueError(f"{item['id']}: key disagrees with independent check")
        del item["_independent"]
        del item["_places"]
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
