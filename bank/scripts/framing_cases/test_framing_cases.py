import json
from collections import Counter
from pathlib import Path

import pytest

from bank.scripts.framing_cases.check import TAGS, load_cases, reference_answer, score, student_case

ROOT = Path(__file__).resolve().parents[3]
CASES = load_cases()
OPTION_IDS = ("a", "b", "c", "d")
GOAL_GRAPHS = {"goal_designer": "design", "goal_founder": "founder"}


def test_inventory():
    assert len(CASES) == len({case["id"] for case in CASES}) == 16
    assert len({case["title"] for case in CASES}) == 16
    assert Counter(tuple(case["goal_ids"]) for case in CASES) == {
        ("goal_designer",): 8,
        ("goal_founder",): 8,
    }


@pytest.fixture(scope="module")
def goal_skills():
    memberships = {}
    for goal_id, graph in GOAL_GRAPHS.items():
        path = ROOT / "kg" / graph / "goals.json"
        goal = next(row for row in json.loads(path.read_text()) if row["id"] == goal_id)
        memberships[goal_id] = {skill["skill"] for skill in goal["skills"]}
    return memberships


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_case_schema_and_keys(case, goal_skills):
    key = case["answer_key"]
    assert len(case["goal_ids"]) == 1
    skills = case["skill_ids"]
    assert skills and len(skills) == len(set(skills))
    assert set(skills) <= goal_skills[case["goal_ids"][0]]
    assert case["title"].strip() and case["situation"].strip()
    notes = case["notes"]
    assert len(notes) == len({note["id"] for note in notes}) == 12
    assert all(set(note) == {"id", "text"} for note in notes)
    assert len({note["text"].strip() for note in notes if note["text"].strip()}) == 12
    tags = key["tags"]
    assert set(tags) == {note["id"] for note in notes}
    assert Counter(tags.values()) == dict(zip(TAGS, (4, 3, 2, 3), strict=True))
    assert tags[key["contradiction_note_id"]] == "outlier"
    assert len(key["support_note_ids"]) == 4
    assert set(key["support_note_ids"]) == {note for note, tag in tags.items() if tag == "pain"}
    for slot in ("segment", "need"):
        choices = case[f"{slot}_options"]
        assert tuple(choices) == OPTION_IDS
        assert len({choice.strip() for choice in choices.values() if choice.strip()}) == 4
        assert key[slot] in choices
    prompt = student_case(case)
    assert "answer_key" not in prompt
    assert prompt["practice"]["scored"] is False


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_scoring(case):
    answer = reference_answer(case)
    assert score(case, answer) == dict.fromkeys(("tags", "segment", "problem_statement"), 1.0)
    assert score(case, {}) == dict.fromkeys(("tags", "segment", "problem_statement"), 0.0)
    assert score(case, None) == score(case, {})
    key = case["answer_key"]
    first_note = key["support_note_ids"][0]
    assert score(case, {"tags": {first_note: "pain"}})["tags"] == 1 / 12
    for option in case["segment_options"]:
        assert score(case, {"segment": option})["segment"] == float(option == key["segment"])

    def statement_score(**edits):
        statement = {**answer["problem_statement"], **edits}
        return score(case, {"problem_statement": statement})["problem_statement"]

    first, second, *_ = key["support_note_ids"]
    assert statement_score(note_ids=[first, second]) == 1
    for citations in ([first], [first, first], [first, "unknown"], [first, []], first):
        assert statement_score(note_ids=citations) == 0
    for note, tag in key["tags"].items():
        if tag != "pain":
            assert statement_score(note_ids=[first, note]) == 0
    for option in case["need_options"]:
        assert statement_score(need=option) == float(option == key["need"])
    wrong_user = next(option for option in case["segment_options"] if option != key["segment"])
    assert statement_score(user=wrong_user) == 0
    assert statement_score(need="Build a campus app") == 0
    assert score(case, {"practice_rewording": "A new phrasing"}) == score(case, {})


@pytest.mark.parametrize("slot", ("segment", "need"))
@pytest.mark.parametrize("goal_id", tuple(GOAL_GRAPHS))
def test_option_balance(slot, goal_id):
    cases = [case for case in CASES if goal_id in case["goal_ids"]]
    positions = Counter()
    longest = Counter()
    shortest = Counter()
    for case in cases:
        choices = case[f"{slot}_options"]
        correct = case["answer_key"][slot]
        positions[tuple(choices).index(correct)] += 1
        words = {option: text.split() for option, text in choices.items()}
        for unit, lengths in (
            ("words", {option: len(parts) for option, parts in words.items()}),
            ("characters", {option: len(" ".join(parts)) for option, parts in words.items()}),
        ):
            longest[unit] += lengths[correct] == max(lengths.values())
            shortest[unit] += lengths[correct] == min(lengths.values())
    assert [positions[index] for index in range(4)] == [2, 2, 2, 2]
    for unit in ("words", "characters"):
        assert 0.15 <= longest[unit] / len(cases) <= 0.40, (slot, goal_id, unit, longest)
        assert shortest[unit] / len(cases) <= 0.40, (slot, goal_id, unit, shortest)
