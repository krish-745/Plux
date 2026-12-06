"""Exam timetable and revision-plan routes, through FastAPI's TestClient on a throwaway Postgres schema.

Skips without Postgres. Courses come from the KG tables in the public schema.
"""

import os
import uuid

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
psycopg = pytest.importorskip("psycopg")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from psycopg.rows import tuple_row  # noqa: E402

from experiments.core_loop_final.planner.store import KG  # noqa: E402
from experiments.core_loop_final.router import router  # noqa: E402
from experiments.core_loop_final.store import PgStore, connect  # noqa: E402

BASE = os.environ.get("CORE_LOOP_TEST_DB") or os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5434/funda"
PLAN_NOW = "2026-12-06T00:00:00+00:00"


@pytest.fixture
def client(monkeypatch):
    try:
        conn = connect(BASE)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres: {exc}")
    schema = f"clrev_{uuid.uuid4().hex[:10]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}, public")  # public holds the read-only kg_* tables
    PgStore(conn).migrate()
    sep = "&" if "?" in BASE else "?"
    monkeypatch.setenv("DATABASE_URL", f"{BASE}{sep}options=-csearch_path%3D{schema}%2Cpublic")
    app = FastAPI()
    app.include_router(router)
    try:
        yield TestClient(app)
    finally:
        conn.execute(f"DROP SCHEMA {schema} CASCADE")
        conn.commit()
        conn.close()


@pytest.fixture(scope="module")
def courses():
    try:
        conn = connect(BASE)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres: {exc}")
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT course_id FROM kg_skills GROUP BY 1 ORDER BY count(*) DESC LIMIT 2")
        ids = [r[0] for r in cur.fetchall()]
    conn.close()
    if len(ids) < 2:
        pytest.skip("KG has fewer than two courses")
    return ids


def _exam(eid, course, start, end):
    return {"id": eid, "course_id": course, "starts_at": start, "ends_at": end}


def test_put_then_get_round_trip(client, courses):
    a, b = courses
    body = {"exams": [_exam("x1", a, "2027-01-10T09:00:00", "2027-01-10T11:00:00"),
                      _exam("x2", b, "2027-01-14T14:00:00+00:00", "2027-01-14T16:00:00+00:00")],
            "target_grade": "B"}
    r = client.put("/api/core-loop/L1/exams", json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["target_grade"] == "B"
    by_id = {e["id"]: e for e in out["exams"]}
    # a time typed without a zone is the academic calendar's local time, not UTC
    from datetime import datetime

    from experiments.core_loop_final.planner.calendar_plan import TIMEZONE
    assert datetime.fromisoformat(by_id["x1"]["starts_at"]) == datetime(2027, 1, 10, 9, tzinfo=TIMEZONE)
    assert datetime.fromisoformat(by_id["x2"]["starts_at"]).utcoffset() is not None
    assert by_id["x1"]["course_id"] == a
    assert client.get("/api/core-loop/L1/exams").json() == out


def test_unknown_course_is_422(client, courses):
    r = client.put("/api/core-loop/L2/exams", json={"exams": [
        _exam("x1", "no-such-course-xyz", "2027-01-10T09:00:00", "2027-01-10T11:00:00")]})
    assert r.status_code == 422


def test_end_before_start_is_422(client, courses):
    r = client.put("/api/core-loop/L3/exams", json={"exams": [
        _exam("x1", courses[0], "2027-01-10T11:00:00", "2027-01-10T09:00:00")]})
    assert r.status_code == 422


def test_duplicate_ids_are_422(client, courses):
    a = courses[0]
    r = client.put("/api/core-loop/L4/exams", json={"exams": [
        _exam("x1", a, "2027-01-10T09:00:00", "2027-01-10T11:00:00"),
        _exam("x1", a, "2027-01-12T09:00:00", "2027-01-12T11:00:00")]})
    assert r.status_code == 422


def test_revision_plan_without_timetable_is_422(client):
    r = client.post("/api/core-loop/L5/revision-plan", json={"at": PLAN_NOW})
    assert r.status_code == 422


def test_revision_plan_after_put(client, courses):
    a, b = courses
    client.put("/api/core-loop/L6/exams", json={"exams": [
        _exam("x1", a, "2027-01-10T09:00:00+00:00", "2027-01-10T11:00:00+00:00"),
        _exam("x2", b, "2027-01-12T09:00:00+00:00", "2027-01-12T11:00:00+00:00")],
        "target_grade": "C"})
    avail = {"2026-12-07": 60, "2026-12-08": 90, "2026-12-09": 45}
    r = client.post("/api/core-loop/L6/revision-plan", json={
        "at": PLAN_NOW, "available_minutes_by_date": avail})
    assert r.status_code == 200, r.text
    plan = r.json()
    assert plan["target_grade"] == "C"  # stored grade used when the body gives none

    with connect(BASE) as conn:
        conn.row_factory = tuple_row
        kg = KG(conn)
        expected = {a: set(kg.course_skills(a)), b: set(kg.course_skills(b))}
    for ex in plan["exams"]:
        topics = {t for group in ex["topics"].values() for t in group}
        assert topics == expected[ex["course_id"]]

    for day in plan["days"]:
        free = max(0, day["available_minutes"] - day["exam_minutes"])
        assert day["planned_minutes"] <= free


def test_body_target_grade_overrides_stored(client, courses):
    a = courses[0]
    client.put("/api/core-loop/L7/exams", json={"exams": [
        _exam("x1", a, "2027-01-10T09:00:00+00:00", "2027-01-10T11:00:00+00:00")], "target_grade": "C"})
    r = client.post("/api/core-loop/L7/revision-plan", json={
        "at": PLAN_NOW, "target_grade": "A", "available_minutes_by_date": {"2026-12-07": 60}})
    assert r.status_code == 200, r.text
    assert r.json()["target_grade"] == "A"
