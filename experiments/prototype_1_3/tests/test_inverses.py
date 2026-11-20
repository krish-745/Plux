"""Part 4 §4.7.4: the two inverse commands. Each is the inverse of an existing test: do, then undo, and the input the
command changed is back where it was. A revert is a new forward change: versions only go up, nothing is deleted."""

import pytest

from experiments.prototype_1_3 import triggers
from experiments.prototype_1_3.demo import scenario
from experiments.prototype_1_3.tests.test_sprint5 import REC, diverged, plan_of


def test_reject_then_restore_leaves_locked_out_nodes_as_they_were():
    b, _ = scenario("ra4kt", "riya", 35, [])
    before = set(b.store.profile("riya").locked_out_nodes)
    v0 = b.store.latest_plan("riya")[0]
    b.reject_course("riya", "MA204")
    assert "MA204" in b.store.profile("riya").locked_out_nodes
    out = b.restore_course("riya", "MA204")
    assert set(b.store.profile("riya").locked_out_nodes) == before
    assert out["triggers"] == [triggers.T5]
    assert b.store.latest_plan("riya")[0] >= v0  # forward only
    assert len(b.store.plan_history("riya")) >= 2


def test_restore_refuses_a_course_that_was_never_rejected():
    b, _ = scenario("ra4kt", "riya", 35, [])
    with pytest.raises(ValueError, match="nothing to put back"):
        b.restore_course("riya", "MA204")


def test_choose_then_clear_removes_the_decision():
    b, _ = diverged()
    b.choose_option("meher", "A")
    assert plan_of(b, "meher")["decisions"] == {"GOAL_SWE:micro_recursion": "A"}
    out = b.clear_option("meher", REC)
    assert plan_of(b, "meher")["decisions"] == {}
    assert out["triggers"] == [triggers.T5]


def test_clear_refuses_when_no_choice_was_made():
    b, _ = diverged()
    with pytest.raises(ValueError, match="nothing to put back"):
        b.clear_option("meher", REC)
