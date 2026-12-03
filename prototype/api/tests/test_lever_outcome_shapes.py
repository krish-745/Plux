"""T144 audit: observe current Adobe engine2 lever outcomes without changing their contracts."""

from __future__ import annotations

from prototype.api.tests.test_adobe_levers_persisted import lever


def test_each_lever_outcome_class_and_response_shape(lever, record_property) -> None:
    client, _, sid = lever
    observed = []

    def capture(kind: str, label: str, body: dict, expected_status: int) -> dict:
        response = client.post(f"/api/engine2/{sid}/levers/{kind}", json=body)
        assert response.status_code == expected_status, response.text
        payload = response.json()
        shape = {
            "kind": kind,
            "outcome": label,
            "status": response.status_code,
            "keys": sorted(payload),
            "detail_keys": sorted(payload.get("detail", {})) if isinstance(payload.get("detail"), dict) else [],
        }
        observed.append(shape)
        return payload

    success_keys = ["card", "changes", "kind", "ok", "plan", "version_from", "week"]
    blocked_keys = ["detail", "error"]
    error_keys = ["detail"]

    applied = capture("study_time", "applied", {"value": 0.5}, 200)
    assert sorted(applied) == success_keys
    noop = capture("study_time", "no_op", {"value": 1}, 200)
    assert sorted(noop) == success_keys
    assert noop["changes"]["added"] == noop["changes"]["dropped"] == noop["changes"]["moved"] == []
    assert noop["changes"]["week"]["added"] == noop["changes"]["week"]["dropped"] == []
    assert noop["changes"]["week"]["minutes"] == {}
    assert noop["changes"]["week"]["total"][0] == noop["changes"]["week"]["total"][1]

    credits = capture("credits", "blocked_missing_source", {"value": 2, "elective_slots": 0}, 503)
    assert sorted(credits) == blocked_keys

    offering = capture("offering", "applied", {"course": "SYN101", "value": 3}, 200)
    assert sorted(offering) == success_keys
    offering_blocked = capture("offering", "blocked_infeasible", {"course": "SYN100", "value": 2}, 409)
    assert sorted(offering_blocked) == blocked_keys

    skill = capture("skill_score", "applied", {"skill": "flex_a", "value": 0.8}, 200)
    assert sorted(skill) == success_keys
    goal = capture("goal", "applied", {"value": "ALTERNATE"}, 200)
    assert sorted(goal) == success_keys

    for kind, body in (
        ("study_time", {}),
        ("offering", {"value": 3}),
        ("skill_score", {"skill": "missing", "value": 0.8}),
        ("goal", {"value": "missing-goal"}),
    ):
        error = capture(kind, "error_validation", body, 422)
        assert sorted(error) == error_keys

    record_property("lever_outcome_shapes", observed)
