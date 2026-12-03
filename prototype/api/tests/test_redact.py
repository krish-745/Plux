"""modeldoor/redact.py (audit 1 Dec): personal details never reach the provider, and nothing the reply check relies on
is changed: every id and name in the graph, and the numbers a student card holds, pass through untouched."""

from __future__ import annotations

from prototype.api.modeldoor import redact


def test_personal_details_are_removed():
    out, hits = redact.text("my name is Asha Rao, mail asha.rao@example.com or call +91 98765 43210, roll 21CS10001, "
                            "key sk-abcdefghijklmnopqrstuvwxyz")
    assert "Asha" not in out and "example.com" not in out and "98765" not in out and "21CS10001" not in out
    assert "sk-abc" not in out
    assert hits == {"email": 1, "phone": 1, "roll number": 1, "key": 1, "name": 1}


def test_facts_pass_untouched():
    for s in ("CGPA 6.24, semester 3, 8 hours a week, CSX06 and HSX03", "plan v12 on day 41.5",
              "score 55% after 3 attempts, 2400 minutes", "12Dec2026", "q_csx06_ese2025_01", "GOAL_SDE"):
        assert redact.text(s) == (s, {}), s


def test_every_graph_id_and_name_passes_untouched(client):
    """The ids and names the model is shown (courses, topics, skills, notes, questions, goals) are never redacted, or
    the sentence check would reject a good reply that names them."""
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT id FROM kg_nodes")
        ids = [r["id"] for r in cur.fetchall()]
        cur.execute("SELECT name FROM kg_skills UNION SELECT name FROM kg_topics UNION SELECT name FROM kg_notes")
        names = [r["name"] for r in cur.fetchall() if r["name"]]
    changed = [s for s in ids + names if redact.text(s)[0] != s]
    assert not changed, changed[:10]
