import json
import math
import random
import re
from fractions import Fraction as F
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.cs_numeric import generate as g


def _lines(rows):
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                   for r in sorted(rows, key=lambda r: r["id"])).encode("utf-8")


def test_all_items_pass_check_and_spread():
    items = g.generate(0)
    assert len(items) == len(g.SKILLS) * 9
    assert [i for it in items for i in check_item(it)] == []
    assert check_spread(items) == []
    assert len({it["question_text"] for it in items}) == len(items)


def test_keys_agree_with_second_method_on_sample():
    # Re-solve 20 items with a separate call path and compare with the stored keys.
    items = g.generate(0)
    picked = random.Random(7).sample(items, 20)
    for it in picked:
        skill = it["tests"][0]["skill"]
        raw = it["id"][len("g_cs_numeric_"):]
        idx = int(raw) - 1
        level, variant = (idx % 100) // 10, idx % 10
        p = g.problem(skill, level, variant, 0)
        assert p is not None and F(p["value"]) == F(p["check"])
        if it["format"] == "numeric":
            assert F(it["answer"]) == F(p["value"])
        else:
            key = it["options"]["ABCD".index(it["answer"])]
            assert F(key) == F(p["value"])


def test_deterministic_and_published_output_matches():
    items = g.generate(0)
    assert _lines(items) == _lines(g.generate(0))
    assert _lines(items) == Path("bank/out/cs_numeric.jsonl").read_bytes()


def test_mcq_options_distinct_and_reasons_match():
    for it in g.generate(0):
        if it["format"] == "mcq":
            assert len(set(it["options"])) == 4
            key = "ABCD".index(it["answer"])
            assert [bool(r) for r in it["distractor_reasons"]] == [i != key for i in range(4)]


def test_difficulty_bands_follow_level():
    from bank.common import band
    for it in g.generate(0):
        assert 4 <= it["difficulty_raw"] <= 16
        assert sum(it["difficulty_parts"].values()) == it["difficulty_raw"]
    counts = {b: 0 for b in ("easy", "medium", "hard")}
    for it in g.generate(0):
        counts[band(it["difficulty_raw"])] += 1
    assert all(counts[b] > 0 for b in counts)


def test_known_values_by_hand():
    p = g.problem("backpropagation", 0, 0, 0)
    assert F(p["value"]) == F(p["check"])
    assert g.fmt(F(14, 7)) == "2" and g.fmt(F(-3, 9)) == "-1/3"


def test_no_stem_repeats_a_sentence():
    for it in g.generate(0):
        sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", it["question_text"]) if s.strip()]
        assert len(sentences) == len(set(sentences)), it["id"]


def test_answer_form_stated_once():
    for it in g.generate(0):
        assert it["question_text"].count("Give an exact fraction") <= 1, it["id"]
