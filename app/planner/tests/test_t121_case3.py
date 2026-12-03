import pytest
from sqlalchemy.orm import Session

from app.domain import PlanRequest
from app.graph.store import GraphStore
from app.models import Rule
from app.planner import cases

REQ = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"])


def test_case3_missing_minor_rule_returns_blocked(session: Session, graph: GraphStore) -> None:
    edit = cases.Minor(name="Computing")
    result = cases.apply_edit(session, graph, REQ, edit)

    assert not result.ok and result.plan is None and result.study is None
    assert "minor Computing" in result.card
    assert result.blocked["error"] == "blocked"
    assert result.blocked["detail"]["blocked_by"] == "minor_min_cpi"
    assert "not published" in result.blocked["detail"]["rule_text"]
    assert "T033" in result.blocked["detail"]["rule_text"]
    assert result.blocked["detail"]["nearest"] is None
    assert result == cases.apply_edit(session, graph, REQ, edit)


@pytest.mark.parametrize("minimum", [7.25, 8.75])
def test_case3_reads_minimum_from_synthetic_rule_row(session: Session, graph: GraphStore, minimum: float) -> None:
    session.add(Rule(id="T-MINOR-CPI", kind="minor_min_cpi", scope="institute",
                     params={"value": minimum, "synthetic": True}, description="synthetic test row"))

    result = cases.apply_edit(session, graph, REQ, cases.Minor(name="Computing"))

    assert not result.ok and result.plan is None
    assert result.blocked["detail"]["rule_text"] == (
        f"The rule table sets minimum CPI at {minimum}. Minor course requirements are not published (T033)."
    )
