"""T007 stub tests: the engine contracts on two of the three students (docs/product.md section 6).

Riya (the switcher): claims Arrays and Recursion, tests show Arrays only; a weak Recursion check; a review comes due.
Kabir (the builder): Founder-ready, mostly outside cards; good grades on technical cards to test out of; 4 hours a week.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from engine import card_state, check, diagnose, next_step, readiness
from engine.cards import CardMap, Graph, load_card_map
from engine.types import Answer, Evidence, Item, Journey, StudentSnapshot

DATA = Path(__file__).resolve().parents[1] / "data"
NOW = datetime(2026, 11, 11, 18, 0)


@pytest.fixture(scope="module")
def cmap() -> CardMap:
    graph = Graph.from_graph_json(json.loads((DATA / "graph.sample.json").read_text()))
    return load_card_map(DATA / "cards.sample.json", graph)


def leaf(cmap: CardMap, card: str, i: int = 0) -> str:
    return sorted(cmap.cards[card].leaves)[i]


def ev(id: str, lf: str, passed: bool, strength="strong", *, kind="check", item=None, unseen=False, alone=False,
       days_ago: int = 1) -> Evidence:
    return Evidence(id, lf, passed, strength, NOW - timedelta(days=days_ago), item_id=item or id,
                    unseen=unseen, alone=alone, kind=kind)


def arrays_proven(cmap: CardMap) -> list[Evidence]:
    return [ev("a1", leaf(cmap, "arrays", 0), True, days_ago=5),
            ev("a2", leaf(cmap, "arrays", 1), True, unseen=True, alone=True, days_ago=4)]


def riya(cmap: CardMap, extra: list[Evidence] = (), reviews=None) -> StudentSnapshot:
    claims = [ev("c1", leaf(cmap, "arrays"), True, "weak", kind="claim", days_ago=9),
              ev("c2", leaf(cmap, "recursion"), True, "weak", kind="claim", days_ago=9)]
    return StudentSnapshot("riya", (Journey("sde", lead=True), Journey("ai")),
                           tuple(claims + arrays_proven(cmap) + list(extra)), reviews or {}, NOW)


def kabir(cmap: CardMap, extra: list[Evidence] = ()) -> StudentSnapshot:
    grades = [ev(f"g{i}", lf, True, "strong", kind="grade", days_ago=200)
              for i, lf in enumerate(sorted(cmap.cards["search_trees"].leaves)[:3])]
    return StudentSnapshot("kabir", (Journey("founder", lead=True),), tuple(grades + list(extra)), {}, NOW)


# ---- roll-up --------------------------------------------------------------------------------------------------

def test_card_map_shape(cmap):
    assert cmap.cards["recursion"].leaves and not cmap.cards["recursion"].outside
    assert cmap.cards["customer_interviews"].leaves == {"card:customer_interviews"}
    assert cmap.card_requires["recursion"] == {"arrays"}  # derived from leaf `requires`, never hand-written


def test_riya_claims_become_states(cmap):
    s = riya(cmap)
    assert card_state(cmap.cards["arrays"], s.evidence).proof == "proven"
    rec = card_state(cmap.cards["recursion"], s.evidence)
    assert rec.proof == "you_said_so" and rec.test_out_offered


def test_weak_evidence_never_proves(cmap):
    lf = leaf(cmap, "arrays")
    many = [ev(f"w{i}", lf, True, "weak", kind="claim") for i in range(10)]
    assert card_state(cmap.cards["arrays"], many).proof == "you_said_so"


def test_a_failing_leaf_blocks_proven(cmap):
    extra = [ev("a3", leaf(cmap, "arrays", 2), False, "medium", days_ago=0)]
    assert card_state(cmap.cards["arrays"], arrays_proven(cmap) + extra).proof == "practising"


def test_kabir_grade_alone_is_practising_with_test_out(cmap):
    st = card_state(cmap.cards["search_trees"], kabir(cmap).evidence)
    assert st.proof == "practising" and st.test_out_offered


def test_readiness_weights(cmap):
    s = kabir(cmap, [ev("f1", "card:framing_a_problem", True, item="f1"),
                     ev("f2", "card:framing_a_problem", True, item="f2", unseen=True, alone=True)])
    states = {c: card_state(cmap.cards[c], s.evidence) for c in cmap.cards}
    # founder: 8 core x3 + 3 support x2 = 30 points; framing (core) proven = 3
    assert readiness(cmap, "founder", states) == round(3 / 30, 4)


# ---- next_step ------------------------------------------------------------------------------------------------

def test_riya_next_is_test_out_on_claimed_recursion(cmap):
    step = next_step(riya(cmap), 20, cmap)
    assert (step.kind, step.card_id) == ("test_out", "recursion")


def test_riya_weak_recursion_check_unblocks(cmap):
    rec = leaf(cmap, "recursion")
    fails = [ev("r1", rec, False, "medium", days_ago=2), ev("r2", rec, False, "medium", days_ago=1)]
    step = next_step(riya(cmap, fails), 20, cmap)
    assert (step.kind, step.card_id, step.support) == ("unblock", "recursion", "guided")
    assert rec in step.leaves


def test_riya_review_due_comes_first(cmap):
    step = next_step(riya(cmap, reviews={"arrays": NOW - timedelta(hours=1)}), 20, cmap)
    assert (step.kind, step.card_id, step.minutes) == ("review", "arrays", 10)


def test_kabir_gets_an_outside_step_sized_to_his_time(cmap):
    step = next_step(kabir(cmap), 15, cmap)
    assert (step.kind, step.card_id, step.support, step.minutes) == ("outside", "framing_a_problem", "free", 15)
    assert next_step(kabir(cmap), 3, cmap).kind == "none"


def test_next_step_is_deterministic(cmap):
    s = riya(cmap)
    assert next_step(s, 20, cmap) == next_step(s, 20, cmap)


# ---- diagnose -------------------------------------------------------------------------------------------------

def bank_for(cmap: CardMap, card: str, n: int = 6) -> dict[str, Item]:
    leaves = sorted(cmap.cards[card].leaves)
    return {f"q{i}": Item(f"q{i}", {leaves[i % len(leaves)]: 1.0}, difficulty=-1.0 + 0.5 * i) for i in range(n)}


def run(cmap, card, bank, mode, correct) -> tuple:
    answers: list[Answer] = []
    d = diagnose(cmap.cards[card], answers, bank, mode)
    while d.next_item:
        answers.append(Answer(d.next_item, correct(d.next_item)))
        d = diagnose(cmap.cards[card], answers, bank, mode)
    return d, answers


def test_riya_tests_out_of_recursion_in_three_rising(cmap):
    bank = bank_for(cmap, "recursion")
    d, answers = run(cmap, "recursion", bank, "test_out", lambda _: True)
    diffs = [bank[a.item_id].difficulty for a in answers]
    assert d.proven and d.stop == "proven" and len(answers) == 3 and diffs == sorted(diffs)


def test_a_miss_ends_test_out(cmap):
    d, answers = run(cmap, "recursion", bank_for(cmap, "recursion"), "test_out", lambda q: q != "q1")
    assert not d.proven and d.stop == "clear" and len(answers) == 2


def test_kabir_find_my_gaps_stays_within_twelve(cmap):
    bank = bank_for(cmap, "search_trees", n=30)
    d, answers = run(cmap, "search_trees", bank, "gaps", lambda q: int(q[1:]) % 3 != 0)
    assert d.stop in ("limit", "clear") and len(answers) <= 12
    assert d == run(cmap, "search_trees", bank, "gaps", lambda q: int(q[1:]) % 3 != 0)[0]


# ---- check ----------------------------------------------------------------------------------------------------

def test_check_is_the_validator_without_a_session():
    """Riya: Mechanical, CGPA 7.4. A computing-minor course that needs 7.5 is refused, by code."""
    from app.domain import PlanContent, PlanItem, PlanRequest, TermSummary
    from app.models import Course, Student
    from app.validator.check import Facts

    student = Student(id="riya", handle="riya", programme="ME", current_term=3, cgpa=7.4, weekly_hours_cap=40,
                      preferred_formats=[])
    minor = Course(code="CSM201", title="Data structures (minor)", credits=4, weekly_hours=4, format="lecture",
                   programme=None, is_core=False, min_cgpa=7.5, min_year=None)
    facts = Facts(student=student, courses={"CSM201": minor}, skills={}, prereqs={},
                  offerings={("CSM201", 3): None}, slots={}, passed=set(), mastered=set(), rules=[])
    req = PlanRequest(student_id="riya", goal_ids=["sde"], horizon_terms=1)
    item = PlanItem(term=3, course_code="CSM201", title=minor.title, credits=4, weekly_hours=4, format="lecture",
                    timeslot=None, covers=[], serves_goals=["sde"], reason="goal")
    plan = PlanContent(student_id="riya", goal_ids=["sde"], start_term=3, end_term=3, items=[item],
                       terms=[TermSummary(term=3, name="S3", credits=4, weekly_hours=4, courses=["CSM201"])],
                       coverage=[], milestones=[], objective=0, solver_status="OPTIMAL")
    v = check(plan, req, facts)
    assert [x.kind for x in v] == ["eligibility"] and "7.5" in v[0].detail
    empty = plan.model_copy(update={"items": [], "terms": [TermSummary(term=3, name="S3", credits=0,
                                                                       weekly_hours=0, courses=[])]})
    assert check(empty, req, facts) == []
