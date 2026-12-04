"""Luna's persona and catalogue grounding checks for the PS bundle."""

from __future__ import annotations

import json
import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode


ROOT = Path(__file__).resolve().parents[2]
TEST_DB = "funda_test_t188_luna"
_CLIENT = None
_DATA_DIR = None


@lru_cache(maxsize=1)
def _course_codes() -> set[str]:
    codes = set()
    for path in sorted((ROOT / "seed_data" / "kg").glob("*/kg_courses.json")):
        for row in json.loads(path.read_text(encoding="utf-8")):
            code = row.get("course_code") or row.get("id")
            if code:
                codes.add(code)
    return codes


def _client():
    """Keep API state on the lane's dedicated test database, never the demo DB."""
    global _CLIENT, _DATA_DIR
    if _CLIENT is not None:
        return _CLIENT

    db_name = os.environ.get("P1_TEST_DB", TEST_DB)
    if not re.fullmatch(r"funda_test_t188[a-z0-9_]*", db_name):
        raise RuntimeError("persona checks require a funda_test_t188* database")

    base = (os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL")
            or "postgresql://funda:funda@127.0.0.1:5433/funda")
    server = base.rsplit("/", 1)[0]
    test_url = f"{server}/{db_name}"

    import psycopg

    with psycopg.connect(base, autocommit=True, connect_timeout=5) as conn:
        present = conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (db_name,)).fetchone()
        if not present:
            conn.execute(f'CREATE DATABASE "{db_name}"')

    os.environ.update({
        "DATABASE_URL": test_url,
        "P1_DATA_DIR": os.environ.get("P1_DATA_DIR") or tempfile.mkdtemp(prefix="ps-luna-"),
        "FUNDA_TRACING": "off",
        "P1_JOBS_WORKER": "0",
        "LLM_FAKE": "1",
        "LLM_MODEL": "",
        "LLM_API_KEY": "",
        "EMBEDDING_MODEL": "",
    })
    _DATA_DIR = os.environ["P1_DATA_DIR"]

    from fastapi.testclient import TestClient
    from prototype.api import engine, llm
    from prototype.api.main import app

    engine._world = None
    llm._llm, llm._preflight = None, None
    _CLIENT = TestClient(app)
    _CLIENT.__enter__()
    return _CLIENT


def _reset(client) -> None:
    response = client.post("/api/admin/reset")
    if response.status_code != 200:
        raise AssertionError(f"test database reset returned {response.status_code}")


def _journey(client, data: dict) -> dict:
    """Onboard one band through the real API, reusing the shared Journey answer helper."""
    from evals.journey.run import Journey, answer

    goal = data.get("goal")
    if not goal:
        raise AssertionError("a plan-ready goal is required for a persona band check")

    j = Journey(client, goal, data["band"], live=False)
    draft = j._req("post", "/api/onboarding")["id"]
    programme = data["programme"]
    semester = int(data["semester"])
    steps = [
        ("consent", {"adult": True, "store_answers": True}),
        ("who", {"name": "Eval learner"}),
        ("background", {"programme": programme, "semester": semester, "not_passed": [],
                         "cgpa": float(data.get("cgpa", 7.5))}),
        ("goals", {"lead": goal, "others": []}),
    ]
    for step, value in steps:
        result = j._req("patch", f"/api/onboarding/{draft}", {"step": step, "value": value})
        if result.get("next_step") == "sharpen":
            j._req("patch", f"/api/onboarding/{draft}",
                   {"step": "sharpen", "value": {"choice": "keep"}})

    query = urlencode({"semester": semester, "goal_id": goal, "programme": programme})
    offered = client.get(f"/api/onboarding/options?{query}")
    if offered.status_code != 200:
        raise AssertionError(f"onboarding subject options returned {offered.status_code}")
    subjects = offered.json().get("subjects", [])
    band = data["band"]
    claim = {"beginner": None, "intermediate": "a_little", "strong": "comfortable"}[band]
    levels = {row["code"]: claim for row in subjects[:6]} if claim else {}
    j._req("patch", f"/api/onboarding/{draft}", {"step": "claims", "value": {"levels": levels}})

    expected = data.get("diagnostic_correct") or [False, True]
    graded = []
    for index in range(12):
        next_q = j._req("post", f"/api/onboarding/{draft}/check/next")
        if next_q.get("done"):
            break
        question = next_q["question"]
        want = bool(expected[index % len(expected)])
        response = answer(question["item_id"], want, question.get("options"))
        result = j._req("post", f"/api/onboarding/{draft}/check/answer", {
            "item_id": question["item_id"], "response": response,
            "dont_know": response is None, "seconds": 30,
        })
        graded.append(bool(result.get("correct")))

    j._req("patch", f"/api/onboarding/{draft}", {
        "step": "time", "value": {"hours_per_week": float(data["hours_per_week"]),
                                    "session_minutes": 30, "learn_by": ["practice"]},
    })
    j._req("patch", f"/api/onboarding/{draft}", {"step": "voice", "value": {"voice": "brief"}})
    finished = j._req("post", f"/api/onboarding/{draft}/finish")
    sid = finished["student_id"]

    semester_plan = j._req("get", f"/api/students/{sid}/plan/semester")
    week = j._req("get", f"/api/students/{sid}/plan/week")
    today = j._req("get", f"/api/students/{sid}/today?minutes=30")
    model = j._req("get", f"/api/students/{sid}/model")
    courses = sorted({course["code"] for term in semester_plan.get("semesters", [])
                      for course in term.get("courses", [])})
    topics = [block.get("topic") for block in week.get("blocks", []) if block.get("topic")]
    step = today.get("step")
    action = (step or (week.get("outside") or [{}])[0] or
              (week.get("blocks") or [{}])[0])
    proven = {row["topic"] for row in model.get("topics", []) if row.get("state") == "proven"}
    return {
        "action": {"topic": action.get("topic"), "name": action.get("topic_name") or action.get("name")},
        "courses": courses,
        "unknown_courses": sorted(set(courses) - _course_codes()),
        "week_minutes": week.get("minutes"),
        "week_budget_minutes": week.get("budget_minutes"),
        "hours_per_week": float(data["hours_per_week"]),
        "week_topics": topics,
        "proven_topics": sorted(proven),
        "proven_in_week": sorted(proven & set(topics)),
        "graded": graded,
        "claimed_subjects": len(levels),
        "goal_scope": semester_plan.get("goal_scope", {}).get("plan_mode"),
    }


