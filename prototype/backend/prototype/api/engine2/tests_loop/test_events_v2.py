"""R-030 (event schema v2) and R-031 (confidence tap). Pure checks first; the API checks use a throwaway database."""

from __future__ import annotations

import pytest

from prototype.api.engine2 import events_v2 as ev

FIELDS = ("time_to_first_action_s", "time_to_answer_s", "hint_rungs", "answer_changes", "confidence", "modality",
          "language", "abandon_point")


def test_a_row_has_every_field_non_null_or_explicit_na():
    row = ev.build_row(student_id="S1", item_id="i1", question_id="q1", topic="t", seconds=12.5, hints=2)
    for f in FIELDS:
        assert row[f] is not None, f
    assert row["time_to_answer_s"] == 12.5 and row["hint_rungs"] == 2
    assert row["time_to_first_action_s"] == ev.NA and row["answer_changes"] == ev.NA  # the client sends neither yet
    assert row["confidence"] == ev.NA  # not asked
    assert row["abandon_point"] == "none"  # it was answered


def test_confidence_is_kept_when_given_and_must_be_1_2_or_3():
    assert ev.build_row(student_id="S", item_id="i", question_id="q", topic="t", confidence=2)["confidence"] == 2
    with pytest.raises(ValueError):
        ev.build_row(student_id="S", item_id="i", question_id="q", topic="t", confidence=4)


def test_confidence_changes_the_weight_only_for_right_and_not_sure():
    assert ev.confidence_factor(True, 1) == 0.6
    assert ev.confidence_factor(True, 3) == 1.0 and ev.confidence_factor(True, 2) == 1.0
    assert ev.confidence_factor(False, 1) == 1.0 and ev.confidence_factor(False, 3) == 1.0
    assert ev.confidence_factor(True, None) == 1.0 and ev.confidence_factor(None, 1) == 1.0  # not asked: today's weight


def test_right_but_not_sure_moves_belief_less_than_right_and_sure():
    unsure = ev.belief_move(0.5, True, ev.confidence_factor(True, 1))
    sure = ev.belief_move(0.5, True, ev.confidence_factor(True, 3))
    assert 0 < unsure < sure
    assert ev.belief_move(0.5, True, ev.confidence_factor(True, None)) == sure  # missing = full weight


def test_a_confident_wrong_answer_is_flagged_as_a_misconception_and_nothing_else_is():
    assert ev.note_for(False, 3) == "misconception"
    assert ev.note_for(False, 1) == "" and ev.note_for(True, 3) == "" and ev.note_for(True, 1) == "not sure: counts 60%"


def _first_block(client, sid):
    wk = client.get(f"/api/students/{sid}/plan/week").json()
    return client.get(f"/api/students/{sid}/blocks/{wk['blocks'][0]['topic']}").json()


def _answers(b, confidence=...):
    out = []
    for q in [q for q in b["questions"] if q["gradable"]][:3]:
        a = {"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0], "seconds": 30}
        if confidence is not ...:
            a["confidence"] = confidence
        out.append(a)
    return out


def test_answering_one_item_writes_one_complete_event_row(client):
    client.post("/api/admin/reset")
    ev.clear("S026")
    b = _first_block(client, "S026")
    a = _answers(b, confidence=1)[:1]
    r = client.post(f"/api/students/S026/blocks/{b['topic']}/answers", json={"answers": a})
    assert r.status_code == 200
    rows = ev.rows("S026")
    assert len(rows) == 1
    for f in FIELDS:
        assert rows[0][f] is not None, f
    assert rows[0]["confidence"] == 1 and rows[0]["time_to_answer_s"] == 30 and rows[0]["modality"] == "practice"


def test_the_migration_can_run_twice(client):
    ev.ensure_schema(force=True)
    ev.ensure_schema(force=True)


def test_a_missing_confidence_changes_nothing_in_the_response(client):
    """Same answers with no `confidence`, `confidence: null`, or a tap: the v1 response is byte-identical."""
    bodies = {}
    for label, conf in (("absent", ...), ("null", None), ("sure", 3), ("unsure", 1)):
        client.post("/api/admin/reset")
        b = _first_block(client, "S026")
        r = client.post(f"/api/students/S026/blocks/{b['topic']}/answers", json={"answers": _answers(b, conf)})
        assert r.status_code == 200
        bodies[label] = r.content
    assert len(set(bodies.values())) == 1, {k: len(v) for k, v in bodies.items()}


def test_right_but_not_sure_shows_in_the_students_evidence(client):
    client.post("/api/admin/reset")
    ev.clear("S026")
    b = _first_block(client, "S026")
    qs = [q for q in b["questions"] if q["gradable"]][:2]
    r = client.post(f"/api/students/S026/blocks/{b['topic']}/answers", json={"answers": [
        {"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0], "seconds": 20, "confidence": 1}
        for q in qs]}).json()
    shown = client.get("/api/admin/engine2/S026/evidence").json()["rows"]
    assert len(shown) == len(qs)
    for row, res in zip(shown, r["results"], strict=True):
        assert row["weight_factor"] == (0.6 if res["correct"] else 1.0), row
        assert row["correct"] == res["correct"]
