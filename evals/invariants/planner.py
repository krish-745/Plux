"""Planner harness helpers for evals/invariants (FAKE MODE ONLY, no outbound network calls)."""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

import psycopg
import yaml

ROOT = Path(__file__).resolve().parents[2]
STUDENTS_ROOT = ROOT / "evals" / "students"
COHORT150_ROOT = STUDENTS_ROOT / "cohort150"
DEFAULT_DB_ADMIN = "postgresql://funda:funda@127.0.0.1:5433/funda"
DEFAULT_TEST_DB = "funda_test_inv"


def ensure_fake_env() -> str:
    """Enforce fake mode and configure Postgres to use P1_TEST_DB (default funda_test_inv)."""
    os.environ["LLM_FAKE"] = "1"
    os.environ["LLM_API_KEY"] = ""
    os.environ["FUNDA_TRACING"] = "off"
    for k in [k for k in os.environ if k.startswith("LANGFUSE_")]:
        del os.environ[k]

    base = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL") or DEFAULT_DB_ADMIN
    dbname = os.environ.get("P1_TEST_DB", DEFAULT_TEST_DB)
    if not re.fullmatch(r"[a-z_0-9]+", dbname) or dbname == "funda":
        raise RuntimeError(f"P1_TEST_DB must be a scratch database name, never 'funda' (got {dbname!r})")

    with psycopg.connect(base, autocommit=True, connect_timeout=5) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (dbname,)).fetchone():
            conn.execute(f'CREATE DATABASE "{dbname}"')

    url = base.rsplit("/", 1)[0] + "/" + dbname
    os.environ["DATABASE_URL"] = url
    if not os.environ.get("P1_DATA_DIR"):
        os.environ["P1_DATA_DIR"] = tempfile.mkdtemp(prefix="funda-inv-")
    return url


def load_world() -> tuple:
    """Ensure the test Postgres DB is migrated/seeded and return (kg, c2l) with programmes installed."""
    ensure_fake_env()
    from experiments.prototype_1_3 import settings as engine_settings
    from prototype.api import db, pg_graph, programmes
    from prototype.api.engine import index_resources

    db.ensure_ready()
    engine_settings.use("d017")
    programmes.install()
    kg, c2l = pg_graph.make_world()
    index_resources(kg)
    return kg, c2l


def make_cached_store(kg):
    """In-memory Store with the same read-through belief cache as P1Store (no planner behaviour change)."""
    from experiments.prototype_1_3.event_store import Store
    from experiments.prototype_1_3.schemas import Calibration

    class _CachedStore(Store):
        def __init__(self) -> None:
            self._cache: dict[str, dict] = {}
            super().__init__(kg, Calibration(), path=":memory:")

        def _write_states(self, student_id: str, states: dict) -> None:
            super()._write_states(student_id, states)
            self._cache[student_id] = dict(states)

        def states(self, student_id: str) -> dict:
            if student_id not in self._cache:
                self._cache[student_id] = super().states(student_id)
            return dict(self._cache[student_id])

    return _CachedStore()


def make_buddy(kg):
    """Build a fresh independent (store, buddy) pair with llm=None."""
    from experiments.prototype_1_3.orchestrator import Buddy
    from experiments.prototype_1_3.rules import REAL_RULES

    store = make_cached_store(kg)
    buddy = Buddy(store, rules=dict(REAL_RULES), llm=None)
    return store, buddy


def to_profile_dict(raw: dict, kg, c2l: dict[str, list[str]]) -> dict:
    """Convert any v1 or cohort150 visible profile dict to a StudentProfile dict."""
    from experiments.prototype_1_3 import realdata as R

    p = dict(raw)
    gt = p["goal"]["type"]
    if gt not in R.TYPE_GOAL:
        # data_analytics maps to the AI journey in cohort150.py; other unmapped/out-of-scope goals use an empty-target goal
        mapped = "ai_engineer" if gt == "data_analytics" else "higher_studies"
        p = {**p, "goal": {**p["goal"], "type": mapped}}
    if p["constraints"]["hours_per_week"]["value"] is None:
        p = {
            **p,
            "constraints": {
                **p["constraints"],
                "hours_per_week": {**p["constraints"]["hours_per_week"], "value": 0},
            },
        }
    return R.profile_dict(p, kg, c2l)


def canonical_plan_bytes(plan: dict) -> bytes:
    """Deterministic UTF-8 byte serialization of a plan dict."""
    return json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("utf-8")


def plan_once(buddy, store, prof_dict: dict) -> bytes:
    """Add student to store, run initial_plan, and return canonical plan bytes."""
    from experiments.prototype_1_3.schemas import StudentProfile

    sid = prof_dict["student_id"]
    store.add_student(StudentProfile(**prof_dict))
    buddy.initial_plan(sid)
    _, plan = store.latest_plan(sid)
    return canonical_plan_bytes(plan)


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def cohort_paths() -> tuple[list[Path], list[Path]]:
    """Return (dev_paths, heldout_paths) sorted deterministically."""
    dev = (
        sorted((STUDENTS_ROOT / "profiles").glob("*.yaml"))
        + sorted((STUDENTS_ROOT / "named").glob("*.yaml"))
        + sorted((COHORT150_ROOT / "profiles").glob("*.yaml"))
        + sorted((COHORT150_ROOT / "named").glob("*.yaml"))
    )
    heldout_dir = COHORT150_ROOT / ".heldout"
    heldout = sorted(heldout_dir.glob("*.yaml")) if heldout_dir.is_dir() else []
    return dev, heldout
