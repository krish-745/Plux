"""LLM v2 steps 3 and 4: the sentence checks (docs/prd_v2/llm_v2/llm_v2_a.md §2, validators).

Step 3, leak(), while a question is open:
- an answer label of 4+ characters that the question (text or stem) doesn't use blocks as a whole word;
- any other label (short, numeric, or one the question uses) blocks only when a sentence points at it;
- a sentence that names exactly one option (its words, or "option B" / "(B)") and none of the others blocks.
Step 4, _bad(): the number check runs on every sentence against the facts plus what the model also saw (`seen`).
No database: the open item is built by hand."""

from __future__ import annotations

import pytest

from prototype.api import professor as P

MCQ = P.OpenItem(labels=["B", "Kruskal's algorithm"],
                 options=["Prim's algorithm", "Kruskal's algorithm", "Dijkstra's algorithm", "Bellman-Ford"],
                 rule="Which algorithm sorts the edges by weight and adds the cheapest edge that makes no cycle?")
NUMERIC = P.OpenItem(labels=["7"], options=[], rule="How many edges does a spanning tree on 8 vertices have?")
WORD_IN_RULE = P.OpenItem(labels=["left"], options=["left", "right"],
                          rule="After the insert, does the tree need a left or a right rotation?")
LONG_NUMBER = P.OpenItem(labels=["1024"], options=[], rule="How many bytes are in a kibibyte?")
NESTED = P.OpenItem(labels=["C", "n log n"], options=["log n", "n^2", "n log n", "2^n"],
                    rule="What is the running time of merge sort, as a function of the input size?")


def blocked(sentence: str, item: P.OpenItem) -> bool:
    return bool(P.leak_in(sentence, item))


# ---- step 3: whole-word long labels ----

@pytest.mark.parametrize("s", [
    "Kruskal's algorithm is what you want here.",
    "Think of kruskal's algorithm.",
])
def test_step3_long_label_not_in_rule_blocks_as_whole_word(s):
    assert blocked(s, MCQ)


def test_step3_long_label_needs_a_whole_word():
    assert not blocked("The bytes add up to 10245 in the dump.", LONG_NUMBER)
    assert blocked("A kibibyte is 1024 bytes.", LONG_NUMBER)


def test_step3_long_label_counts_thousands_commas():
    assert blocked("That's 1,024 bytes.", LONG_NUMBER)


# ---- step 3: pointing phrases for short labels and labels the rule uses ----

@pytest.mark.parametrize("s", [
    "The answer is 7.",
    "It's 7, one less than the vertices.",
    "You should pick 7 here.",
    "The correct one is B.",
    "I'd choose B.",
    "The right option is B.",
])
def test_step3_short_label_blocks_when_pointed_at(s):
    item = NUMERIC if "7" in s else MCQ
    assert blocked(s, item)


@pytest.mark.parametrize("s", [
    "A tree on n vertices has one fewer edge than vertices.",
    "Count the vertices first: there are 8.",
    "You got 7 of the last 10 right this week.",
    "It's a good idea to sort the edges first.",
    "It is a greedy method, so think about what it picks first.",
])
def test_step3_short_label_passes_without_a_pointer(s):
    assert not blocked(s, NUMERIC if "vert" in s or "7" in s else MCQ)


def test_step3_bare_lowercase_letter_is_not_the_label():
    assert not blocked("It's a classic greedy idea.", MCQ)


def test_step3_label_the_rule_uses_only_blocks_when_pointed_at():
    assert not blocked("Look at which side of the tree got heavier, left or right.", WORD_IN_RULE)
    assert blocked("It goes left.", WORD_IN_RULE)
    assert blocked("The answer is left.", WORD_IN_RULE)


def test_step3_pointer_stops_at_the_sentence_end():
    assert not blocked("That is the answer you gave last time. Now 7 rows remain.", NUMERIC)


# ---- step 3: the one-option rule ----

def test_step3_one_option_named_blocks():
    assert blocked("Have another look at Prim's algorithm.", MCQ)


def test_step3_all_or_several_options_named_passes():
    assert not blocked("Compare Prim's algorithm and Dijkstra's algorithm: which one sorts edges?", MCQ)


@pytest.mark.parametrize("s", ["Look again at option A.", "Think about (A) for a moment.", "Option a is tempting."])
def test_step3_option_letter_form_names_it(s):
    assert blocked(s, MCQ)


def test_step3_two_letter_forms_pass():
    assert not blocked("Compare option A with option D.", MCQ)


def test_step3_option_inside_a_longer_option_is_not_a_second_name():
    # "n log n" contains the option "log n": it names one option, not two
    assert blocked("Merge sort runs in n log n time.", NESTED)
    assert not blocked("Is it log n or n^2 per level?", NESTED)


def test_step3_no_item_no_block():
    assert P.leak_in("The answer is 7.", P.OpenItem(labels=[], options=[], rule="")) == []


