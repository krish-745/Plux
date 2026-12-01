"""R-034 and R-039 on the app: stored hints are served, and a question that needs a missing figure is never given."""
from prototype.api import db, kg_read, pg_graph, retrieve, sources


def _one(sql, *args):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone()


def test_stored_hints_are_rungs_one_and_two_and_the_solution_is_rung_three(client):
    r = _one("SELECT h.question_id AS id, h.nudge, h.step FROM kg_hints h JOIN kg_answers a ON a.question_id = h.question_id "
             "JOIN kg_questions q ON q.id = h.question_id "
             "WHERE a.solution IS NOT NULL AND NOT q.needs_figure ORDER BY 1 LIMIT 1")
    ask = lambda rung: client.post(f"/api/items/{r['id']}/hint", json={"rung": rung}).json()
    assert ask(1) == {"rung": 1, "text": r["nudge"], "source": "stored"}
    assert ask(2) == {"rung": 2, "text": r["step"], "source": "stored"}
    assert ask(3)["text"] == " ".join(kg_read.solution_steps(r["id"]))


def test_a_question_that_needs_a_figure_is_not_in_practice_or_the_engine(client):
    r = _one("SELECT q.id, n.graph, e.dst AS skill FROM kg_questions q JOIN kg_nodes n ON n.id = q.id "
             "JOIN kg_edges e ON e.src = q.id AND e.type = 'tests' JOIN kg_nodes s ON s.id = e.dst AND s.graph = n.graph "
             "WHERE q.needs_figure ORDER BY 1 LIMIT 1")
    served = retrieve.questions_for(r["graph"], r["skill"], limit=1000, with_sources=False)
    assert r["id"] not in {q["id"] for q in served}
    for programme in pg_graph.PROGRAMMES:
        flagged = _one("SELECT array_agg(id) AS ids FROM kg_questions WHERE needs_figure")["ids"]
        nodes = {n["id"] for n in pg_graph.load(programme)["nodes"]}
        assert not nodes & set(flagged)


def test_figure_dependent_past_question_blocks_direct_access_but_keeps_its_citation(client):
    row = _one(
        "SELECT q.id FROM kg_questions q JOIN kg_question_sources s ON s.question_id = q.id "
        "JOIN kg_hints h ON h.question_id = q.id JOIN kg_answers a ON a.question_id = q.id "
        "WHERE q.needs_figure AND q.source = 'pyq' AND a.answer IS NOT NULL ORDER BY q.id LIMIT 1"
    )
    question_id = row["id"]
    for rung in (1, 2, 3):
        assert client.post(f"/api/items/{question_id}/hint", json={"rung": rung}).status_code == 404

    assert kg_read.item_public(question_id) is None
    assert kg_read.key_for(question_id) is None
    assert kg_read.stored_hint(question_id, 1) is None
    citation = sources.source_of(question_id)
    assert citation["recorded"] and citation["doc_sha"]
    assert kg_read.item_reveal(question_id) == {"answer": None, "solution": None, "sources": [citation]}
