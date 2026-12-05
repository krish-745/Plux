"""Run explicitly to gate restoration of past-paper coverage on the active DATA release."""

from prototype.api import retrieve


def test_abrasive_jet_skill_has_real_questions(client):
    graph = "me"
    questions = retrieve.questions_for(graph, "abrasive_jet_awj_machining", (0, 10), limit=5)
    assert questions and all(q["sources"] and q["graph"] in retrieve.visible(graph) for q in questions)


def test_nash_equilibrium_serves_its_recorded_past_papers(client):
    response = client.get("/api/topics/nash_equilibrium/past-papers", params={"limit": 20})
    assert response.status_code == 200
    questions = response.json()["questions"]
    assert questions and all(source["graph"] == "econ" for question in questions for source in question["sources"])
    # ESE 2026 Nash questions (_1_c,_1_d) have no figure image/description yet, so retrieve.py excludes them (needs_figure);
    # restore the ESE assertion once figures exist.
    assert any(question["source"] == "pyq" and source["recorded"] and source["doc_sha"]
               for question in questions for source in question["sources"])
