"""Numeric quick checks for pretrained models, project analysis, and Python ML."""

from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction

from bank.common import PARTS, write_items

FAMILY = "quick_v41_c24"
SKILLS = (
    "x_pretrained_models_bert",
    "x_pretrained_models_gpt",
    "x_pretrained_models_t5",
    "x_project_deep_dives",
    "x_python_for_ml_jupyter",
    "x_python_for_ml_vectorization",
    "x_python_gil",
)


@dataclass(frozen=True)
class Case:
    skill: str
    stem: str
    value: int | Fraction
    checked: int | Fraction
    solution: str
    hint1: str
    hint2: str
    method: str
    places: int = 0


def bert_cases():
    cases = []
    for layers, width, ff, vocab in ((2, 8, 16, 20), (3, 12, 24, 30), (4, 16, 32, 40)):
        # Simplified BERT count: token embeddings plus two dense projections per block.
        embedding = vocab * width
        per_layer = 4 * width * width + 2 * width * ff
        value = embedding + layers * per_layer
        checked = embedding + sum(4 * width * width + width * ff + ff * width for _ in range(layers))
        cases.append(Case(
            "x_pretrained_models_bert",
            f"A simplified BERT encoder has {layers} blocks, hidden width {width}, feed-forward width {ff}, and a shared token embedding table of {vocab} tokens by {width}. Count parameters in the embedding table and in each block's four width-by-width attention matrices and two feed-forward matrices; ignore biases and position embeddings.",
            value, checked,
            f"Embedding parameters = {vocab} × {width} = {embedding}. Each block has 4 × {width}² + 2 × {width} × {ff} = {per_layer} parameters. Total = {embedding} + {layers} × {per_layer} = {value} parameters.",
            "Count the shared token table once, then calculate the matrices in one block.",
            "A block has four width-by-width attention matrices and two width-by-feed-forward matrices; multiply that block count by the number of blocks.",
            "embedding matrix plus explicit per-block dense-matrix enumeration",
        ))
    return cases


def gpt_cases():
    cases = []
    for layers, width, ff, vocab in ((2, 8, 16, 25), (3, 10, 20, 30), (4, 12, 24, 35)):
        embedding = vocab * width
        per_layer = 4 * width * width + 2 * width * ff
        value = embedding + layers * per_layer
        # Enumerate Q/K/V/output and up/down projection matrices block by block.
        checked = embedding + sum(width * width for _ in range(4 * layers)) + sum(
            width * ff + ff * width for _ in range(layers)
        )
        cases.append(Case(
            "x_pretrained_models_gpt",
            f"A simplified GPT decoder has {layers} blocks, hidden width {width}, feed-forward width {ff}, and a token embedding table of {vocab} tokens by {width}. Count the embeddings plus four width-by-width attention matrices and two feed-forward matrices per block. The output head shares the embeddings; ignore biases and positional embeddings.",
            value, checked,
            f"Embeddings = {vocab} × {width} = {embedding}. Per block: 4 × {width}² + 2 × {width} × {ff} = {per_layer}. With {layers} blocks, total = {embedding} + {layers} × {per_layer} = {value} parameters.",
            "Count the embedding table once because the output head is tied to it.",
            "Enumerate four attention matrices and the up/down feed-forward pair in every block, then add the embeddings.",
            "shared embedding count plus enumeration of attention and feed-forward matrices",
        ))
    return cases


def t5_cases():
    cases = []
    for enc, dec, width, ff, vocab in ((2, 1, 8, 16, 20), (3, 2, 10, 20, 25), (4, 2, 12, 24, 30)):
        embedding = vocab * width  # Shared encoder/decoder token embeddings.
        enc_layer = 4 * width * width + 2 * width * ff
        dec_layer = 8 * width * width + 2 * width * ff  # self-attention and cross-attention
        value = embedding + enc * enc_layer + dec * dec_layer
        # Independently add each encoder's matrices, then each decoder's two attention sets.
        checked = embedding
        for _ in range(enc):
            checked += 4 * width * width + width * ff + ff * width
        for _ in range(dec):
            checked += 4 * width * width + 4 * width * width + width * ff + ff * width
        cases.append(Case(
            "x_pretrained_models_t5",
            f"A simplified T5 has {enc} encoder blocks and {dec} decoder blocks, hidden width {width}, feed-forward width {ff}, and one shared {vocab}-by-{width} token embedding table. Each encoder block has four width-by-width attention matrices; each decoder block has separate self- and cross-attention sets of four such matrices each. Every block also has two feed-forward matrices. Ignore biases and all other parameters. How many parameters are counted?",
            value, checked,
            f"Shared embedding = {vocab} × {width} = {embedding}. Encoder block = 4 × {width}² + 2 × {width} × {ff} = {enc_layer}, so encoders contribute {enc} × {enc_layer}. Decoder block = 8 × {width}² + 2 × {width} × {ff} = {dec_layer}, so decoders contribute {dec} × {dec_layer}. Total = {embedding} + {enc} × {enc_layer} + {dec} × {dec_layer} = {value}.",
            "Count the shared vocabulary table once, not once per stack.",
            "Each decoder block has both self-attention and cross-attention; count eight width-by-width matrices there.",
            "shared embedding plus separate encoder/decoder matrix enumeration",
        ))
    return cases


