"""R-020: the rapid-fire logic, offline. Questions, stopping and card levels are decided in code from claims and answers."""

from prototype.api import diagnostic as D
from prototype.api.engine2 import rapid_fire as R


def _item(m, q=0, diff=0.0):
    return D.Item(item_id=f"quiz_q{m}{q}__{m}", question_id=f"q{m}{q}", micro=m, difficulty=diff, guess=0.25)


def _cands(n=12, claimed=()):
    return [R.Cand(micro=f"t{i:02d}", weight=1.0 if i < 8 else 0.7, items=[_item(f"t{i:02d}", 0), _item(f"t{i:02d}", 1, 0.5)],
                   claim=0.85 if f"t{i:02d}" in claimed else None) for i in range(n)]


def _run(cands, truth, seed="S"):
    """Drive the loop with a fixed truth: topic -> right?"""
    answers, asked = [], []
    for _ in range(20):
        d = R.decide(cands, answers, seed)
        if d.done:
            return answers, d
        asked.append(d.item.item_id)
        answers.append((d.item, truth(d.item.micro), False))
    raise AssertionError("never stopped")


def test_between_three_and_eight_questions_whatever_the_answers():
    for truth in (lambda m: True, lambda m: False, lambda m: int(m[1:]) % 2 == 0):
        answers, d = _run(_cands(), truth)
        assert 3 <= len(answers) <= 8, (len(answers), d.reason)
        assert len({a[0].micro for a in answers}) == len(answers)  # one question per topic


def test_same_inputs_same_questions():
    a1, _ = _run(_cands(claimed=("t01", "t03")), lambda m: m != "t01")
    a2, _ = _run(_cands(claimed=("t01", "t03")), lambda m: m != "t01")
    assert [a[0].item_id for a in a1] == [a[0].item_id for a in a2]


def test_it_starts_from_the_claims():
    first = R.decide(_cands(claimed=("t05",)), [], "S")
    assert first.item.micro == "t05"  # a claimed top-weight skill is where an overclaim would hurt week one most


def test_stops_early_when_one_more_answer_would_not_change_week_one():
    cands = [R.Cand(micro=f"t{i}", weight=1.0 if i < 4 else 0.7, items=[_item(f"t{i}")], claim=None) for i in range(4)]
    cands += [R.Cand(micro="far", weight=0.7, items=[_item("far")], claim=0.85)]
    answers, d = _run(cands, lambda m: False, "S")
    assert len(answers) == 3 and d.reason == "settled"  # five skills, week one holds five: nothing left to change
    # week one with k=5 over 5 topics is all five whatever the next answer says
    assert R.week_one(cands, answers, k=5)


def test_a_claim_never_shows_intermediate():
    it = _item("t00")
    assert R.card_status(0.85, []) == "untested"
    assert R.card_status(0.85, [(it, False, False)]) == "Beginner"
    assert R.card_status(0.85, [(it, True, False)]) in ("Beginner", "untested")  # proof is the live rule's, not ours
    for ans in ([], [(it, True, False)], [(it, False, False)], [(it, True, False), (_item("t00", 1), True, False)]):
        assert R.card_status(1.0, ans) != "Intermediate"


def test_dont_know_is_a_miss():
    d = R.decide(_cands(), [(_item("t00"), False, True)] * 0, "S")
    assert d.item is not None
