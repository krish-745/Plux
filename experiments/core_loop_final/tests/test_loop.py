"""Lifecycle and nightly tests on the in-memory store (same code path as Postgres, minus SQL)."""

import math
import random
from datetime import UTC, datetime, timedelta

import pytest

from experiments.core_loop_final import nightly
from experiments.core_loop_final.config import LoopConfig
from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.models import LKT_FEATURES, load_lkt_weights
from experiments.core_loop_final.store import MemoryStore

T0 = datetime(2026, 12, 1, 9, tzinfo=UTC)


def bank(skill="s", n_practice=16, n_holdout=6):
    out = [Item(f"{skill}p{i}", skill, f"{skill}f{i % 4}", "numeric", None, 1 + i % 10) for i in range(n_practice)]
    out += [Item(f"{skill}h{i}", skill, f"{skill}hf{i}", "numeric", None, 5, "holdout") for i in range(n_holdout)]
    return out


def answer(loop, learner, skill, at, correct, n, **kw):
    d = loop.next_question(learner, skill, at)
    assert d.item_id is not None, d.reason
    out = loop.record_answer(AnswerEvent(f"{learner}-{n}", learner, skill, d.item_id, at, d.mode, correct, correct,
                                         active_ms=20000, **kw))
    return d, out


@pytest.fixture
def loop():
    st = MemoryStore()
    lp = CoreLoop(st)
    lp.register_items(bank("s") + bank("t"))
    return lp


def test_lkt_opens_and_both_models_are_logged(loop):
    d = loop.next_question("A", "s", T0)
    assert d.mode == "practice" and d.model == "lkt" and 0 < d.p < 1
    loop.record_answer(AnswerEvent("e1", "A", "s", d.item_id, T0, d.mode, True, True))
    row = loop.store.log[0]
    assert 0 < row["p_lkt"] < 1 and 0 < row["p_irt"] < 1 and len(row["x_lkt"]) == len(LKT_FEATURES)
    assert row["stage"] == "lkt" and row["calib_ok"]


def test_learner_prior_new_skill_starts_at_learner_ability(loop):
    prove(loop, "A", "s", T0)
    g = loop.store.learners["A"]
    assert g.theta > 0.3
    loop.record_answer(AnswerEvent("x", "A", "t", "tp0", T0 + timedelta(hours=1), "practice", True, True))
    row = loop.store.log[-1]
    assert row["theta_before"] == pytest.approx(g.theta)  # shrink 1.0, from the learner's other skill


def test_clean_run_gets_confirm_then_proven_and_card(loop):
    at, n, d = T0, 0, None
    while True:
        d, out = answer(loop, "A", "s", at, True, n)
        n += 1
        at += timedelta(minutes=2)
        if d.mode == "confirm":
            break
        assert n < 40, "never asked to confirm"
    assert out["certified"] and out["status"] == "proven" and out["retention"] == "retained"
    item = loop.store.get_item(d.item_id)
    assert item.split == "holdout"
    assert out["review_due_at"] is not None


def test_failed_confirm_is_not_proven(loop):
    at, n = T0, 0
    while True:
        d = loop.next_question("A", "s", at)
        if d.mode == "confirm":
            out = loop.record_answer(AnswerEvent(f"c{n}", "A", "s", d.item_id, at, "confirm", False, True))
            break
        loop.record_answer(AnswerEvent(f"p{n}", "A", "s", d.item_id, at, d.mode, True, True))
        n += 1
        at += timedelta(minutes=2)
    assert out["status"] == "practising" and not out["certified"]


def test_hinted_answers_never_certify(loop):
    at = T0
    for n in range(30):
        d, out = answer(loop, "A", "s", at, True, n, hints_before_first=1, hint_kinds=("step",))
        at += timedelta(minutes=2)
        assert d.mode == "practice" and out["status"] != "proven"


def morning_after(iso):
    """Reviews are checked at the start of the learner's day: one due at 10:00 is first asked the next morning."""
    due = datetime.fromisoformat(iso)
    return (due + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)


def prove(loop, learner, skill, at):
    n = 0
    while loop.state(learner, skill, at)["status"] != "proven":
        answer(loop, learner, skill, at, True, f"{skill}{n}")
        n += 1
        at += timedelta(minutes=2)
    return at


