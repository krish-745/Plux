"""Onboarding v2's two changes, without a database: grades set the prior; questions come from the middle of a chain."""

from prototype.api import diagnostic as D


def _item(micro: str, difficulty: float = 0.0) -> D.Item:
    return D.Item(item_id=f"quiz_q{micro}__{micro}", question_id=f"q{micro}", micro=micro, difficulty=difficulty, guess=0.25)


def _chain_subject() -> D.Subject:
    # a -> b -> c -> d -> e (a is the foundation)
    order = ["a", "b", "c", "d", "e"]
    chain = {m: (frozenset(order[:i]), frozenset(order[i + 1:])) for i, m in enumerate(order)}
    return D.Subject(code="X", name="X", basis="none", items=[_item(m) for m in order], chain=chain)


def test_grades_set_the_prior_mean():
    hi, lo = D.grade_prior_mu(0.8), D.grade_prior_mu(0.4)
    assert hi > 0 > lo
    w_hi = D.posterior("none", [], hi)
    w_lo = D.posterior("none", [], lo)
    assert D.mean_theta(w_hi) > D.mean_theta(w_lo)


def test_prior_mu_beats_the_basis_table_and_none_keeps_v1():
    assert D.mean_theta(D.posterior("comfortable", [], -1.0)) < D.mean_theta(D.posterior("comfortable", []))
    assert D.posterior("none", [], None) == D.posterior("none", [])


def test_first_question_is_the_middle_of_the_chain():
    s = _chain_subject()
    assert D.next_item(s, [], "seed").micro == "c"


def test_right_answer_settles_what_is_below_wrong_settles_what_is_above():
    s = _chain_subject()
    c = next(i for i in s.items if i.micro == "c")
    assert D.resolved_topics(s, [(c, True, False)]) == {"a", "b", "c"}
    assert D.resolved_topics(s, [(c, False, False)]) == {"c", "d", "e"}
    # after a right answer on c, the next question is in the open half, at its middle
    assert D.next_item(s, [(c, True, False)], "seed").micro in ("d", "e")
    # after a wrong one, in the lower half
    assert D.next_item(s, [(c, False, False)], "seed").micro in ("a", "b")


def test_no_chain_is_v1_selection():
    s = _chain_subject()
    s.chain = None
    assert D.next_item(s, [], "seed") is not None
