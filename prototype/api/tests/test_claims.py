"""The prerequisite-claim check (claims.py): direction, unread sentences, the stop list, and that it is off by default.
Pure code: no database, no model."""

from __future__ import annotations

import pytest

from prototype.api import claims
from prototype.api.claims import Claims

SKILLS = [
    {"id": "recursion", "name": "Recursion and call stacks", "aliases": ["recursive functions"]},
    {"id": "dp", "name": "Dynamic programming", "aliases": ["dp"]},
    {"id": "memo", "name": "Memoisation", "aliases": []},
    {"id": "sorting", "name": "Sorting algorithms", "aliases": []},
    {"id": "graphs", "name": "Graph traversal", "aliases": []},
]
REQ = {("dp", "recursion"), ("dp", "memo")}  # dp requires recursion and memoisation


@pytest.fixture()
def c():
    return Claims(SKILLS, REQ)


@pytest.mark.parametrize("s", [
    "Dynamic programming requires Recursion and call stacks.",
    "Dynamic programming needs memoisation first.",
    "Recursion and call stacks comes before dynamic programming.",
    "Do memoisation before you start dynamic programming.",
    "Dynamic programming is built on memoisation.",  # stemmed/extra wording
    "Memoisation is a prerequisite for dynamic programming.",
    "Dynamic programming depends on recursive functions.",  # an alias
    "Getting memoisation first makes dynamic programming much easier.",  # O7 review: was a known hole
    "Memoisation is needed for dynamic programming.",  # "is needed for" decides over the "need" inside it
    "Dynamic programming builds on Recursion and call.",  # a name cut short still names its skill
])
def test_true_claims_pass(c, s):
    assert c.check(s).status == "support", s


@pytest.mark.parametrize("s", [
    "Recursion and call stacks requires dynamic programming.",  # the wrong way round
    "Dynamic programming needs sorting algorithms.",  # no such edge
    "Graph traversal comes before dynamic programming.",
    "Sorting algorithms is a prerequisite for memoisation.",
    "Getting dynamic programming first makes memoisation much easier.",  # O7 wording, the wrong way round
    "Dynamic programming is needed for memoisation.",
    "Recursion and call requires dynamic programming.",  # cut-short name, wrong way round
])
def test_false_claims_blocked(c, s):
    assert c.check(s).status == "block", s


@pytest.mark.parametrize("s", [
    "Today let's practise dynamic programming.",  # one skill
    "Dynamic programming and memoisation are both in your syllabus.",  # two skills, no connector
    "Memoisation makes dynamic programming click.",  # a paraphrase the list can't read: still a known hole
    "Hello, how are you?",
])
def test_unreadable_sentences_pass_as_unchecked(c, s):
    assert c.check(s).status == "unchecked", s


def test_stop_list_and_ambiguous_names_are_not_claims():
    c = Claims(SKILLS + [{"id": "g2", "name": "Graph", "aliases": []}], REQ)
    assert c.check("Dynamic programming needs a graph.").status == "unchecked"  # "graph" is on the stop list
    amb = Claims([{"id": f"s{i}", "name": "Hashing basics", "aliases": ["hashing"]} for i in range(3)] + SKILLS, REQ)
    assert amb.check("Dynamic programming needs hashing.").status == "unchecked"  # one name for three skills


def test_each_neighbouring_pair_is_judged():
    s = "Dynamic programming needs memoisation, and sorting algorithms needs graph traversal."
    assert Claims(SKILLS, REQ).check(s).status == "block"  # the second claim has no edge


def test_on_by_default_off_with_zero_and_silent_without_a_graph(monkeypatch):
    monkeypatch.delenv("CLAIM_CHECK", raising=False)
    assert claims.enabled()
    monkeypatch.setenv("CLAIM_CHECK", "")
    assert claims.enabled()
    for off in ("0", "false", "no", "OFF"):
        monkeypatch.setenv("CLAIM_CHECK", off)
        assert not claims.enabled()
        assert claims.bad("Recursion and call stacks requires dynamic programming.") == []
    monkeypatch.setenv("CLAIM_CHECK", "1")
    monkeypatch.setattr(claims, "load", lambda: (_ for _ in ()).throw(RuntimeError("no db")))
    claims.reset()
    assert claims.bad("Recursion and call stacks requires dynamic programming.") == []  # never breaks a turn
    claims.reset()


def test_on_it_names_the_reason(monkeypatch):
    monkeypatch.setenv("CLAIM_CHECK", "1")
    monkeypatch.setattr(claims, "load", lambda: Claims(SKILLS, REQ))
    claims.reset()
    assert claims.bad("Recursion and call stacks requires dynamic programming.")
    assert claims.bad("Dynamic programming requires recursive functions.") == []
    claims.reset()


def test_seed_graph_meets_the_bar():
    from evals.claims.run import BAR_RECALL, BAR_WRONG_BLOCK, run

    out = run()
    assert out["recall"] >= BAR_RECALL and out["wrong_block"] <= BAR_WRONG_BLOCK, out
