"""Check shipped Software exercises, worked notes and hint hygiene."""

import json
from collections import Counter
from pathlib import Path

import yaml

from bank.common import OUT, check_item, check_spread
from bank.families.priority_software.gen import FAMILY, SKILLS, generate
from kg.gates.g1_shape import check
from kg.hint_check import leaks


def test_packaged_exercises_match_deterministic_generation():
    items = generate()
    packaged = [json.loads(line) for line in (OUT / f"{FAMILY}.jsonl").read_text(encoding="utf-8").splitlines()]
    assert packaged == sorted(items, key=lambda exercise: exercise["id"])
    assert generate() == items
    assert Counter(question["tests"][0]["skill"] for question in items) == dict.fromkeys(SKILLS, 6)
    assert len({question["question_text"] for question in items}) == len(items)
    assert not check_spread(items)
    for question in items:
        assert not check_item(question)
        assert not check({**question, "kind": "question", "stem_id": None}, question)
        for hint in question["hint"].values():
            assert not leaks(question["format"], question["answer"], question.get("options"), hint)


def test_each_skill_has_a_worked_note_in_its_seed_course():
    root = Path(__file__).resolve().parents[3]
    seed_skills = json.loads((root / "seed_data/kg/cs/kg_skills.json").read_text(encoding="utf-8"))
    courses = {skill["id"]: skill["course_id"] for skill in seed_skills}
    covered = Counter()
    for path in (root / "bank/notes/priority_software").glob("*.md"):
        _, front, body = path.read_text(encoding="utf-8").split("---\n", 2)
        meta = yaml.safe_load(front)
        assert "## Worked example" in body
        for coverage in meta["covers"]:
            skill = coverage["skill"]
            assert meta["course_code"] == courses[skill]
            covered[skill] += 1
    assert covered == dict.fromkeys(SKILLS, 1)
