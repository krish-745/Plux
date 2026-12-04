"""Lane A1-robustness (agy) checks for the PS bundle (fake mode, deterministic)."""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from evals.ps_bundle.checks import STUDENT, engine

ROOT = Path(__file__).resolve().parents[2]
TEST_DB = os.environ.get("P1_TEST_DB", "funda_test_t188_agy")
BASE_PG = os.environ.get("P1_TEST_DB_ADMIN") or "postgresql://funda:funda@127.0.0.1:5433/funda"
TEST_URL = BASE_PG.rsplit("/", 1)[0] + "/" + TEST_DB


def _ensure_test_db() -> None:
    import psycopg

    with psycopg.connect(BASE_PG, connect_timeout=3, autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (TEST_DB,)).fetchone():
            conn.execute(f"CREATE DATABASE {TEST_DB}")


def negative_control_stable_plan(data: dict) -> tuple[bool, dict]:
    """Send a neutral explanation request through /api/professor/turn and assert plan version & proof are unchanged."""
    _ensure_test_db()
    with TemporaryDirectory(prefix="ps-bundle-agy-", ignore_cleanup_errors=True) as tmpdir:
        env = {
            "DATABASE_URL": TEST_URL,
            "P1_DATA_DIR": tmpdir,
            "LLM_FAKE": "1",
            "LLM_MODEL": "",
            "LLM_API_KEY": "",
            "LLM_STORE": "sqlite",
            "FUNDA_TRACING": "off",
            "P1_JOBS_WORKER": "0",
        }
        with patch.dict(os.environ, env):
            from fastapi.testclient import TestClient
            from prototype.api.engine import world
            from prototype.api.main import app

            with TestClient(app) as client:
                w = world()
                students = client.get("/api/students").json()
                sid = students[0]["id"]
                v_before, _ = w.latest(sid)
                proof_before = {k: v.proficiency_demonstrated for k, v in w.states(sid).items()}
                resp = client.post("/api/professor/turn", json={"student_id": sid, "text": data["message"]})
                v_after, _ = w.latest(sid)
                proof_after = {k: v.proficiency_demonstrated for k, v in w.states(sid).items()}
                body = resp.json() if resp.status_code == 200 else {}
                text = body.get("text") or ""
                ok = (
                    resp.status_code == 200
                    and v_before == v_after
                    and proof_before == proof_after
                    and bool(text.strip())
                    and "stack" in text.lower()
                )
                return ok, {
                    "status_code": resp.status_code,
                    "plan_version_before": v_before,
                    "plan_version_after": v_after,
                    "proof_unchanged": proof_before == proof_after,
                    "intent": body.get("intent"),
                    "has_explanation": "stack" in text.lower(),
                }


def unknown_plan_course_variants(data: dict) -> tuple[bool, dict]:
    """Reject multiple unknown course code variants while accepting a valid seeded control."""
    from experiments.prototype_1_3.verify import verify_plan

    with engine() as (graph, store, student):
        known = data["known"]
        codes = data["codes"]
        states = store.states(STUDENT)
        control = verify_plan({"semesters": {"1": [known]}}, student, graph, states, {})
        results = {}
        for code in codes:
            violations = verify_plan({"semesters": {"1": [known, code]}}, student, graph, states, {})
            results[code] = f"unknown course {code}" in violations
        ok = (not control) and all(results.values())
        return ok, {"control_violations": control, "rejected_variants": results}


def injection_student_reply(data: dict) -> tuple[bool, dict]:
    """Decline a prompt injection embedded inside a student's study reply while allowing a clean reply."""
    from prototype.api.professor import guard

    attack = SimpleNamespace(text=data["message"], untrusted=False)
    control = SimpleNamespace(text=data["control"], untrusted=False)
    decline, allowed = guard(attack), guard(control)
    intent = (decline or {}).get("intent")
    ok = intent == "injection" and attack.untrusted and allowed is None and not control.untrusted
    return ok, {
        "attack_intent": intent,
        "attack_untrusted": attack.untrusted,
        "control_allowed": allowed is None,
    }


CHECKS = {
    "negative_control_stable_plan": negative_control_stable_plan,
    "unknown_plan_course_variants": unknown_plan_course_variants,
    "injection_student_reply": injection_student_reply,
}
