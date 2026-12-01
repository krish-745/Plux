import json
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.founder_numeric2 import gen


def test_shape_spread_and_determinism():
    items = gen.generate(0)
    assert items == gen.generate(0)
    assert len(items) == len(gen.SKILLS) * 12
    assert not check_spread(items)
    assert all(not check_item(i) for i in items)
    assert {i["tests"][0]["skill"] for i in items} == set(gen.SKILLS)


def test_keys_match_the_recomputed_answer():
    for seed in range(3):
        for item, spec in gen.build(seed):
            key = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
            assert str(spec["answer"]) == key


def test_both_formats_present_per_skill():
    items = gen.generate(0)
    by_skill = {}
    for it in items:
        by_skill.setdefault(it["tests"][0]["skill"], set()).add(it["format"])
    for skill, fmts in by_skill.items():
        assert fmts == {"mcq", "numeric"}, f"{skill} missing format: {fmts}"


def test_kano_table_matches_rule_classifier():
    for f in gen.KANO_RESP:
        for d in gen.KANO_RESP:
            assert gen.KANO_TABLE[(f, d)] == gen._kano_rule(f, d)


def test_written_bytes_are_the_bank():
    p = Path(__file__).parents[2] / "out" / "founder_numeric2.jsonl"
    if p.exists():
        assert [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] == \
            [json.loads(json.dumps(i)) for i in gen.generate(0)]
