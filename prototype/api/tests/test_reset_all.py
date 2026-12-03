"""T153 (DECISIONS Reset-1): one reset returns the whole system to the initial seed. After admin edits (profile, score,
course, question), course changes (a new course, changed course data, new material) and a chat that saves a memory,
a reset gives the same row counts, the same catalogue and the same plan for every seed student as a fresh reset.
Offline, no model."""

from __future__ import annotations

import hashlib
import json

from psycopg import sql

from evals.privacy.run import live_plux_memory, remember_plux
from prototype.api import db, kg_read
from prototype.api.engine import world
from prototype.api.engine2 import shadow
from prototype.api.plux.ledger import DEFAULT as plux_ledger

SID = "S026"
API = "/api/admin/course-changes"
CHANGES = ("1-new-course", "3-change-course-data", "4-add-material")
EDITED_COURSE = "CSX06"  # example 3 changes it; the admin course edit below picks another course


def _tables() -> list[tuple[str, str]]:
    """Every table a reset owns: app (p1_), engine2 (p2_), the bank and retrieval logs, `engine`, `llm`, catalogue."""
    with db.cursor() as cur:
        cur.execute("""SELECT schemaname, tablename FROM pg_tables
                       WHERE (schemaname = 'public' AND (tablename LIKE 'p1\\_%%' OR tablename LIKE 'p2\\_%%'
                              OR tablename LIKE 'kg\\_%%' OR tablename = ANY(%s) OR tablename = 'documents'))
                          OR schemaname IN ('engine', 'llm')
                       ORDER BY schemaname, tablename""", (list(db.OTHER_TABLES),))
        return [(r["schemaname"], r["tablename"]) for r in cur.fetchall()]


def _counts() -> dict[str, int]:
    shadow.flush()  # a queued engine2 submit writes p2_* rows later: count after it lands
    out = {}
    with db.cursor() as cur:
        for schema, table in _tables():
            if table in ("p1_request_perf", "llm_token_ratio"):
                continue  # request timing is written by this test's own requests; the token ratio is no student data and stays
            cur.execute(sql.SQL("SELECT count(*) AS n FROM {}").format(sql.Identifier(schema, table)))
            out[f"{schema}.{table}"] = cur.fetchone()["n"]
    return out


def _catalogue() -> dict[str, str]:
    """A hash of the catalogue rows a change or an edit rewrites in place (counts miss a rename or new credits)."""
    queries = {
        "courses": "SELECT md5(string_agg(concat_ws('|', id, name, credits, semester, course_type, programmes::text), ',' ORDER BY id)) AS h FROM kg_courses",
        "edges": "SELECT md5(string_agg(concat_ws('|', src, dst, type, w), ',' ORDER BY src, dst, type)) AS h FROM kg_edges",
        "topics": "SELECT md5(string_agg(concat_ws('|', id, name), ',' ORDER BY id)) AS h FROM kg_topics",
        "skills": "SELECT md5(string_agg(concat_ws('|', id, name), ',' ORDER BY id)) AS h FROM kg_skills",
        "questions": "SELECT md5(string_agg(concat_ws('|', id, question_text), ',' ORDER BY id)) AS h FROM kg_questions",
        "documents": "SELECT md5(string_agg(sha256, ',' ORDER BY sha256)) AS h FROM documents",
    }
    with db.cursor() as cur:
        out = {}
        for k, q in queries.items():
            cur.execute(q)
            out[k] = cur.fetchone()["h"]
    return out


def _plans() -> dict[str, str]:
    w = world()
    return {sid: hashlib.sha256(json.dumps(w.latest(sid), sort_keys=True, default=str).encode()).hexdigest()
            for sid in w.seed_ids}


def _scalar(q: str, args: tuple = ()) -> int:
    with db.cursor() as cur:
        cur.execute(q, args)
        return cur.fetchone()["n"]


def _course_in_plan(w) -> dict:
    codes = [c for cs in w.store.latest_plan(SID)[1].get("semesters", {}).values() for c in cs]
    with db.cursor() as cur:
        for c in codes:
            if c != EDITED_COURSE and c in w.buddy.kg.courses:
                cur.execute("SELECT course_code, credits FROM kg_courses WHERE course_code = %s", (c,))
                r = cur.fetchone()
                if r:
                    return r
    raise AssertionError("no catalogue course in the plan")


def _question_in_plan(w) -> str:
    for b in w.store.latest_plan(SID)[1]["week"]["blocks"]:
        for it in b["items"]:
            qid = kg_read.question_id(it["id"])
            k = kg_read.key_for(qid)
            if k and it["activity"] == "quiz_item":
                return qid
    raise AssertionError("no question in the week")


