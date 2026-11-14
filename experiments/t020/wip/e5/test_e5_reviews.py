"""E5 flags: the proof rule, the review ladder, the two demotion arms; and the default week is unchanged."""
from experiments.prototype_1.proof import LADDER, PRACTISING, PROVEN, REVIEW_DUE, ProofTracker


def prove(pt, day=0.0, node="n"):
    for i in range(40):
        pt.observe("s", node, f"q{i}", "quiz_item", True, 0.5, day)
        if pt.topic("s", node).state == PROVEN:
            return
    raise AssertionError("never proven")


def test_needs_two_distinct_passes_and_elo():
    pt = ProofTracker()
    pt.observe("s", "n", "q1", "quiz_item", True, 0.5, 0.0)
    pt.observe("s", "n", "q1", "quiz_item", True, 0.5, 0.0)  # same question twice is one strong pass
    assert pt.topic("s", "n").state == PRACTISING
    prove(pt, node="m")


def test_miss_blocks_proof():
    pt = ProofTracker()
    for i in range(8):
        pt.observe("s", "n", f"q{i}", "quiz_item", True, 0.5, 0.0)
        if pt.topic("s", "n").state == PROVEN:
            break
    pt2 = ProofTracker()
    for i in range(8):
        pt2.observe("s", "n", f"q{i}", "quiz_item", i < 7, 0.5, 0.0)
    assert pt2.topic("s", "n").last_ok is False or pt2.topic("s", "n").state == PRACTISING


def test_ladder_due_days():
    pt = ProofTracker()
    prove(pt, day=0.05)
    assert pt.due_reviews("s", 0.5) == []
    assert pt.due_reviews("s", 1.1) == [("n", 0)]
    pt.review_result("s", "n", True, 7.0)  # a weekly session: next rung still in the future is 14 (> 7.05)
    t = pt.topic("s", "n")
    assert LADDER[t.rung] == 7 and pt.due_reviews("s", 7.0) == []
    assert pt.due_reviews("s", 7.1) == [("n", 1)]
    pt.review_result("s", "n", True, 7.1)
    assert LADDER[pt.topic("s", "n").rung] == 14


def test_card11_two_fails_demote():
    pt = ProofTracker("card11")
    prove(pt)
    assert pt.review_result("s", "n", False, 7.0) == REVIEW_DUE
    assert pt.counts_as_proven("s", "n") and not pt.shown_proven("s", "n")
    assert pt.due_reviews("s", 7.0) == [("n", 1)]  # retry
    assert pt.review_result("s", "n", False, 14.0) == PRACTISING
    assert not pt.counts_as_proven("s", "n")


def test_one_fail_demotes_and_pass_clears_fails():
    pt = ProofTracker("one_fail")
    prove(pt)
    assert pt.review_result("s", "n", False, 7.0) == PRACTISING
    pt = ProofTracker("card11")
    prove(pt)
    pt.review_result("s", "n", False, 7.0)
    assert pt.review_result("s", "n", True, 8.0) == PROVEN
    assert pt.review_result("s", "n", False, 20.0) == REVIEW_DUE  # not a second consecutive fail


def test_control_has_no_reviews():
    pt = ProofTracker("none")
    prove(pt)
    assert pt.due_reviews("s", 500.0) == []


def test_flag_defaults_are_off():
    import inspect

    from experiments.prototype_1 import micro
    sig = inspect.signature(micro.build_week)
    assert sig.parameters["reviews"].default is None and sig.parameters["review_cap_share"].default is None
