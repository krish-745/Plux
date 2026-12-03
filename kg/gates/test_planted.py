"""R-266: the gate bars on a planted-fault fixture (PRD v2 04f §4, research/02b §5.3-5.4).

- G3 or G4 catch all 20 wrong keys: 10 past-paper keys that two blind solves had confirmed are changed (G3 must call
  each a dispute), and 10 generated keys are changed in a copy of bank/out (G4 must flag each).
- G1 flags 10 of 10 questions that need a figure they do not have.
- G6 flags 10 of 10 near-copies (one number or word changed) by its Jaccard rule alone. Reworded copies are not in
  this bar: G6_REPORT.md shows cosine at 768 cannot separate them, so they wait for a judge.
- G5 (ambiguity, 8 of 10) is not built: it needs a judge call, so its bar is not tested here.
Faults are planted on real bank items, picked deterministically, so the fixture follows the bank as it grows.
"""
import json
import random
import re
import sys
from fractions import Fraction
from pathlib import Path

from g1_shape import check as g1
from g6_dupes import JACCARD, jaccard
from keygates import g3_verdict, g4_wrong, stored

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _wrong(fmt, key, rng):
    if fmt == "numeric":
        v = float(Fraction(str(key)))
        return str(round(v * rng.choice((1.5, 2, 3)) + rng.choice((1, 7)), 4))
    letters = set(re.sub(r"[^A-D]", "", str(key).upper()))
    return rng.choice(sorted(set("ABCD") - letters))


def test_g3_and_g4_catch_twenty_wrong_keys():
    rng = random.Random(266)
    caught = 0
    # G3: the solvers' (confirmed) answers stay; the stored key is changed
    agreed = json.loads((ROOT / "kg" / "cs" / "keys.json").read_text(encoding="utf-8"))
    fmt = {q["id"]: q["format"] for q in json.loads((ROOT / "seed_data" / "kg" / "cs" / "kg_questions.json").read_text(encoding="utf-8"))}
    picks = rng.sample(sorted(k for k in agreed if fmt.get(k) in ("mcq", "numeric")), 10)
    for qid in picks:
        right = agreed[qid]["answer"]
        assert g3_verdict(fmt[qid], right, right, right) == "pass"
        caught += g3_verdict(fmt[qid], _wrong(fmt[qid], right, rng), right, right) == "against key"
    # G4: a copy of a family's stored items with 10 keys changed, against the family's recomputed items
    from keygates import family_items
    for fam in ("cs_numeric", "gate_numeric3"):
        items = stored(fam)
        computed = family_items(fam)
        assert g4_wrong(items, computed) == []
        bad = rng.sample(range(len(items)), 5)
        for i in bad:
            items[i] = dict(items[i], answer=_wrong(items[i]["format"], items[i]["answer"], rng))
        caught += len(set(g4_wrong(items, computed)) & {items[i]["id"] for i in bad})
    assert caught == 20


MISSING_FIGURE = [
    "In the figure, find the current through the 4 ohm resistor.",
    "For the circuit below, what is the Thevenin resistance seen from terminals a-b?",
    "Using the diagram, find the reaction at support B.",
    "From the graph below, estimate the slope of the line at x = 2.",
    "Refer to Fig. 3 and compute the moment about point O.",
    "The truss shown below carries a 10 kN load. Find the force in member CD.",
    "In the given figure, how many spanning trees does the graph have?",
    "As shown in the figure, a block slides down the incline. Find its acceleration.",
    "Read the figure and give the output of the logic circuit for inputs 1, 0.",
    "The state diagram describes a DFA. How many states are reachable from q0?",
]


def test_g1_flags_ten_missing_figures():
    flagged = 0
    for i, text in enumerate(MISSING_FIGURE):
        q = {"id": f"planted_fig_{i}", "kind": "question", "format": "numeric", "question_text": text}
        flagged += "needs_figure" in g1(q, {"answer": "4"})
    assert flagged == 10


def test_g6_flags_ten_near_copies():
    rng = random.Random(2266)
    qs = json.loads((ROOT / "seed_data" / "kg" / "cs" / "kg_questions.json").read_text(encoding="utf-8"))
    pool = sorted((q["id"], q["question_text"]) for q in qs
                  if q["kind"] == "question" and q["source"] != "generated" and 20 <= len(re.findall(r"\w+", q["question_text"])) <= 120)
    caught = 0
    for _, text in rng.sample(pool, 10):
        nums = re.findall(r"\b\d+\b", text)
        if nums:  # the same question with one number changed
            n = rng.choice(nums)
            copy = re.sub(rf"\b{n}\b", str(int(n) + 3), text, count=1)
        else:  # or one word dropped and the punctuation changed
            words = text.split()
            del words[rng.randrange(len(words))]
            copy = " ".join(words).replace(",", ";")
        assert copy != text
        caught += jaccard(text, copy) >= JACCARD
    assert caught == 10
