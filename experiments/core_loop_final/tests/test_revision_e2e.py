"""End to end: a learner's proven skills, an exam timetable and the revision plan, on real Postgres.

Each test gets its own schema (as tests/test_pg.py). The knowledge graph (kg_* tables) lives in public and is read
through the planner's KG view. Skips when no Postgres is reachable. URL: CORE_LOOP_TEST_DB, else DATABASE_URL, else
the local dev database on port 5434.
"""

import os
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

psycopg = pytest.importorskip("psycopg")

from psycopg.rows import tuple_row  # noqa: E402

from experiments.core_loop_final.core import AnswerEvent, Item  # noqa: E402
from experiments.core_loop_final.engine import CoreLoop  # noqa: E402
from experiments.core_loop_final.planner.store import KG  # noqa: E402
from experiments.core_loop_final.revision import Exam, course_topics  # noqa: E402
from experiments.core_loop_final.store import PgStore, connect  # noqa: E402

URL = os.environ.get("CORE_LOOP_TEST_DB") or os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5434/funda"
LEARNER = "e2e"
NOW = datetime(2026, 12, 1, 8, tzinfo=UTC)
TODAY = date(2026, 12, 1)
AVAILABLE = 240
PROVEN_SKILLS = 6
PROOF_START = datetime(2026, 11, 1, 9, tzinfo=UTC)


def bank(skill):
    out = [Item(f"{skill}p{i}", skill, f"{skill}f{i % 4}", "numeric", None, 1 + i % 10) for i in range(16)]
    return out + [Item(f"{skill}h{i}", skill, f"{skill}hf{i}", "numeric", None, 5, "holdout") for i in range(6)]


def prove(loop, skill, at, tag):
    """Answer correctly, two minutes apart, until the engine says the skill is proven. Returns the time reached."""
    n = 0
    while loop.state(LEARNER, skill, at)["status"] != "proven":
        d = loop.next_question(LEARNER, skill, at)
        assert d.item_id is not None, d.reason
        loop.record_answer(AnswerEvent(f"{tag}-{n}", LEARNER, skill, d.item_id, at, d.mode, True, True,
                                       active_ms=20000))
        n += 1
        at += timedelta(minutes=2)
        assert n < 60, f"{skill} never became proven"
    return at


@pytest.fixture
def env():
    try:
        conn = connect(URL)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres at {URL.split('@')[-1]}: {exc}")
    schema = f"revE2E_{uuid.uuid4().hex[:10]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}, public")
    conn.commit()
    store = PgStore(conn)
    store.migrate()
    kg_conn = psycopg.connect(URL, row_factory=tuple_row)  # KG reads tuples; search_path is public
    try:
        kg = KG(kg_conn)
        courses = [c for c, _ in kg_conn.execute(
            """SELECT c.course_id, count(DISTINCT k.canonical) FROM kg_node_courses c
               JOIN kg_skill_canonical k ON c.node_id = k.skill
               GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 3""").fetchall()]
        assert len(courses) == 3, "the KG needs three courses that teach skills"
        yield {"conn": conn, "store": store, "kg": kg, "kg_conn": kg_conn, "courses": courses,
               "topics": lambda ids: course_topics(kg, ids)}
    finally:
        kg_conn.close()
        conn.rollback()
        conn.execute(f"DROP SCHEMA {schema} CASCADE")
        conn.commit()
        conn.close()


@pytest.fixture
def scenario(env):
    """Six skills of the first course proven on different days; the rest untouched. Three exams, target A."""
    store, kg, courses = env["store"], env["kg"], env["courses"]
    loop = CoreLoop(store)
    course_skills = list(kg.course_skills(courses[0]))
    assert len(course_skills) >= PROVEN_SKILLS, "first course needs at least six skills"
    proven = course_skills[:PROVEN_SKILLS]
    items = []
    for sk in proven:
        items += bank(sk)
    loop.register_items(items)
    for k, sk in enumerate(proven):
        prove(loop, sk, PROOF_START + timedelta(days=5 * k), f"{sk}")
    exams = [
        Exam(id=f"x{i}", course_id=c, starts_at=datetime(2026, 12, 8 + 2 * i, 9, tzinfo=UTC),
             ends_at=datetime(2026, 12, 8 + 2 * i, 12, tzinfo=UTC))
        for i, c in enumerate(courses)
    ]
    saved = loop.save_exam_timetable(LEARNER, exams, "A", NOW, known_courses=set(courses))
    assert saved is not None
    store.conn.commit()
    return {**env, "loop": loop, "exams": exams, "proven": set(proven)}


