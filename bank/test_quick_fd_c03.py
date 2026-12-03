import json
from collections import Counter, defaultdict
from pathlib import Path

from bank.common import check_item, item_graph
from bank.families.quick_fd_c03.gen import FAMILY, generate


EXPECTED = {
    "fnd_collecting_feedback", "fnd_follow_ups",
    "fnd_open_ended_questions", "fnd_the_mom_test",
}


def test_medium_and_hard_bands_cover_each_founder_leaf():
    items = generate(0)
    counts = Counter((item["tests"][0]["skill"], item["difficulty_raw"]) for item in items)
    assert counts == {(skill, raw): 3 for skill in EXPECTED for raw in (8, 12)}
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)


def test_shape_graph_receipts_hints_and_exact_numeric_keys():
    for item in generate(seed=0):
        assert not check_item(item)
        skill = item["tests"][0]["skill"]
        assert skill in EXPECTED
        assert item_graph(item) == "founder"
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["key_receipt"]["method"].startswith("independent:")
        if skill == "fnd_collecting_feedback":
            assert item["format"] == "numeric"
            assert float(item["answer"]) == item["answer_value"]
            assert item["tolerance"] == 0
        else:
            assert item["format"] == "mcq"
            assert len(item["options"]) == len(set(item["options"])) == 4
            assert item["answer"] in "ABCD"
            assert len(item["distractor_reasons"]) == 4
            assert item["distractor_reasons"]["ABCD".index(item["answer"])] == ""
        assert item["difficulty_raw"] == sum(item["difficulty_parts"].values())
        assert item["difficulty_parts"] == (
            {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
            if item["difficulty_raw"] == 8 else
            {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        )
        assert set(item["hint"]) == {"nudge", "step"}


def test_mcq_key_positions_and_keyed_option_lengths_are_balanced():
    by_skill = defaultdict(list)
    for item in generate(seed=0):
        if item["format"] == "mcq":
            by_skill[item["tests"][0]["skill"]].append(item)
    assert set(by_skill) == EXPECTED - {"fnd_collecting_feedback"}
    for items in by_skill.values():
        assert len(items) == 6
        positions = Counter("ABCD".index(item["answer"]) for item in items)
        assert max(positions.get(i, 0) for i in range(4)) - min(positions.get(i, 0) for i in range(4)) <= 1
        for length in (lambda text: len(text.split()), len):
            shortest = longest = 0
            for item in items:
                values = [length(option) for option in item["options"]]
                key_length = length(item["options"]["ABCD".index(item["answer"])])
                shortest += key_length == min(values)
                longest += key_length == max(values)
            assert shortest / len(items) <= 0.25
            assert longest / len(items) <= 0.25


def test_generated_rows_match_stored_rows_and_byte_deterministically():
    first = generate(seed=0)
    second = generate(0)
    assert first == second
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    raw = output.read_bytes()
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
    expected = sorted(first, key=lambda item: item["id"])
    assert rows == expected
    assert raw == b"".join((json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
                           for item in expected)


def test_representative_hand_calculations():
    items = generate(seed=0)
    answers = {item["id"]: item["answer"] for item in items}
    # Two themes recur across two cohorts; in the hard row only onboarding and handoff qualify.
    assert answers["g_quick_fd_c03_fnd_collecting_feedback_hard_01"] == "2"
    assert answers["g_quick_fd_c03_fnd_follow_ups_hard_03"] == "D"
    assert answers["g_quick_fd_c03_fnd_open_ended_questions_hard_03"] == "A"
    assert answers["g_quick_fd_c03_fnd_the_mom_test_hard_05"] == "A"