def test_two_strike_review_lapses_after_failed_check(loop):
    at = prove(loop, "A", "s", T0)
    due = morning_after(loop.state("A", "s", at)["review_due_at"])
    assert loop.next_question("A", "s", at).item_id is None  # proven, nothing due yet
    assert loop.due_reviews("A", due + timedelta(hours=1))[0]["skill_id"] == "s"
    d, out = answer(loop, "A", "s", due + timedelta(hours=1), False, "r1")
    assert d.mode == "review" and out["retention"] == "at_risk" and out["pending"] == "review_confirm"
    d, out = answer(loop, "A", "s", due + timedelta(hours=2), False, "r2")
    assert d.mode == "review_confirm" and out["status"] == "practising" and out["lapses"] == 1
    assert out["proven_at"] is None


def test_review_check_pass_keeps_proven(loop):
    at = prove(loop, "A", "s", T0)
    due = morning_after(loop.state("A", "s", at)["review_due_at"])
    answer(loop, "A", "s", due, False, "r1")
    d, out = answer(loop, "A", "s", due + timedelta(minutes=5), True, "r2")
    assert d.mode == "review_confirm" and out["status"] == "proven" and out["retention"] == "retained"


def test_duplicate_event_is_ignored(loop):
    d = loop.next_question("A", "s", T0)
    e = AnswerEvent("same", "A", "s", d.item_id, T0, d.mode, True, True)
    loop.record_answer(e)
    out = loop.record_answer(e)
    assert out["duplicate"] and len(loop.store.log) == 1 and loop.store.learners["A"].n == 1


def test_switch_to_irt_needs_gate_and_readiness():
    st = MemoryStore()
    lp = CoreLoop(st)
    items = bank("s", n_practice=40)
    lp.register_items(items)
    st._ensure(lp.icfg)
    st.adopt_items({it.id: (it.difficulty and (it.difficulty - 5.5) / 1.5, 0.2, 30, True, 0) for it in items}, {})
    lp = CoreLoop(st)
    for n in range(8):
        answer(lp, "A", "s", T0 + timedelta(minutes=n), n % 3 != 0, n)
    assert lp.next_question("A", "s", T0 + timedelta(hours=1)).model == "lkt"  # gate still closed
    st.adopt_gate(True, {})
    lp = CoreLoop(st)
    assert lp.next_question("A", "s", T0 + timedelta(hours=1)).model == "irt"
    st.adopt_gate(False, {})
    lp = CoreLoop(st)
    assert lp.next_question("A", "s", T0 + timedelta(hours=2)).model == "lkt"  # gate closed again: back to LKT


def test_next_skill_prefers_due_reviews_then_prerequisites(loop):
    at = prove(loop, "A", "s", T0)
    assert loop.next_skill("A", ["s", "t"], {"t": ["s"]}, at) == "t"
    due = morning_after(loop.state("A", "s", at)["review_due_at"])
    assert loop.next_skill("A", ["s", "t"], {"t": ["s"]}, due) == "s"
    assert loop.next_skill("B", ["t"], {"t": ["s"]}, at) is None


# ------------------------------------------------------------------------------------------------ nightly
def simulate(loop, store, learners=40, days=6, seed=0):
    rng = random.Random(seed)
    at, n = T0, 0
    for _day in range(days):
        for L in range(learners):
            ability = -1.5 + 3 * L / learners
            for _k in range(6):
                d = loop.next_question(f"L{L}", "s", at)
                if d.item_id is None:
                    break
                it = store.get_item(d.item_id)
                b = (it.difficulty - 5.5) / 1.5
                y = rng.random() < 0.02 + 0.98 / (1 + math.exp(-(ability - b)))
                loop.record_answer(AnswerEvent(f"e{n}", f"L{L}", "s", d.item_id, at, d.mode, y, y))
                n += 1
        at += timedelta(days=1)
        nightly.run_all(store, at)
        loop = CoreLoop(store)
    return loop


def test_nightly_calibrates_and_versions_items():
    store = MemoryStore()
    loop = CoreLoop(store)
    loop.register_items(bank("s", n_practice=30))
    simulate(loop, store)
    params = store.item_versions[-1]["params"]
    cal = {k: v for k, v in params.items() if v[3]}
    assert len(store.item_versions) > 2 and len(cal) >= 5
    assert all(v[2] >= 10 for v in cal.values())
    hard = [v[0] for k, v in cal.items() if store.items[k].difficulty >= 8]
    easy = [v[0] for k, v in cal.items() if store.items[k].difficulty <= 3]
    if hard and easy:
        assert sum(hard) / len(hard) > sum(easy) / len(easy)


