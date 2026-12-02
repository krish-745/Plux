from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.db import make_engine
from app.domain import KeepItem, PlanRequest
from app.graph.store import GraphStore
from app.llm.schemas import RuleKind, RuleSpec
from app.service import EvidenceIn, ReplanRequest, StoredPlan, create_plan, load_plan, replan
from app.validator.check import validate_plan

NO_8AM = RuleSpec(kind=RuleKind.no_class_before, hour=9)
REQ = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"], rules=[NO_8AM])


def first(session: Session, graph: GraphStore, request: PlanRequest = REQ) -> StoredPlan:
    v1 = create_plan(session, graph, request)
    assert v1.status == "feasible" and v1.version == 1 and v1.validator["ok"]
    return v1


def term_items(sp: StoredPlan, term: int) -> list[str]:
    return [i.course_code for i in sp.plan.items if i.term == term]


def test_advance_a_term_with_grades(session: Session, graph: GraphStore) -> None:
    v1 = first(session, graph)
    done = term_items(v1, 3)
    ev = [EvidenceIn(kind="course_completed", course_code=c, term=3, score=0.8) for c in done]
    v2 = replan(session, graph, v1.id, ReplanRequest(evidence=ev, current_term=4))
    assert v2.version == 2 and v2.parent_id == v1.id and v2.status == "feasible"
    assert v2.plan.start_term == 4 and v2.plan.end_term == v1.plan.end_term  # end date fixed
    assert [i.course_code for i in v2.frozen_items] == sorted(done)
    assert all(i.reason == "taken" for i in v2.frozen_items)
    assert not set(done) & {i.course_code for i in v2.plan.items}
    assert v2.request.assume_passed == []  # grades were given
    assert validate_plan(session, v2.request, v2.plan) == []
    assert v2.diff is not None and v2.diff["from_version"] == 1


def test_failed_core_course_comes_back(session: Session, graph: GraphStore) -> None:
    # Put the course before the replan boundary independently of solver ties.
    request = REQ.model_copy(update={"keep": [KeepItem(term=4, course_code="CS203")]})
    v1 = first(session, graph, request)
    assert "CS203" in term_items(v1, 4)
    ev = [EvidenceIn(kind="course_completed", course_code=item.course_code, term=item.term,
                     score=0.2 if item.course_code == "CS203" else 0.8)
          for item in v1.plan.items if item.term < 5]
    v2 = replan(session, graph, v1.id, ReplanRequest(evidence=ev, current_term=5))
    assert {i.course_code: i.reason for i in v2.frozen_items}["CS203"] == "failed"
    assert "CS203" in {i.course_code for i in v2.plan.items}  # core backlog re-planned (term 6)
    assert {"course_code": "CS203", "term": 6} in v2.diff["added"]


def test_failed_elective_may_be_dropped(session: Session, graph: GraphStore) -> None:
    v1 = first(session, graph)
    done = term_items(v1, 3)
    ev = [EvidenceIn(kind="course_completed", course_code=c, term=3, score=0.2) for c in done]
    v2 = replan(session, graph, v1.id, ReplanRequest(evidence=ev, current_term=4))
    assert all(i.reason == "failed" for i in v2.frozen_items)
    assert validate_plan(session, v2.request, v2.plan) == []


def test_no_grades_yet_assumes_taken(session: Session, graph: GraphStore) -> None:
    v1 = first(session, graph)
    v2 = replan(session, graph, v1.id, ReplanRequest(current_term=4))
    assert v2.request.assume_passed == sorted(term_items(v1, 3))
    assert validate_plan(session, v2.request, v2.plan) == []


def test_rule_change_without_advancing(session: Session, graph: GraphStore) -> None:
    v1 = first(session, graph)
    rules = [NO_8AM, RuleSpec(kind=RuleKind.max_courses_per_term, value=2)]
    v2 = replan(session, graph, v1.id, ReplanRequest(rules=rules))
    assert v2.plan.start_term == v1.plan.start_term and v2.frozen_items == []
    assert all(len(t.courses) <= 2 for t in v2.plan.terms)
    assert set(v2.diff) >= {"added", "removed", "moved", "unchanged", "skills_gained", "skills_lost"}


def test_quiz_evidence_removes_covered_content(session: Session, graph: GraphStore) -> None:
    v1 = first(session, graph)
    assert "CS202" in {i.course_code for i in v1.plan.items}
    ev = [EvidenceIn(kind="quiz", skill_id=s, score=0.9) for s in ("S-SQL", "S-DBDESIGN", "S-TXN")]
    v2 = replan(session, graph, v1.id, ReplanRequest(evidence=ev))
    assert "CS202" not in {i.course_code for i in v2.plan.items}  # tested out
    assert {"course_code": "CS202", "term": next(i.term for i in v1.plan.items if i.course_code == "CS202")} \
        in v2.diff["removed"]


def test_unknown_codes_rejected(session: Session, graph: GraphStore) -> None:
    v1 = first(session, graph)
    with pytest.raises(KeyError):
        replan(session, graph, v1.id, ReplanRequest(evidence=[EvidenceIn(kind="course_completed",
                                                                         course_code="ZZ999", score=1)]))


def test_replan_is_deterministic(seeded_template: Path, tmp_path: Path) -> None:
    hashes = []
    for i in range(2):
        path = tmp_path / f"d{i}.db"
        path.write_bytes(seeded_template.read_bytes())
        with Session(make_engine(f"sqlite:///{path}")) as s:
            g = GraphStore.from_session(s)
            v1 = create_plan(s, g, REQ)
            v2 = replan(s, g, v1.id, ReplanRequest(current_term=4, evidence=[
                EvidenceIn(kind="course_completed", course_code=c, term=3, score=0.9) for c in term_items(v1, 3)]))
            hashes.append((v1.content_hash, v2.content_hash, str(v2.diff)))
            assert load_plan(s, v2.id).content_hash == v2.content_hash
    assert hashes[0] == hashes[1]
