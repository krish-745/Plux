"""R4: `sources` on every route the plan lists, and the past-papers route (L8), the course-facts reply (L6)."""

from __future__ import annotations

from prototype.api import db, retrieve
from prototype.api.tests.test_onboarding import PROGRAMME, _right  # noqa: F401  (the helpers play a student who knows the key)

KEYS = {"kind", "label", "course_code", "exam", "year", "number", "pages", "url", "licence", "graph", "recorded", "from", "doc_sha"}


def _ok(srcs):
    assert isinstance(srcs, list) and srcs
    for s in srcs:
        assert set(s) == KEYS
        assert s["recorded"] or s["label"] != ""


def test_plan_items_and_blocks_carry_sources(client):
    wk = client.get("/api/students/S028/plan/week").json()
    assert wk["blocks"]
    for b in wk["blocks"]:
        assert isinstance(b["sources"], list)
        for it in b["items"]:
            _ok(it["sources"])
    assert any(b["sources"] for b in wk["blocks"])


def test_practise_items_and_reveal_carry_sources_and_never_the_answer(client):
    b = client.get("/api/students/S028/today").json()["step"]["topic"]
    qs = client.get(f"/api/students/S028/blocks/{b}").json()["questions"]
    assert qs
    for q in qs:
        _ok(q["sources"])
    r = client.post(f"/api/students/S028/blocks/{b}/answers",
                    json={"answers": [{"item_id": qs[0]["item_id"], "response": 0, "seconds": 3, "shown": True}]}).json()
    _ok(r["results"][0]["sources"])


def test_onboarding_check_next_and_answer_carry_sources(client):
    from prototype.api.tests.test_onboarding import _start

    d = _start(client, claims={})
    q = client.post(f"/api/onboarding/{d}/check/next").json()
    if q["done"]:
        return  # nothing to check for this profile; the routes are covered where a claim exists
    _ok(q["question"]["sources"])
    a = client.post(f"/api/onboarding/{d}/check/answer",
                    json={"item_id": q["question"]["item_id"], "dont_know": True, "seconds": 2}).json()
    _ok(a["sources"])


def test_past_papers_route_lists_questions_with_exam_and_year(client):
    r = client.get("/api/topics/dfs/past-papers").json()
    assert r["questions"]
    for q in r["questions"]:
        assert q["source"] in ("pyq", "tutorial", "assignment")
        s = q["sources"][0]
        assert s["recorded"] and s["number"]
    assert any(q["sources"][0]["exam"] and q["sources"][0]["year"] for q in r["questions"])
    assert client.get("/api/topics/not_a_topic/past-papers").status_code == 404


def test_economics_seed_serves_its_notes_and_past_papers(client):
    assert db.graph_loaded("econ")
    graphs = retrieve.graphs_for({"programme": "BS in Economics"})
    assert graphs == ["econ"]
    assert retrieve.visible(graphs[0]) == ("econ", "common")
    assert retrieve.graphs_for({"programme": "econ", "goal_id": "GOAL_AI"}) == ["econ", "cs"]

    skill = "nash_equilibrium"
    assert retrieve.find_skill(graphs, "Nash") == skill
    notes = retrieve.skill_materials(graphs[0], skill, text_chars=100)["notes"]
    assert notes and all(note["graph"] == "econ" and note["text"] for note in notes)
    assert any(source["recorded"] and source["course_code"] == "HSX41" and source["pages"] and source["doc_sha"]
               for note in notes for source in note["sources"])
    assert retrieve.skill_materials("cs", skill)["notes"] == []

    response = client.get("/api/topics/india_national_income/past-papers", params={"limit": 20})
    assert response.status_code == 200
    questions = response.json()["questions"]
    assert questions and all(source["graph"] == "econ" for question in questions for source in question["sources"])
    assert any(question["source"] == "pyq" and source["recorded"] and source["doc_sha"]
               and source["exam"] == "ESE" and source["year"] == 2025
               for question in questions for source in question["sources"])


def test_professor_course_fact_and_past_paper_replies_carry_sources(client):
    r = client.post("/api/professor/turn", json={"student_id": "S028", "session_id": "s", "text": "how many credits is DSA"}).json()
    assert r["intent"] == "course_facts" and "credits" in r["text"]
    assert r["sources"][0]["label"].startswith("Course catalogue")
    r = client.post("/api/professor/turn", json={"student_id": "S028", "session_id": "s", "text": "any past papers on binary trees?"}).json()
    assert r["intent"] == "past_questions" and r["sources"]
    r = client.post("/api/professor/turn", json={"student_id": "S028", "session_id": "s", "text": "explain depth first search"}).json()
    assert r["sources"], "an explanation cites the notes it drew on"


def test_archive_exam_dates_on_seed_and_upgrade(client):
    from psycopg.rows import tuple_row

    from kg import load_pg

    expected = {
        "1166c657567a70ff1b9d3640672f49522ef48cf3cb045db965dc6d1d154dcb1b": (2018, 8),
        "9fcfe482012b4ddfa605af1ff3277478e783ab9da30c48182f9258a3476684a0": (2024, 2),
        "c2d3964795e0f89571e991f70618df501ace890de2f959060fbdfd7f11b65868": (2011, 16),
    }
    with db.connect(autocommit=False) as conn:
        conn.row_factory = tuple_row
        try:
            def source_years():
                return set(conn.execute(
                    """SELECT d.sha256, d.exam_year, s.year, count(*)
                       FROM kg_question_sources s JOIN documents d ON s.document_id = d.id
                       WHERE d.sha256 = ANY(%s) GROUP BY d.sha256, d.exam_year, s.year""",
                    (list(expected),),
                ).fetchall())

            seeded = {(sha, year, year, count) for sha, (year, count) in expected.items()}
            assert source_years() == seeded
            conn.execute("UPDATE documents SET exam_year = NULL WHERE sha256 = ANY(%s)", (list(expected),))
            conn.execute(
                """UPDATE kg_question_sources s SET year = NULL FROM documents d
                   WHERE s.document_id = d.id AND d.sha256 = ANY(%s)""",
                (list(expected),),
            )
            edited = next(iter(expected))
            conn.execute(
                """UPDATE kg_question_sources s SET year = 1999
                   WHERE s.ctid = (
                       SELECT s.ctid FROM kg_question_sources s JOIN documents d ON s.document_id = d.id
                       WHERE d.sha256 = %s ORDER BY s.question_id LIMIT 1
                   )""",
                (edited,),
            )
            load_pg.fill_verified_source_metadata(conn)
            seeded.remove((edited, 2018, 2018, 8))
            assert source_years() == seeded | {(edited, 2018, 2018, 7), (edited, 2018, 1999, 1)}
        finally:
            conn.rollback()
