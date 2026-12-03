import json
import re
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


EXPECTED_ANSWERS = {
    "bst_search_insert": ("right of 6", "right of 25"),
    "fnd_aarrr_funnel": ("Came back", "Opened"),
    "recursion_call_stack": ("24", "15"),
    "fcfs_sjf_srtf": ("5", "3"),
    "sql_select_where": ("3", "1"),
    "fnd_prioritising_rice": ("Search", "Reminders"),
    "fnd_ltv_cac_ratio": ("3", "4"),
    "classification_metrics": ("0.8", "0.9"),
    "x_matrix_multiplication": ("10", "6"),
    "des_wcag_contrast_ratios": ("Fail", "Pass"),
}


def test_default_app_has_no_board_routes(monkeypatch):
    from prototype.api.config import board_runtime_enabled
    from prototype.api.main import app

    monkeypatch.delenv("FUNDA_BOARD_RUNTIME", raising=False)
    assert not board_runtime_enabled()
    assert not any(path.startswith("/api/board") for path in app.openapi()["paths"])
    assert TestClient(app).get("/api/board/scenes").status_code == 404


def test_every_stock_scene_renders_without_keys_or_model(monkeypatch):
    from prototype.api.board.stock import stock_scenes
    from prototype.api.board.runtime import select_scene

    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setenv("LLM_MODEL", "")
    scenes = stock_scenes()
    assert scenes.keys() == EXPECTED_ANSWERS.keys()
    for skill_id, stock in scenes.items():
        scene = select_scene(skill_id, propose=lambda *_: pytest.fail("model called in fake mode"))
        assert scene is stock
        wire = json.dumps([beat.payload for beat in scene.beats])
        assert not re.search(r'"(?:answer(?:_key)?|correct|claimed|secret|solution|key)"\s*:', wire, re.I)
        assert any(c["command"] == "board_draw" for b in scene.beats for c in b.payload["commands"])
        assert sum(beat.check is not None for beat in scene.beats) == 2
        for beat, expected in zip((scene.beats[0], scene.beats[-1]), EXPECTED_ANSWERS[skill_id], strict=True):
            options = beat.payload["commands"][-1]["options"]
            response = next(option["id"] for option in options if option["label"] == expected) if options else expected
            assert beat.check.grade(response)
            assert not beat.check.grade("0/0")


@pytest.mark.parametrize(("fault", "diagnostic"), [
    ("command", "L1"), ("skill", "unknown or mismatched"), ("key", "L1"),
    ("markup", "markup"), ("reference", "L2"), ("ask_order", "L5"),
    ("variant", "L7"), ("budget", "output budget"), ("number", "L8"),
    ("citation", "L10"), ("disclosure", "L6"), ("focus_density", "L4"),
    ("duplicate_id", "L1"), ("empty_layout", "L2"), ("short_session", "L9"),
])
def test_scene_lints_reject_and_fall_back(monkeypatch, fault, diagnostic):
    from prototype.api.board import runtime
    from prototype.api.board.runtime import SceneRejected, select_scene, validate_scene
    from prototype.api.board.stock import stock_scripts, stock_scenes

    skill_id = "recursion_call_stack"
    draft = stock_scripts()[skill_id]
    commands = draft["beats"][0]["commands"]
    if fault == "command":
        commands.insert(0, {"command": "render_html"})
    elif fault == "skill":
        draft["skill_id"] = "missing_skill"
    elif fault == "key":
        draft["beats"][-1]["commands"][-1]["answer_key"] = "24"
    elif fault == "markup":
        commands.insert(-1, {"command": "board_say", "text": "<script>24</script>"})
    elif fault == "reference":
        commands.insert(-1, {"command": "board_point", "target": "missing"})
    elif fault == "ask_order":
        draft["beats"][-1]["commands"].append({"command": "board_checkpoint", "name": "end"})
    elif fault == "variant":
        draft["beats"][-1]["commands"][1]["data"] = commands[1]["data"]
    elif fault == "budget":
        draft["beats"] *= 40
    elif fault == "number":
        commands.insert(-1, {"command": "board_say", "text": "There are 987654 frames."})
    elif fault == "disclosure":
        commands.insert(-1, {"command": "board_say", "text": "Correct answer: twenty-four."})
    elif fault == "citation":
        commands.insert(-1, {"command": "board_cite", "citation_id": "unretrieved"})
    elif fault == "focus_density":
        commands.insert(-1, {"command": "board_say",
                            "text": '<f ref="example">One</f> and <f ref="example">two</f>.'})
    elif fault == "duplicate_id":
        commands.insert(-1, commands[1].copy())
    elif fault == "empty_layout":
        commands[0]["template"] = "split"
    minutes = 0 if fault == "short_session" else 5
    with pytest.raises(SceneRejected, match=diagnostic):
        validate_scene(draft, expected_skill=skill_id, minutes=minutes)
    monkeypatch.setattr(runtime, "get_door_settings", lambda: SimpleNamespace(models=["stub"], llm_fake=False))
    assert select_scene(skill_id, propose=lambda *_: draft, minutes=minutes) is stock_scenes()[skill_id]


