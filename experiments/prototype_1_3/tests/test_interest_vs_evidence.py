"""T139: a declared interest steers the order of free lesson blocks; it never touches evidence or proof."""

import dataclasses

import pytest

from experiments.prototype_1_3 import micro
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.schemas import Calibration

FREE = ("GOAL_PATH", "COURSE_PATH")


@pytest.fixture
def world():
    seed, students = mock_seed()
    kg = KnowledgeGraph(seed)
    st = Store(kg, Calibration())
    st.reset_all(students)
    return kg, st


def _week(kg, st, student, interests):
    p = st.profile(student).model_copy(update={"interests": interests})
    goal = dataclasses.replace(kg.goals[p.goal_id], targets={"micro_arrays": 0.7, "micro_sets_logic": 0.7, "micro_vectors": 0.7})
    return micro.build_week(p, goal, kg, st.states(student), {})


def _lessons(w):
    return [b["micro"] for b in w["blocks"] if b["reason"] in FREE]


def _snapshot(st, student):
    return {k: s.model_dump() for k, s in st.states(student).items()}


def _free_pick(kg, st, student):
    """A lesson that is not first among the free lessons and has no prerequisite among them."""
    base = _week(kg, st, student, [])
    lessons = _lessons(base)
    for k in reversed(lessons):
        if lessons.index(k) > 0 and not set(kg.prereqs(k)) & set(lessons):
            return base, k
    pytest.skip("no free lesson in the mock week")


def test_interest_moves_a_free_block_earlier_and_never_breaks_prereqs(world):
    kg, st = world
    base, k = _free_pick(kg, st, "meher")
    w = _week(kg, st, "meher", [k])
    assert _lessons(w).index(k) < _lessons(base).index(k)
    pos = {b["micro"]: i for i, b in enumerate(w["blocks"])}
    for b in w["blocks"]:
        for p in kg.prereqs(b["micro"]):
            if p in pos:
                assert pos[p] < pos[b["micro"]]
    assert sorted(b["micro"] for b in w["blocks"]) == sorted(b["micro"] for b in base["blocks"])
    assert w["minutes"] == base["minutes"]


def test_interest_changes_no_evidence_or_proof(world):
    kg, st = world
    before = _snapshot(st, "meher")
    base, k = _free_pick(kg, st, "meher")
    w = _week(kg, st, "meher", [k])
    assert _snapshot(st, "meher") == before
    for key in ("unverified", "held", "reviews_due", "deferred", "no_material"):
        assert w.get(key) == base.get(key)


def test_interest_and_evidence_are_two_fields(world):
    kg, st = world
    base, k = _free_pick(kg, st, "meher")
    w = _week(kg, st, "meher", [k])
    assert w["interest"]["declared"] == [k] and k in w["interest"]["moved_earlier"]
    assert base["interest"]["declared"] == [] and base["interest"]["moved_earlier"] == []
    for b in w["blocks"]:
        assert "interest" not in b["reason"].lower()


def test_same_input_same_plan(world):
    kg, st = world
    _, k = _free_pick(kg, st, "meher")
    assert _week(kg, st, "meher", [k]) == _week(kg, st, "meher", [k])


def test_pinned_blocks_stay_put(world):
    kg, st = world
    base, k = _free_pick(kg, st, "meher")
    w = _week(kg, st, "meher", [k])

    def pinned(wk):
        return [(i, b["micro"]) for i, b in enumerate(wk["blocks"]) if b["reason"] not in FREE]

    assert pinned(w) == pinned(base)