def _dirty(client) -> None:
    """Everything a judge case changes: admin edits, course changes, history, a chat with a memory."""
    w = world()
    old = w.profile(SID)
    goal = next(g for g in w.buddy.kg.goals if g != old.goal_id and w.buddy.kg.goals[g].targets)
    assert client.patch(f"/api/admin/edit/student/{SID}", json={"goal_id": goal}).status_code == 200
    assert client.post(f"/api/sim/{SID}/week", json={"quality": "mixed"}).status_code == 200
    event = world().store.events(SID)[0]
    score = 0.0 if event.raw_score >= 50 else 100.0
    r = client.post("/api/admin/edit/score", json={"student_id": SID, "event_id": event.event_id, "score": score})
    assert r.status_code == 200, r.text
    w = world()
    course = _course_in_plan(w)
    r = client.patch(f"/api/admin/edit/course/{course['course_code']}", json={"credits": float(course["credits"]) + 3})
    assert r.status_code == 200, r.text
    r = client.patch(f"/api/admin/edit/question/{_question_in_plan(w)}", json={"retired": True})
    assert r.status_code == 200, r.text
    examples = client.get(API + "/examples").json()
    for name in CHANGES:
        r = client.post(API + "/apply", json=examples[name])
        assert r.status_code == 200 and "id" in r.json(), r.text
    chat = client.post("/api/professor/turn", json={"student_id": SID, "text": "remember that I revise on the metro"})
    assert chat.status_code == 200 and chat.json().get("memory_saved"), chat.text


def _on_test_db() -> None:
    """db.cursor keeps one connection per thread: one opened before the client fixture points at the dev database."""
    import os

    with db.cursor() as cur:
        cur.execute("SELECT current_database() AS d")
        assert cur.fetchone()["d"] == os.environ.get("P1_TEST_DB", "funda_test")


def test_every_p1_and_p2_table_has_a_reset_rule(client):
    """A new p1_/p2_ table must be placed in one reset group (db.py), or a reset silently keeps it."""
    _on_test_db()
    placed = set(db.P1_TABLES) | set(db.ADMIN_TABLES) | set(db.P1_KEPT) | set(db.P2_TABLES)
    with db.cursor() as cur:
        cur.execute(r"SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND (tablename LIKE 'p1\_%' OR tablename LIKE 'p2\_%')")
        unplaced = sorted({r["tablename"] for r in cur.fetchall()} - placed)
    assert not unplaced, f"place these in a reset group in db.py: {unplaced}"


def test_reset_after_edits_changes_and_a_chat_equals_a_fresh_seed(client, monkeypatch):
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    monkeypatch.setenv("PLUX_LANES_L", "0")
    _on_test_db()
    assert client.post("/api/admin/reset").status_code == 200
    fresh_counts, fresh_catalogue, fresh_plans = _counts(), _catalogue(), _plans()
    seed_credits = {c: k.credits for c, k in world().buddy.kg.courses.items()}

    _dirty(client)
    plux = remember_plux(client, SID, "resetquill")
    assert plux["status"] == 200 and not plux["fallback"] and live_plux_memory(SID, "resetquill")
    dirty_counts, dirty_catalogue, dirty_plans = _counts(), _catalogue(), _plans()
    changed = {k for k in fresh_counts if dirty_counts.get(k) != fresh_counts[k]}
    # the case really changed the stores the reset must restore, or equality below proves nothing
    assert "CSX90" in world().buddy.kg.courses  # apply's follow-up reloaded the planner with the new course
    for table in ("public.p1_course_changes", "public.p1_admin_edits", "public.p1_turns", "public.p1_memory_log",
                  "public.kg_nodes", "public.documents", "engine.evidence_log", "engine.plan_versions"):
        assert table in changed, f"{table} did not change: {sorted(changed)}"
    assert dirty_catalogue["courses"] != fresh_catalogue["courses"]
    assert dirty_catalogue["topics"] != fresh_catalogue["topics"]
    assert dirty_plans[SID] != fresh_plans[SID]

    r = client.post("/api/admin/reset")
    assert r.status_code == 200 and len(r.json()["course_changes_undone"]) == len(CHANGES), r.text
    assert not live_plux_memory(SID, "resetquill")
    assert not plux_ledger.rows
    after = _counts()
    assert {k: (fresh_counts[k], after.get(k)) for k in fresh_counts if after.get(k) != fresh_counts[k]} == {}
    assert after == fresh_counts
    assert _catalogue() == fresh_catalogue
    assert _plans() == fresh_plans
    # the planner's in-memory credits are the seed's: Buddy._seed must not keep the admin credits edit
    assert {c: k.credits for c, k in world().buddy.kg.courses.items()} == seed_credits
    # a second reset is a no-op on every anchor
    assert client.post("/api/admin/reset").status_code == 200
    assert _counts() == fresh_counts and _catalogue() == fresh_catalogue and _plans() == fresh_plans

    # anchors that don't lean on the earlier reset: the logs a reset must empty are empty
    for q in ("SELECT count(*) AS n FROM p1_course_changes", "SELECT count(*) AS n FROM p1_admin_edits",
              "SELECT count(*) AS n FROM p1_retired_questions", "SELECT count(*) AS n FROM p1_turns",
              "SELECT count(*) AS n FROM documents WHERE bucket IN ('admin_change', 'admin_upload')",
              "SELECT count(*) AS n FROM kg_nodes WHERE origin = 'upload'", "SELECT count(*) AS n FROM llm.llm_calls",
              "SELECT count(*) AS n FROM p2_answer_log", "SELECT count(*) AS n FROM question_seen"):
        table = q.split(" FROM ")[1].split()[0]
        schema, _, name = table.rpartition(".")
        if _scalar("SELECT count(*) AS n FROM pg_tables WHERE tablename = %s AND schemaname = %s", (name, schema or "public")):
            assert _scalar(q) == 0, q
    # the planner's catalogue in memory is the seed's too, not only Postgres
    assert "CSX90" not in world().buddy.kg.courses and "CSX90" not in world().kg.courses