def test_trusted_model_draft_is_repaired_once_before_serving(monkeypatch):
    from prototype.api.board import runtime
    from prototype.api.board.routes import mount_board
    from prototype.api.board.stock import stock_scripts

    monkeypatch.setattr(runtime, "get_door_settings", lambda: SimpleNamespace(models=["stub"], llm_fake=False))
    repairs = []

    def propose(skill_id, repair):
        repairs.append(repair)
        if repair is None:
            return {"beats": [{"command": "render_html"}]}
        draft = stock_scripts()[skill_id]
        draft["title"] = "Trace the calls"
        return draft

    app = FastAPI()
    mount_board(app, proposer=propose)
    response = TestClient(app).post("/api/board/sessions", json={"skill_id": "recursion_call_stack"})
    assert response.status_code == 201
    assert response.json()["title"] == "Trace the calls"
    assert len(repairs) == 2 and repairs[0] is None and repairs[1].startswith("L1:")


@pytest.fixture
def proof_snapshot():
    from psycopg import sql

    from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
    from experiments.prototype_1_3.schemas import AssessmentProof, Calibration, EvidenceEvent
    from prototype.api import db, flags
    from prototype.api.engine import P1Store
    from prototype.api.engine2.events_v2 import rows
    from prototype.api.tests.conftest import _db_up

    assert _db_up(), "Board proof regression requires the test Postgres database"
    with db.cursor() as cur:
        cur.execute(flags.SCHEMA)
    seed, students = mock_seed()
    sid = f"board-proof-{uuid4().hex}"
    schema = f"board_test_{uuid4().hex}"
    store = P1Store(KnowledgeGraph(seed), Calibration(), schema=schema)
    store.reset_all([{**students[0], "student_id": sid}])
    topic = next(iter(store.kg.micro))
    for item in ("bank-one", "bank-two"):
        store.append_event(EvidenceEvent(
            event_id=0, student_id=sid, node_id=topic, item_id=item, signal_type="diagnostic_quiz",
            raw_score=100, proof=AssessmentProof(
                question_id=item, trust="calibrated", eligible=True, strong=True, unseen=True,
            ),
        ))

    def snapshot():
        return json.dumps({
            "student_skill_state": [list(row) for row in store.db.execute(
                "SELECT skill_id, state_json FROM student_skill_state WHERE student_id = ? ORDER BY skill_id", (sid,)
            ).fetchall()],
            "evidence_log": [list(row) for row in store.db.execute(
                "SELECT event_id, payload_json FROM evidence_log WHERE student_id = ? ORDER BY event_id", (sid,)
            ).fetchall()],
            "attempt_events": rows(sid),
        }, sort_keys=True, default=str).encode()

    try:
        yield snapshot
    finally:
        store.db.close()
        with db.cursor() as cur:
            cur.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_board_session_adapts_without_touching_proof(proof_snapshot):
    from prototype.api.board.routes import mount_board

    board_app = FastAPI()
    mount_board(board_app)
    board = TestClient(board_app)
    before = proof_snapshot()
    start = board.post("/api/board/sessions", json={"skill_id": "recursion_call_stack"}).json()
    path = f"/api/board/sessions/{start['session_id']}/actions"
    assert start["beat"]["name"] == "placement"
    miss = board.post(path, json={"action": "answer", "beat": "placement", "response": "5"}).json()
    assert miss["correct"] is False and miss["beat"]["name"] == "build"
    focus = board.post(path, json={"action": "focus", "beat": "build", "target": "example"})
    assert focus.status_code == 200 and focus.json()["focus"] == "example"
    transfer = board.post(path, json={"action": "next", "beat": "build"}).json()
    assert transfer["beat"]["name"] == "transfer"
    result = board.post(path, json={"action": "answer", "beat": "transfer", "response": "15"}).json()
    assert result["correct"] is True and result["beat"] is None
    assert board.post(path, json={"action": "answer", "beat": "transfer", "response": "15"}).status_code == 409
    second = board.post("/api/board/sessions", json={"skill_id": "recursion_call_stack"}).json()
    early = board.post(f"/api/board/sessions/{second['session_id']}/actions",
                       json={"action": "answer", "beat": "placement", "response": "24"}).json()
    assert early["correct"] is True and early["beat"] is None
    assert proof_snapshot() == before
