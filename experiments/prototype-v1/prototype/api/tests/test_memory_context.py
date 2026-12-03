"""6.1's structured memory and conversation memory in the prototype. The pure parts are ported from 6.1-integration
professor/tests/test_memory_context.py; the rest runs against the test database (`client` fixture) with no model."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api import context as ctx
from prototype.api import memory as mem

# ---------------- pure (ported from 6.1) ----------------


@pytest.mark.parametrize("desc", [
    "Prefers short answers with one example", "Wants code before theory", "Practises on leetcode150 lists",
    "Studies late at night", "Aiming for product companies"])
def test_ordinary_facts_are_allowed(desc):
    clean, why = mem.check("learning", desc, desc, "")
    assert why is None and clean["name"] == mem.slug(desc) and clean["body"] == desc


@pytest.mark.parametrize("desc,what", [
    ("Email is a.b@example.com", "email"), ("Call on +91 98765 43210", "phone"), ("Roll 21CS10001", "roll number"),
    ("My CGPA is 8.1", "grades"), ("Scored 92 marks in DSA", "grades"), ("My name is Riya", "name"),
    ("Shared their api key", "secret"), ("Has 5 semesters done", "profile")])
def test_personal_data_and_profile_facts_are_refused(desc, what):
    clean, why = mem.check("about", "x", desc, "")
    assert clean is None and what in why


def test_index_groups_by_type_and_recall_finds_by_words():
    ms = [{"id": 1, "type": "about", "name": "night-owl", "description": "Studies at night", "body": "studies at night"},
          {"id": 2, "type": "learning", "name": "short", "description": "Short answers", "body": "short answers"}]
    assert mem.index(ms).splitlines()[0] == "- [about] night-owl (id 1): Studies at night"
    assert [m["id"] for m in mem.recall(ms, "when do they study at night")] == [1]


def _turns(*sizes):
    return [{"id": i + 1, "role": "student" if i % 2 == 0 else "professor", "text": "x" * (4 * n), "intent": None}
            for i, n in enumerate(sizes)]


def test_recent_window_fits_the_budget_but_keeps_a_minimum():
    assert ctx.recent_window(_turns(100, 100, 100, 100, 100), budget=250, min_turns=1) == 2
    assert ctx.recent_window(_turns(1000, 1000, 1000, 1000, 1000), budget=250, min_turns=4) == 4
    assert ctx.recent_window(_turns(10, 10), budget=3000, min_turns=4) == 2


def test_compaction_folds_only_old_turns_over_the_trigger(monkeypatch):
    saved = {}
    monkeypatch.setattr(ctx, "set_summary", lambda sid, s, upto: saved.update(sid=sid, s=s, upto=upto))
    monkeypatch.setenv("CHAT_SUMMARY_TRIGGER", "300")
    monkeypatch.setenv("CHAT_RECENT_TOKENS", "250")
    monkeypatch.setenv("CHAT_RECENT_MIN_TURNS", "2")

    class LLM:
        calls: list = []

        def call_text(self, kind, *, system, user):
            self.calls.append(user)
            return SimpleNamespace(ok=True, fake=False, text="They want SDE roles.", finish_reason="stop", error=None)

        def note_fallback(self, *a):
            pass

    small = {"student_id": "S1", "summary": "", "turns": _turns(10, 10)}
    assert ctx.compact(LLM(), small) is None
    conv = {"student_id": "S1", "summary": "before", "turns": _turns(100, 100, 100, 100, 100)}
    out = ctx.compact(LLM(), conv)
    assert out["folded_turns"] == 3 and out["kept_turns"] == 2 and out["by"] == "model"
    assert saved == {"sid": "S1", "s": "They want SDE roles.", "upto": 3}
    assert '"summary_so_far": "before"' in LLM.calls[-1] and len(conv["turns"]) == 2


def test_compaction_without_the_model_writes_a_plain_summary_and_scrubs_it(monkeypatch):
    saved = {}
    monkeypatch.setattr(ctx, "set_summary", lambda sid, s, upto: saved.update(s=s, upto=upto))
    monkeypatch.setenv("CHAT_SUMMARY_TRIGGER", "10")
    monkeypatch.setenv("CHAT_RECENT_MIN_TURNS", "1")
    monkeypatch.setenv("CHAT_RECENT_TOKENS", "1")
    turns = [{"id": 1, "role": "student", "text": "mail me at a.b@example.com about the plan", "intent": None},
             {"id": 2, "role": "professor", "text": "Which programme are you in?", "intent": "smalltalk"},
             {"id": 3, "role": "student", "text": "CSE", "intent": None}]
    out = ctx.compact(None, {"student_id": "S1", "summary": "", "turns": turns})
    assert out["by"] == "code" and saved["upto"] == 2
    assert "a.b@example.com" not in saved["s"] and "Professor (smalltalk): Which programme" in saved["s"]


# ---------------- with the test database, no model ----------------

def _turn(client, text, sid="S026", **kw):
    return client.post("/api/professor/turn", json={"student_id": sid, "text": text, **kw}).json()


def _memories(client, sid="S026"):
    return client.get(f"/api/students/{sid}/model").json()["memory"]


def test_remember_saves_a_typed_memory_and_the_same_name_updates(client):
    client.post("/api/admin/reset")
    r = _turn(client, "remember that I prefer short answers")
    assert r["intent"] == "remember" and r["memory_saved"] and "I'll remember that" in r["text"]
    first = _memories(client)
    assert len(first) == 1 and first[0]["type"] == "about" and first[0]["body"] == "I prefer short answers"
    r2 = _turn(client, "remember that I prefer short answers")
    assert "updated what I remember" in r2["text"] and len(_memories(client)) == 1


def test_remember_refuses_grades_and_contact_details(client):
    client.post("/api/admin/reset")
    r = _turn(client, "remember that my CGPA is 8.1")
    assert "won't save" in r["text"] and r["memory_saved"] == [] and _memories(client) == []
    r = _turn(client, "remember my email is a.b@example.com")
    assert "won't save" in r["text"] and _memories(client) == []


def test_student_adds_edits_and_deletes_memories(client):
    client.post("/api/admin/reset")
    m = client.post("/api/students/S026/memory", json={"type": "learning", "description": "Wants code first"}).json()
    assert m["name"] == "wants-code-first" and m["source"] == "student"
    e = client.patch(f"/api/students/S026/memory/{m['id']}", json={"description": "Wants code before theory"})
    assert e.status_code == 200 and e.json()["description"] == "Wants code before theory"
    bad = client.patch(f"/api/students/S026/memory/{m['id']}", json={"body": "My CGPA is 9"})
    assert bad.status_code == 422 and "grades" in bad.json()["detail"]
    assert client.patch("/api/students/S026/memory/999999", json={"body": "x"}).status_code == 404
    client.delete(f"/api/students/S026/memory/{m['id']}")
    assert _memories(client) == []


def test_old_free_text_memories_are_migrated(client):
    from prototype.api import db

    client.post("/api/admin/reset")
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_memory (student_id, fact, source, type, name, description, body) "
                    "VALUES ('S026', 'I like graphs', 'you said', NULL, NULL, NULL, NULL)")
    db.migrate()
    m = _memories(client)[0]
    assert m["type"] == "about" and m["name"].startswith("i-like-graphs-") and m["body"] == "I like graphs"
    assert m["source"] == "student"


def test_effort_is_accepted_and_templates_never_show_thinking(client):
    r = _turn(client, "why did my plan change?", effort="high")
    assert r["source"] in ("template", "rules") and r["thinking"] is None
    assert client.post("/api/professor/turn", json={"student_id": "S026", "text": "hi",
                                                    "effort": "extreme"}).status_code == 422


def test_the_conversation_compacts_and_keeps_every_turn(client, monkeypatch):
    from prototype.api import db

    client.post("/api/admin/reset")
    monkeypatch.setenv("CHAT_SUMMARY_TRIGGER", "60")
    monkeypatch.setenv("CHAT_RECENT_TOKENS", "40")
    monkeypatch.setenv("CHAT_RECENT_MIN_TURNS", "2")
    for i in range(6):
        _turn(client, f"what should I do next, take {i}? I study best in the mornings before class")
    r = _turn(client, "why did my plan change?")
    with db.cursor() as cur:
        cur.execute("SELECT summary, summary_upto FROM p1_conversation WHERE student_id='S026'")
        row = cur.fetchone()
        cur.execute("SELECT count(*) AS n FROM p1_turns WHERE student_id='S026'")
        n = cur.fetchone()["n"]
    assert row and row["summary_upto"] > 0 and "mornings" in row["summary"]
    assert n == 14 and r["context"]["summary_chars"] > 0
