"""Copy for the i502 review rules (docs/drafts/engine-copy.md): a review that doesn't hold says so, without guilt."""

from __future__ import annotations

import re

from prototype.api import reasons, strength


def _snap(proven: bool, checks: int = 5) -> dict:
    return {"checks": checks, "checks_needed": 3, "distinct_passes": 2, "passes_needed": 2, "proven": proven,
            "last_missed": not proven}


def test_a_review_that_does_not_hold_says_back_in_practising():
    m = strength.moved("t", _snap(True), _snap(False))
    assert m["words"] == strength.COPY["back_to_practising"]
    assert strength.moved("t", _snap(False, 1), _snap(False, 2))["words"].startswith("2 of 3 checks")


def test_the_new_lines_carry_no_guilt_words():
    lines = [strength.COPY[k] for k in ("faded_note", "proven", "back_to_practising")]
    lines += list(reasons.BLOCK_WHY["REVIEW"]) if hasattr(reasons, "BLOCK_WHY") else []
    for line in lines:
        for w in strength.GUILT_WORDS:
            assert not re.search(r"\b" + re.escape(w) + r"\b", line.lower()), (w, line)
