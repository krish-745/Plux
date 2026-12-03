"""Change-card text in plain words: no engine terms or bare reason codes on a student's screen (S1 rule)."""

from __future__ import annotations

import re

from prototype.api import explain


def test_the_belief_line_and_reason_codes_become_words(client):
    t = explain.humanize("Plan v59 -> v60: estimate 0.80 -> 0.78 (90% range 0.60-0.96), mastery probability 1.00. "
                         "Resized: X (BRIDGE_VERIFY). Then BRIDGE_VERIFY and REMEDIATE:graph_search.")
    assert "how well you know it moved from about 80% to 78% (likely between 60% and 96%)" in t
    assert not re.search(r"mastery probability|estimate \d|BRIDGE_VERIFY|REMEDIATE", t), t


def test_served_change_cards_carry_no_engine_words(client):
    client.post("/api/admin/reset")
    for q in ("strong", "weak", "mixed"):
        client.post("/api/sim/S028/week", json={"quality": q})
    texts = [c.get("text") or "" for c in client.get("/api/students/S028/history").json()]
    bad = [t for t in texts if re.search(r"\b[A-Z]{3,}(?:_[A-Z0-9]+)+\b|mastery probability", t)]
    assert texts and not bad, bad[:2]


def test_engine_counts_and_trigger_reasons_read_as_words(client):
    t = explain.humanize("Plan v1 -> v2 (of your latest answers): 1 new results. Also 3 new results. "
                         "goal needs a level the evidence makes unlikely.")
    assert "1 new answer." in t and "3 new answers" in t and "results" not in t
    assert "evidence makes unlikely" not in t
