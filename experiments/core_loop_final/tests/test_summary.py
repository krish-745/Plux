"""Behaviour summary: pure checks on hand-made rows, then end to end on the in-memory loop."""

from datetime import datetime, timedelta

import pytest

from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.store import MemoryStore
from experiments.core_loop_final.summary import behaviour_summary
from experiments.core_loop_final.tests.test_loop import T0, bank, prove

NOW = T0 + timedelta(days=2)


def row(skill, minutes, mode="practice", first=True, hints=0, revealed=False, active_ms=20000, **kw):
    return dict(skill_id=skill, at=T0 + timedelta(minutes=minutes), mode=mode, first_correct=first,
                final_correct=True, hints=hints, revealed=revealed, active_ms=active_ms, **kw)


def view(skill, status="practising", lapses=0, stuck=False, proven_at=None):
    return {"skill_id": skill, "status": status, "lapses": lapses, "stuck": stuck, "proven_at": proven_at}


def test_totals_count_answers_modes_hints_guesses_and_time():
    rows = [row("a", 0), row("a", 1, first=False, hints=2), row("b", 60 * 24, mode="review", revealed=True),
            row("b", 60 * 24 + 5, first=None, rapid_guess=True, active_ms=None)]
    t = behaviour_summary(rows, [view("a"), view("b")], NOW)["totals"]
    assert t["answers"] == 4 and t["practice_answers"] == 3
    assert t["first_try_right_share"] == pytest.approx(2 / 3, abs=1e-3)  # the None row is not graded
    assert t["hint_share"] == 0.5 and t["rapid_guess_share"] == 0.25
    assert t["active_minutes"] == 1.0 and t["days_active"] == 2
    assert t["days_since_last_answer"] == 0  # last answer is 23h55m before NOW


def test_no_rows_gives_empty_totals_and_no_pace():
    out = behaviour_summary([], [], NOW)
    assert out["totals"]["answers"] == 0 and out["totals"]["first_try_right_share"] is None
    assert out["per_skill"] == [] and out["repeatedly_missed"] == []
    assert out["pace"] == {"questions_to_prove": None, "minutes_to_prove": None, "n_proven": 0}


def test_repeatedly_missed_reasons_worst_first():
    rows = [row("a", m, first=(m % 2 == 0)) for m in range(6)]  # 3 misses in the last 6
    rows += [row("a", 10 + m, first=False) for m in range(2)]  # now last 6 has 4 misses
    rows += [row("b", 30), row("c", 40)]
    views = [view("a"), view("b", lapses=1, status="practising"), view("c", stuck=True), view("d")]
    out = behaviour_summary(rows, views, NOW)
    assert [m["skill_id"] for m in out["repeatedly_missed"]] == ["a", "b", "c"]
    assert out["repeatedly_missed"][0]["reason"] == "missed 4 of the last 6"
    assert out["repeatedly_missed"][1]["reason"] == "forgot after proving it once"
    assert out["repeatedly_missed"][2]["reason"] == "stuck: no progress in the last 4"
    per = {p["skill_id"]: p for p in out["per_skill"]}
    assert per["a"]["attempts"] == 8 and per["a"]["minutes"] == round(8 * 20 / 60, 1)
    assert per["d"]["attempts"] == 0 and per["d"]["status"] == "practising"


def test_pace_counts_learning_answers_up_to_proof_only():
    proven_at = T0 + timedelta(minutes=2)
    rows = [row("s", 0), row("s", 1), row("s", 2, mode="confirm"), row("s", 3, mode="review")]
    out = behaviour_summary(rows, [view("s", "proven", proven_at=proven_at.isoformat())], NOW)
    assert out["pace"] == {"questions_to_prove": 3.0, "minutes_to_prove": 1.0, "n_proven": 1}


@pytest.fixture
def loop():
    lp = CoreLoop(MemoryStore())
    lp.register_items(bank("s") + bank("t"))
    return lp


def test_behaviour_end_to_end_reports_pace_for_a_proven_skill(loop):
    prove(loop, "A", "s", T0)
    out = loop.behaviour("A", T0 + timedelta(days=1))
    proven_at = datetime.fromisoformat(loop.state("A", "s", T0)["proven_at"])
    upto = [r for r in loop.store.log if r["skill_id"] == "s" and r["at"] <= proven_at]
    assert out["totals"]["answers"] == len(loop.store.log)
    assert out["pace"]["n_proven"] == 1
    assert out["pace"]["questions_to_prove"] == sum(r["mode"] in ("practice", "confirm") for r in upto)
    assert out["pace"]["minutes_to_prove"] == round(len(upto) * 20000 / 60000, 1)
    per = {p["skill_id"]: p for p in out["per_skill"]}
    assert per["s"]["status"] == "proven" and per["s"]["lapses"] == 0
    assert out["repeatedly_missed"] == []