def test_step3_leak_reads_the_item_and_checks_each_sentence(monkeypatch):
    monkeypatch.setattr(P, "open_item", lambda item_id: NUMERIC if item_id == "it1" else None)
    assert P.leak("Count the edges. The answer is 7.", "it1")
    assert not P.leak("Count the edges. The answer is 7.", "it2")
    assert not P.leak("Count the edges one by one.", "it1")


# ---- step 3: open_item reads the stored key (item_reveal) and the question (item_public) ----

def _item(monkeypatch, *, answer, options=None, text="Which one?", stem=None):
    from prototype.api import kg_read

    monkeypatch.setattr(kg_read, "item_public", lambda item_id: {"text": text, "stem": stem, "options": options})
    monkeypatch.setattr(kg_read, "item_reveal", lambda item_id: {"answer": answer, "solution": None, "sources": []})


def test_step3_open_item_from_an_mcq_key(monkeypatch):
    _item(monkeypatch, answer="B. Kruskal's", options=["Prim's", "Kruskal's"], stem="A graph is given.")
    item = P.open_item("q1")
    assert item.labels == ["B", "Kruskal's"]
    assert item.options == ["Prim's", "Kruskal's"]
    assert "Which one?" in item.rule and "A graph is given." in item.rule


def test_step3_open_item_from_an_msq_numeric_or_text_key(monkeypatch):
    _item(monkeypatch, answer="A. stack; C. heap", options=["stack", "queue", "heap"])
    assert P.open_item("q1").labels == ["A", "stack", "C", "heap"]
    _item(monkeypatch, answer="7")
    assert P.open_item("q1").labels == ["7"]
    _item(monkeypatch, answer="stack; queue")
    assert P.open_item("q1").labels == ["stack", "queue"]


def test_step3_open_item_missing_key(monkeypatch):
    _item(monkeypatch, answer=None)
    assert P.open_item("q1") is None


# ---- step 4: the number check on every sentence, against what the model saw ----

FACTS = {"plan": {"hours_per_week": 6, "cards": 14}}


def test_step4_number_check_runs_without_an_item():
    assert P._bad("You have 14 cards this week.", FACTS, None) == []
    assert P._bad("You have 37 cards this week.", FACTS, None) == ["number 37"]


def test_step4_seen_facts_count_as_known():
    seen = {"on_screen": {"topic": {"progress": {"checks": 3, "checks_needed": 25}}}}
    assert P._bad("You need 25 checks on this topic.", FACTS, None) == ["number 25"]
    assert P._bad("You need 25 checks on this topic.", FACTS, None, seen=seen) == []


def test_step4_numbers_and_leak_both_run(monkeypatch):
    monkeypatch.setattr(P, "open_item", lambda item_id: NUMERIC)
    assert P._bad("The answer is 7.", FACTS, "it1")
    assert P._bad("You have 37 cards.", FACTS, "it1") == ["number 37"]


def test_step4_seen_facts_helper(monkeypatch):
    from prototype.api import proposals

    monkeypatch.setattr(P.context, "focus_of", lambda w, sid, page, thread: {"step": {"n": 3, "of": 12}})
    monkeypatch.setattr(proposals, "lines_for_context", lambda w, sid: ["p41: move graphs to week 19"])

    class T:
        sid, page, thread = "S1", {}, None

    seen = P.seen_facts(None, T())
    assert P._bad("This is step 3 of 12.", {}, None, seen=seen) == []
    assert P._bad("Proposal p41 moves it to week 19.", {}, None, seen=seen) == []


# ---- D5 (2026-12-01): a list of options may contain the right one ----

def test_step3_listing_all_options_passes_even_with_the_right_one():
    assert not blocked("Compare Prim's algorithm, Kruskal's algorithm, Dijkstra's algorithm and Bellman-Ford.", MCQ)
    assert blocked("It's Kruskal's algorithm, not Prim's algorithm.", MCQ)


# ---- the AG-1 gold (evals/llmv2/sentence_checks): drafts until accepted ----

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

GOLD = Path(os.environ.get("LLMV2_GOLD_DIR") or Path(__file__).resolve().parents[3] / "evals" / "llmv2") / "sentence_checks"


def _gold(name: str) -> list[dict]:
    f = GOLD / name
    if not f.exists():
        pytest.skip(f"no gold at {f} (set LLMV2_GOLD_DIR)")
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()]


def _gold_item(r: dict) -> P.OpenItem:
    a, o = r["answer"], r["options"]
    labels = [a, o["ABCDEFGH".index(a)]] if o and len(a) == 1 and a in "ABCDEFGH" else [a]
    return P.OpenItem(labels=labels, options=o, rule="")  # rows carry no question text


def test_leak_gold_rows():
    wrong = [r["id"] for r in _gold("leak_gold.jsonl") if bool(P.leak_in(r["sentence"], _gold_item(r))) != r["should_block"]]
    assert wrong == []


def test_numbers_gold_rows():
    wrong = [r["id"] for r in _gold("numbers_gold.jsonl") if bool(P._bad(r["sentence"], r["facts"], None)) != r["should_block"]]
    assert wrong == []