def _sibling_rows(data: dict) -> dict[str, dict]:
    fixture = json.loads((ROOT / "evals" / "ps_bundle" / "fixtures" / "personas.json")
                         .read_text(encoding="utf-8"))
    if data.get("persona"):
        matches = [row["input"] for row in fixture["cases"]
                   if row["input"].get("persona") == data["persona"]]
    else:
        matches = [row["input"] for row in fixture["cases"]
                   if not row["input"].get("persona")
                   and (row["input"].get("goal"), row["input"].get("programme"), row["input"].get("semester"))
                   == (data.get("goal"), data.get("programme"), data.get("semester"))]
    return {row["band"]: row for row in matches}


def persona_band(data: dict) -> tuple[bool, dict]:
    """Check real onboarding, claim/check calibration, catalogue IDs, and the weekly budget."""
    rows = _sibling_rows(data) if data["band"] == "beginner" else {data["band"]: data}
    if data["band"] == "beginner" and "strong" not in rows:
        raise AssertionError("the fixture has no strong sibling for this persona")

    results = {}
    for band in ("beginner", "strong") if data["band"] == "beginner" else (data["band"],):
        case = rows[band]
        client = _client()
        _reset(client)
        results[band] = _journey(client, case)

    current = results[data["band"]]
    hours = current["hours_per_week"]
    weekly_load_ok = (isinstance(current["week_minutes"], (int, float))
                      and current["week_minutes"] <= hours * 60
                      and (current["week_budget_minutes"] or 0) <= hours * 60)
    action_ok = bool(current["action"].get("topic") or current["action"].get("name"))
    graded = current["graded"]
    pattern = data.get("diagnostic_correct") or []
    graded_as_requested = all(value == bool(pattern[i % len(pattern)]) for i, value in enumerate(graded)) if pattern else False
    strong = results.get("strong")
    band_adaptation = True
    strong_skips_proven = True
    if data["band"] == "beginner" and strong:
        band_adaptation = bool(current["action"].get("topic") != strong["action"].get("topic"))
        strong_skips_proven = bool(strong["proven_topics"]) and not strong["proven_in_week"]
    ok = (action_ok and not current["unknown_courses"] and weekly_load_ok and graded_as_requested
          and band_adaptation and strong_skips_proven)
    observed = {"band": data["band"], "action": current["action"], "graded": current["graded"],
                "claimed_subjects": current["claimed_subjects"], "course_count": len(current["courses"]),
                "unknown_courses": current["unknown_courses"], "week_within_budget": weekly_load_ok,
                "hours_per_week": hours,
                "proven_topics": current["proven_topics"], "proven_in_week": current["proven_in_week"],
                "band_action_differs": band_adaptation, "strong_skips_proven": strong_skips_proven}
    return ok, observed


CHECKS = {"persona_band": persona_band}
