import json
import random
import re
from fractions import Fraction as F
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.me_numeric2 import generate as g


def _lines(rows):
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                   for r in sorted(rows, key=lambda r: r["id"])).encode("utf-8")


def test_all_items_pass_check_and_spread():
    items = g.generate(0)
    assert len(items) == len(g.SKILLS) * 9
    assert [i for it in items for i in check_item(it)] == []
    assert check_spread(items) == []
    assert len({it["question_text"] for it in items}) == len(items)


def test_no_stem_repeats_a_sentence():
    for it in g.generate(0):
        sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", it["question_text"]) if s.strip()]
        assert len(sentences) == len(set(sentences)), it["id"]


def test_answer_form_stated_once():
    for it in g.generate(0):
        text = it["question_text"]
        assert text.count("Give an exact fraction") + text.count("Give a decimal") <= 1, it["id"]


def test_keys_agree_with_second_method_on_sample():
    items = g.generate(0)
    for it in random.Random(7).sample(items, 20):
        idx = int(it["id"].rsplit("_", 1)[1]) - 1
        skill, level, variant = g.SKILLS[idx // 100], (idx % 100) // 10, idx % 10
        p = None
        for k in range(50):  # redraws after a repeated stem use seed + 1000 k
            cand = g.problem(skill, level, variant, 1000 * k)
            if cand is not None and it["question_text"].startswith(cand["stem"]):
                p = cand
                break
        assert p is not None and g.tofrac(p["value"]) == g.tofrac(p["check"])
        if it["format"] == "numeric":
            assert F(it["answer"]) == g.tofrac(p["value"])
        else:
            assert F(it["options"]["ABCD".index(it["answer"])]) == g.tofrac(p["value"])


def test_deterministic_and_published_output_matches():
    items = g.generate(0)
    assert _lines(items) == _lines(g.generate(0))
    assert _lines(items) == Path("bank/out/me_numeric2.jsonl").read_bytes()


def test_mcq_options_distinct_and_reasons_match():
    for it in g.generate(0):
        if it["format"] == "mcq":
            assert len(set(it["options"])) == 4
            key = "ABCD".index(it["answer"])
            assert [bool(r) for r in it["distractor_reasons"]] == [i != key for i in range(4)]


def test_difficulty_sums_and_bands():
    from bank.common import band
    counts = {b: 0 for b in ("easy", "medium", "hard")}
    for it in g.generate(0):
        assert sum(it["difficulty_parts"].values()) == it["difficulty_raw"]
        counts[band(it["difficulty_raw"])] += 1
    assert all(counts[b] > 0 for b in counts)


def test_rounding_instruction_stated_once():
    for it in g.generate(0):
        text = it["question_text"]
        assert text.count("decimal place") <= 1, it["id"]
        assert text.count("rounded to") <= 1, it["id"]
        assert text.count("Give a") <= 1, it["id"]