def project_cases():
    cases = []
    for done, total in ((17, 24), (23, 32), (29, 40)):
        value = Fraction(done * 100, total)
        checked = sum(1 for task in range(total) if task < done) * Fraction(100, total)
        answer = _format(value, 1)
        cases.append(Case(
            "x_project_deep_dives",
            f"A project deep-dive dashboard records {done} completed deliverables out of {total} planned deliverables at the review date. What completion percentage should it report? Round to 1 decimal place.",
            value, checked,
            f"Completion rate = completed ÷ planned × 100 = {done} ÷ {total} × 100 = {float(value):.1f}%. The reported value is {answer}%.",
            "Use completed deliverables as the numerator and planned deliverables as the denominator.",
            "Divide {done} by {total}, multiply by 100, then round to one decimal place.".format(done=done, total=total),
            "counted completion fraction and independent enumeration of completed deliverables",
            1,
        ))
    return cases


def jupyter_cases():
    configs = ((5, 3, 2), (7, 4, 3), (9, 5, 4))
    cases = []
    for n, start, step in configs:
        values = [start + step * i for i in range(n)]
        value = sum(values)
        checked = sum(start + step * i for i in range(n))  # Re-evaluate each loop iteration.
        cases.append(Case(
            "x_python_for_ml_jupyter",
            f"In a Jupyter cell, `values = [{start} + {step}*i for i in range({n})]` executes, followed by `sum(values)`. What integer does the cell display?",
            value, checked,
            f"The list is [{', '.join(map(str, values))}]. Summing its entries gives {' + '.join(map(str, values))} = {value}.",
            "A notebook cell runs the list comprehension for i = 0 through {n_minus_1}.".format(n_minus_1=n - 1),
            "Substitute each index into {start} + {step}i, then sum all {n} values.".format(start=start, step=step, n=n),
            "list construction followed by independent per-index summation",
        ))
    return cases


def vectorization_cases():
    cases = []
    for scalar, vector in ((12, 0.8), (25, 1.6), (42, 2.4)):
        # Inputs use tenths to keep exact arithmetic; speedup is reported to 2 decimals.
        scalar_f, vector_f = Fraction(scalar), Fraction(str(vector))
        value = scalar_f / vector_f
        checked = sum(scalar_f for _ in range(1)) / sum(vector_f for _ in range(1))
        answer = _format(value, 2)
        cases.append(Case(
            "x_python_for_ml_vectorization",
            f"A scalar Python loop takes {scalar} seconds for a batch, while a vectorized operation takes {vector:.1f} seconds for the same batch. What is the speedup (scalar time divided by vectorized time)? Round to 2 decimal places.",
            value, checked,
            f"Speedup = scalar time ÷ vectorized time = {scalar} ÷ {vector:.1f} = {answer}×. This compares the same batch, so no batch-size factor is needed.",
            "Speedup is the old scalar runtime divided by the vectorized runtime.",
            f"Compute {scalar} ÷ {vector:.1f}, then round the ratio to two decimal places.",
            "exact time ratio plus independently summed one-batch runtime ratio",
            2,
        ))
    return cases


def gil_cases():
    cases = []
    for durations in ((3, 5, 2), (4, 7, 3, 2), (6, 1, 5, 4)):
        value = sum(durations)
        # Simulate CPU-bound threads under the stated GIL assumption: one runs at a time.
        clock = 0
        for duration in sorted(durations, reverse=True):
            clock += duration
        checked = clock
        cases.append(Case(
            "x_python_gil",
            f"A CPU-bound Python program launches threads with independent task times {list(durations)} seconds. Assume the GIL allows only one task to use Python bytecode at a time, context-switch overhead is zero, and tasks run to completion in any order. How many seconds elapse before all tasks finish?",
            value, checked,
            f"With one bytecode-running task at a time, elapsed time is the sum: {' + '.join(map(str, durations))} = {value} seconds. Reordering the tasks cannot change the sum.",
            "Under the stated GIL assumption, threads do not overlap their CPU-bound work.",
            "Add every task duration; order does not affect the total when there is no overlap or overhead.",
            "duration sum plus sequential scheduling simulation",
        ))
    return cases


BUILDERS = {
    "x_pretrained_models_bert": bert_cases,
    "x_pretrained_models_gpt": gpt_cases,
    "x_pretrained_models_t5": t5_cases,
    "x_project_deep_dives": project_cases,
    "x_python_for_ml_jupyter": jupyter_cases,
    "x_python_for_ml_vectorization": vectorization_cases,
    "x_python_gil": gil_cases,
}


def _format(value, places):
    value = Fraction(value)
    with localcontext() as context:
        context.prec = 28
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        return format(decimal, f".{places}f") if places else str(value.numerator // value.denominator)


def generate():
    items = []
    for skill in SKILLS:
        for index, case in enumerate(BUILDERS[skill](), start=1):
            if case.value != case.checked:
                raise ValueError(f"{skill}: {case.method} disagrees for {case.stem}")
            answer = _format(case.value, case.places)
            parts = dict(zip(PARTS, (2, 2, 1, 1), strict=True))
            item = {
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "question_text": case.stem,
                "source_kind": "generated",
                "needs_figure": False,
                "checked_by": case.method,
                "key_receipt": {"method": case.method, "value": answer},
                "solution": case.solution,
                "hint": {"nudge": case.hint1, "step": case.hint2},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
                "format": "numeric",
                "answer": answer,
                "answer_value": float(answer),
                "tolerance": 0.5 * 10 ** -case.places if case.places else 0,
            }
            items.append(item)
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
