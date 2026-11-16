"""Layer 1 of the gold eval as a ratchet: the lookup replayed on the 50 gold rows, read only, no model. It fails if a count
gets worse than the baseline of 17 Nov (4.1 graphs). Raise a bar when a number improves twice in a row.

    PYTHONPATH=. python -m pytest evals/professor_gold -q      (needs the compose db on localhost:5433)
"""

from __future__ import annotations

import os
from collections import Counter

import pytest

from evals.professor_gold import gold_professor as G

BARS = {
    "hit_at_least": 0,             # gold page among the 2 notes the Professor puts in the prompt
    "course_data_ok_at_least": 7,  # credits right in kg_courses through the alias map
    "not_in_kb_at_most": 32,       # gold targets missing from the notes, rules and question sources
}


@pytest.fixture(scope="module")
def layer1():
    if not G.GOLD.exists():
        pytest.skip("evals/kb/gold/queries.jsonl not found")
    G._setup_layer1()
    try:
        kb = G.KB()
        w = G._ReadOnlyWorld()
    except Exception as e:  # noqa: BLE001 - no database or no graph files: not a lookup regression
        pytest.skip(f"database or graph files not available: {type(e).__name__}")
    return [G.layer1_row(w, kb, row, "S026") for row in G.load_gold()]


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


def test_layer1_never_writes():
    assert "default_transaction_read_only=on" in os.environ.get("PGOPTIONS", "")
