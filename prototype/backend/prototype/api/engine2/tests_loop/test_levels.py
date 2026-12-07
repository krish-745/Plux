"""R-024: levels as a pure function. Rules: 04e section 5 and I-507's proposal. No database, no network."""

from __future__ import annotations

from prototype.api.engine2.levels import Bank, Pass, band_of, compute, goal_asks

BANK = Bank(easy=3, medium=3, hard=3)


def p(q, band="easy", modality="practice", hints=0, ok=True, w=1.0):
    return Pass(question_id=q, band=band, modality=modality, hints=hints, correct=ok, weight=w)


def test_two_easy_passes_show_beginner_and_offer_a_harder_item():
    r = compute([p("q1"), p("q2")], proven=False, bank=BANK)
    assert r["level"] == "beginner"
    assert r["offer"]["band"] == "medium"


def test_one_pass_or_one_question_twice_is_not_beginner():
    assert compute([p("q1")], proven=False, bank=BANK)["level"] == "none"
    assert compute([p("q1"), p("q1")], proven=False, bank=BANK)["level"] == "none"


def test_hints_are_allowed_for_beginner_but_a_zero_weight_or_wrong_answer_is_not_a_pass():
    assert compute([p("q1", hints=2), p("q2", hints=1)], False, BANK)["level"] == "beginner"
    assert compute([p("q1"), p("q2", w=0.0)], False, BANK)["level"] == "none"
    assert compute([p("q1"), p("q2", ok=False)], False, BANK)["level"] == "none"


def test_intermediate_is_exactly_the_proof_rule():
    assert compute([], proven=True, bank=BANK)["level"] == "intermediate"  # the proof rule alone decides
    assert compute([p("q1"), p("q2"), p("q3")], proven=False, bank=BANK)["level"] == "beginner"  # passes never make it


def test_advanced_needs_two_hard_passes_one_timed_or_mixed():
    assert compute([p("h1", "hard"), p("h2", "hard")], True, BANK)["level"] == "intermediate"
    for modality in ("timed", "mock", "mixed"):
        r = compute([p("h1", "hard", modality), p("h2", "hard")], True, BANK)
        assert r["level"] == "advanced", modality


def test_a_hard_item_plus_a_timed_easy_item_is_not_advanced():
    # "Advanced only after a hard item and a timed or mock item": two hard passes, and one of them timed or mixed
    assert compute([p("h1", "hard"), p("e1", "easy", "mock")], True, BANK)["level"] == "intermediate"
    assert compute([p("h1", "hard", "mock")], True, BANK)["level"] == "intermediate"  # one hard pass is not two


def test_advanced_never_without_intermediate():
    assert compute([p("h1", "hard", "timed"), p("h2", "hard")], False, BANK)["level"] != "advanced"


def test_a_level_the_bank_cannot_back_says_not_checkable_never_the_level():
    thin = Bank(easy=3, medium=3, hard=1)
    r = compute([p("h1", "hard", "timed")], True, thin)
    assert r["level"] == "intermediate"
    assert r["levels"]["advanced"]["status"] == "not_checkable_yet"
    assert compute([], False, Bank(easy=1, medium=0, hard=0))["levels"]["beginner"]["status"] == "not_checkable_yet"


def test_untested_parts_are_marked():
    r = compute([], False, BANK)
    assert "bands 4-7 / 8-11 / 12-16" in r["untested"] and "advanced rule" in r["untested"]


def test_bands_cut_at_7_and_11():
    assert [band_of(x) for x in (4, 7, 8, 11, 12, 16)] == ["easy", "easy", "medium", "medium", "hard", "hard"]


def test_the_goal_asks_for_a_level_from_the_needs_weight():
    assert goal_asks(1.0) == {"level": "advanced", "line": "Goal asks for Advanced"}
    assert goal_asks(0.7)["level"] == "intermediate" and goal_asks(0.4)["level"] == "beginner"
    assert goal_asks(0.2) == {"level": "read_only", "line": "Read only: no test yet"}


def test_a_card_shows_its_level_and_what_the_goal_asks():
    r = compute([p("q1"), p("q2")], False, BANK, goal_weight=1.0)
    assert r["goal_asks"]["line"] == "Goal asks for Advanced" and r["level"] == "beginner"
    assert r["gap"] is True  # the goal asks for more than the student has