def _plan(s, **kw):
    avail = {TODAY + timedelta(days=i): AVAILABLE for i in range(0, 12)}
    return s["loop"].revision_plan_for(LEARNER, NOW, s["topics"], availability=avail, prereqs_fn=s["kg"].prereqs,
                                       **kw)


def test_proven_skills_are_proven(scenario):
    loop = scenario["loop"]
    for sk in scenario["proven"]:
        assert loop.state(LEARNER, sk, NOW)["status"] == "proven", sk


def test_every_exam_covers_its_course_exactly(scenario):
    plan = _plan(scenario)
    assert [e["exam_id"] for e in plan["exams"]] == [x.id for x in scenario["exams"]]
    for ex, out in zip(scenario["exams"], plan["exams"], strict=True):
        t = out["topics"]
        covered = sorted(t["learn"] + t["revise"] + t["safe"])
        assert len(covered) == len(set(covered)), "a skill sits in two groups"
        assert covered == sorted(scenario["kg"].course_skills(ex.course_id)), ex.id


def test_proven_skills_are_never_learn(scenario):
    plan = _plan(scenario)
    for out in plan["exams"]:
        assert not set(out["topics"]["learn"]) & scenario["proven"], out["exam_id"]


def test_no_session_on_or_after_its_exam(scenario):
    plan = _plan(scenario)
    exam_day = {e["exam_id"]: date.fromisoformat(e["starts_at"][:10]) for e in plan["exams"]}
    for day in plan["days"]:
        d = date.fromisoformat(day["date"])
        for s in day["sessions"]:
            assert d < exam_day[s["exam_id"]], (day["date"], s)


def test_daily_minutes_fit_after_exam_time(scenario):
    plan = _plan(scenario)
    for day in plan["days"]:
        assert day["available_minutes"] == AVAILABLE
        assert day["planned_minutes"] == sum(s["minutes"] for s in day["sessions"])
        assert day["planned_minutes"] <= max(0, day["available_minutes"] - day["exam_minutes"]), day["date"]


def test_every_learn_and_revise_topic_is_placed_or_unplaced(scenario):
    plan = _plan(scenario)
    for out in plan["exams"]:
        eid = out["exam_id"]
        placed = {(s["skill_id"], s["kind"]) for day in plan["days"] for s in day["sessions"]
                  if s["exam_id"] == eid}
        unplaced = {(u["skill_id"], u["kind"]) for u in out["unplaced"]}
        for kind, group in (("learn", "learn"), ("revise", "revise")):
            for sk in out["topics"][group]:
                assert (sk, kind) in placed or (sk, kind) in unplaced, (eid, sk, kind)


def test_prerequisites_come_first_within_an_exam(scenario):
    plan = _plan(scenario)
    kg = scenario["kg"]
    for out in plan["exams"]:
        eid = out["exam_id"]
        learn_day = {}
        for day in plan["days"]:
            for s in day["sessions"]:
                if s["exam_id"] == eid and s["kind"] == "learn":
                    learn_day.setdefault(s["skill_id"], date.fromisoformat(day["date"]))
        for sk, d in learn_day.items():
            for pre in kg.prereqs(sk):
                if pre in learn_day:
                    assert learn_day[pre] <= d, (eid, pre, sk)


def test_today_is_the_first_day(scenario):
    plan = _plan(scenario)
    assert plan["today"] == plan["days"][0]["sessions"]
    assert plan["days"][0]["date"] == TODAY.isoformat()


def test_lower_target_plans_no_more_minutes(scenario):
    a = _plan(scenario, target_grade="A")
    c = _plan(scenario, target_grade="C")
    assert c["target_grade"] == "C"
    total = lambda p: sum(d["planned_minutes"] for d in p["days"])  # noqa: E731
    assert total(c) <= total(a)


def test_plan_is_deterministic(scenario):
    assert _plan(scenario) == _plan(scenario)
