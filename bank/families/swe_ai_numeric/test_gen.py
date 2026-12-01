import json
import random
import re
from fractions import Fraction as F
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.swe_ai_numeric import generate as g

OUT = Path("bank/out/swe_ai_numeric.jsonl")


def _lines(rows):
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                   for r in sorted(rows, key=lambda r: r["id"])).encode("utf-8")


def _problem_for(it):
    """Re-derive the problem behind a stored item, redrawing with the same seed steps the generator uses."""
    idx = int(it["id"].rsplit("_", 1)[1]) - 1
    skill, level, variant = g.SKILLS[idx // 100], (idx % 100) // 10, idx % 10
    for k in range(50):
        cand = g.problem(skill, level, variant, 1000 * k)
        if cand is not None and it["question_text"].startswith(cand["stem"]):
            return cand
    return None


def test_all_items_pass_check_and_spread():
    items = g.generate(0)
    assert len(items) == len(g.SKILLS) * 9
    assert [m for it in items for m in check_item(it)] == []
    assert check_spread(items) == []
    assert len({it["question_text"] for it in items}) == len(items)


def test_no_stem_repeats_a_sentence():
    for it in g.generate(0):
        body = re.sub(r"```.*?```", " ", it["question_text"], flags=re.S)
        lines = [ln for ln in body.split("\n") if ln.strip() and not ln.lstrip().startswith("|")]  # table rows repeat data
        sentences = [s.strip() for ln in lines for s in re.split(r"(?<=[.?!])\s+", ln) if s.strip()]
        assert len(sentences) == len(set(sentences)), it["id"]


def test_answer_form_stated_once():
    for it in g.generate(0):
        if it["format"] != "numeric":
            continue
        text = it["question_text"]
        forms =["Give an exact integer", "Give a decimal", "Give an exact fraction"]
        assert sum(text.count(f) for f in forms) == 1, it["id"]
        assert text.count("rounded to") <= 1, it["id"]


def test_count_queries_ask_for_value_not_rows():
    for it in g.generate(0):
        text = it["question_text"]
        if "COUNT(" in text:
            assert "What value does this query return?" in text, it["id"]
            assert "How many rows" not in text, it["id"]


def test_solutions_are_short():
    for it in g.generate(0):
        sentences = [s for s in re.split(r"(?<=[.?!])\s+", it["solution"].strip()) if s]
        assert 1 <= len(sentences) <= 5, it["id"]


def test_keys_agree_with_second_method_on_sample():
    items = g.generate(0)
    for it in random.Random(7).sample(items, 20):
        p = _problem_for(it)
        assert p is not None, it["id"]
        assert g.tofrac(p["value"]) == g.tofrac(p["check"]), it["id"]
        if it["format"] == "numeric":
            assert F(it["answer"]) == g.tofrac(p["value"]), it["id"]
        else:
            key_text = it["options"]["ABCD".index(it["answer"])]
            if it["tests"][0]["skill"] == "x_big_o":
                m = re.fullmatch(r"O\(n(?:\^(\d+))?\)", key_text)
                assert m is not None and int(m.group(1) or 1) == p["value"], it["id"]
            else:
                assert F(key_text) == g.tofrac(p["value"]), it["id"]


def test_deterministic_and_published_output_matches():
    items = g.generate(0)
    assert _lines(items) == _lines(g.generate(0))
    assert _lines(items) == OUT.read_bytes()


def test_mcq_options_distinct_and_reasons_match():
    for it in g.generate(0):
        if it["format"] == "mcq":
            assert len(set(it["options"])) == 4, it["id"]
            key = "ABCD".index(it["answer"])
            assert [bool(r) for r in it["distractor_reasons"]] == [i != key for i in range(4)], it["id"]


def test_difficulty_sums_and_bands():
    from bank.common import band
    counts = {b: 0 for b in ("easy", "medium", "hard")}
    for it in g.generate(0):
        assert sum(it["difficulty_parts"].values()) == it["difficulty_raw"], it["id"]
        counts[band(it["difficulty_raw"])] += 1
    assert all(counts[b] > 0 for b in counts)