def test_gate_opens_only_with_enough_pairs_and_better_irt():
    store = MemoryStore()
    CoreLoop(store)
    now = T0
    rows = [{"p_lkt": 0.5, "p_irt": 0.8 if y else 0.2, "first_correct": y, "item_calibrated": True, "at": now}
            for y in [True, False] * 100]
    store.log.extend(rows)
    assert nightly.gate(store, now, LoopConfig())["irt_allowed"] is False  # 200 < 500 pairs
    store.log.extend(rows * 2)
    out = nightly.gate(store, now, LoopConfig())
    assert out["irt_allowed"] is True and out["action"] == "adopted"
    assert store.load_versions(CoreLoop(store).icfg).irt_allowed


def test_lkt_refit_adopts_only_when_better_on_held_out():
    store = MemoryStore()
    CoreLoop(store)
    rng = random.Random(1)
    true_w = [0.5, -1.0, 0.8, -0.6, 0.3, 0.1, -0.1, 0.05, 0.2]
    for i in range(8000):
        x = [1.0, rng.gauss(0, 1), math.log1p(rng.randint(0, 9)), math.log1p(rng.randint(0, 9)), rng.uniform(-2, 2),
             math.log1p(rng.randint(0, 99)), math.log1p(rng.randint(0, 99)), rng.uniform(-5, 5),
             float(rng.random() < .2)]
        p = 1 / (1 + math.exp(-sum(a * b for a, b in zip(x, true_w, strict=False))))
        store.log.append({"learner_id": f"L{i % 400}", "x_lkt": x, "first_correct": rng.random() < p, "c": 0.0})
    out = nightly.refit_lkt(store, LoopConfig())
    assert out["action"] == "adopted" and out["held_out_logloss"] < out["current_logloss"]
    out2 = nightly.refit_lkt(store, LoopConfig())
    assert out2["action"] == "kept"  # same data again: no gain beyond the margin
    assert store.lkt[-1]["weights"] != tuple(load_lkt_weights())


def test_fsrs_refit_waits_for_enough_reviews(loop):
    prove(loop, "A", "s", T0)
    assert nightly.refit_fsrs(loop.store, LoopConfig())["action"] == "skipped"


def test_card_starts_at_proof(loop):
    for n in range(3):  # a wrong practice answer the day before must not shape the review card
        answer(loop, "A", "s", T0 - timedelta(days=1, minutes=-n), False, f"pre{n}")
    prove(loop, "A", "s", T0)
    card = loop.store.load_skill("A", "s").card
    assert len(card) == 1 and card[0][1] == 3  # one Good, at the proof
    assert datetime.fromisoformat(card[0][0]).date() == T0.date()


def test_card_from_first_answer_when_configured():
    lp = CoreLoop(MemoryStore(), LoopConfig(card_starts="first_answer"))
    lp.register_items(bank("s"))
    answer(lp, "A", "s", T0 - timedelta(days=1), False, "pre")
    prove(lp, "A", "s", T0)
    card = lp.store.load_skill("A", "s").card
    assert card[0][1] == 1  # the Again the day before
    today = card[1:]  # every answer today counts, same-day ones included (FSRS-7)
    assert len(today) >= 2 and all(datetime.fromisoformat(a).date() == T0.date() for a, _ in today)


def test_review_waits_for_the_start_of_the_next_day(loop):
    at = prove(loop, "A", "s", T0)
    due = datetime.fromisoformat(loop.state("A", "s", at)["review_due_at"])
    assert loop.due_reviews("A", due + timedelta(minutes=1)) == []  # due mid-morning: not until tomorrow
    assert loop.due_reviews("A", morning_after(due.isoformat()))[0]["skill_id"] == "s"


def test_live_review_check_serves_at_due_time():
    lp = CoreLoop(MemoryStore(), LoopConfig(review_check="live"))
    lp.register_items(bank("s"))
    at = prove(lp, "A", "s", T0)
    due = datetime.fromisoformat(lp.state("A", "s", at)["review_due_at"])
    assert lp.due_reviews("A", due + timedelta(minutes=1))[0]["skill_id"] == "s"
