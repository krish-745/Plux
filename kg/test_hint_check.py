"""T048: a planted-fault fixture of 10 leaking hints, all caught; and no stored hint leaks its key."""
import json

from hint_check import ROOT, leaks, sources, stored

# t4d adds hints to this family; drop the entry when they land
PENDING = ("g_cs_automata_",)

OPTS = ["a binary heap", "a hash table", "a linked list", "a red-black tree"]

# (format, answer, options, leaking hint)
PLANTED = [
    ("mcq", "B", OPTS, "Think about why a hash table fits here."),
    ("mcq", "D", OPTS, "Only A Red-Black Tree stays balanced."),
    ("mcq", "A", OPTS, "The answer is A, so check why."),
    ("mcq", "C", OPTS, "Rule out the rest and keep option C."),
    ("mcq", "B", OPTS, "Look closely at choice (B)."),
    ("msq", "A,D", OPTS, "Start from a binary heap."),
    ("msq", "{A,C}", OPTS, "Check option A against the invariant."),
    ("numeric", "42", None, "You should reach 42 after summing."),
    ("numeric", "3.75", None, "The mean works out to 3.75."),
    ("numeric", "-12", None, "Substituting gives -12 directly."),
]


def test_ten_planted_leaks_are_caught():
    assert [p for p in PLANTED if not leaks(*p)] == []


def test_clean_hints_pass():
    assert leaks("mcq", "B", OPTS, "Which structure gives constant-time lookup on average?") == []
    assert leaks("numeric", "42", None, "Sum the 420 rows, then divide by 0.42.") == []
    assert leaks("mcq", None, OPTS, "A hash table is one candidate.") == []


def test_no_stored_hint_leaks():
    found = [(qid, rung, why) for qid, fmt, ans, opts, h in stored() for rung in ("nudge", "step")
             for why in leaks(fmt, ans, opts, h[rung])]
    assert found == []


def test_every_question_has_a_hint():
    ids = [q["id"] for f in (ROOT / "seed_data" / "kg").glob("*/kg_questions.json")
           for q in json.loads(f.read_text(encoding="utf-8")) if q["kind"] == "question"]
    ids += [json.loads(line)["id"] for f in (ROOT / "bank" / "out").glob("*.jsonl")
            for line in f.read_text(encoding="utf-8").splitlines()]
    have = sources()
    assert sorted({i for i in ids if i not in have and not i.startswith(PENDING)}) == []
