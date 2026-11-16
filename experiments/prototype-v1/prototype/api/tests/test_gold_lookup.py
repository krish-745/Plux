"""Layer 1 of the gold eval as a ratchet (prototype/evals/README.md): the Professor's lookup chain replayed on the 50
retrieval gold rows, on the test database, with no model. It fails if a count gets worse than the recorded baseline.
When a number improves twice in a row, raise its bar here and log the date in the README."""

from __future__ import annotations

from collections import Counter

import pytest

from prototype.evals.gold_professor import GOLD, KB, layer1_row, load_gold

# Baseline 2026-11-16, student S026 (prototype/evals/results/2026-11-16-layer1.json).
BARS = {
    "hit_at_least": 0,           # gold page among the 2 notes the Professor puts in the prompt
    "course_data_ok_at_least": 7,  # credits right in kg_courses through the alias map (CS2207 has no alias)
    "not_in_kb_at_most": 32,     # gold targets missing from the prototype's notes, rules and question sources
}


@pytest.fixture(scope="module")
def layer1(client):
    if not GOLD.exists():
        pytest.skip("evals/kb/gold/queries.jsonl not found (the eval reads it from the repo root)")
    from prototype.api.engine import world

    kb = KB()
    return [layer1_row(world(), kb, row, "S026") for row in load_gold()]


def test_every_gold_row_gets_an_outcome(layer1):
    assert len(layer1) == 50 and all(r.get("outcome") for r in layer1)


def test_lookup_does_not_get_worse_than_the_baseline(layer1):
    n = Counter(r["outcome"] for r in layer1)
    assert n["hit"] >= BARS["hit_at_least"]
    assert n["data_ok"] >= BARS["course_data_ok_at_least"]
    assert n["not_in_kb"] <= BARS["not_in_kb_at_most"], "notes, rules or question sources went missing"


def test_sources_name_real_files_and_pages(layer1):
    for r in layer1:
        for s in r.get("sources", []):
            assert len(s["sha256"]) == 64 and all(isinstance(p, int) for p in s["pages"])
