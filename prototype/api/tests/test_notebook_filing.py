"""A missed check question lands in the notebook once, under its skill and home book; a lesson line goes the
same way."""

from __future__ import annotations

from types import SimpleNamespace

from prototype.api import kg_read, notebook_filing


def _wrong_mcq(qs):
    for q in qs:
        k = kg_read.key_for(q["question_id"])
        if q["format"] == "mcq" and q["gradable"] and not q["done"] and k and len(k[0].correct) == 1:
            right = next(iter(k[0].correct))
            return q, next(i for i in range(len(q["options"])) if i != right)
    return None, None


def test_a_wrong_answer_files_one_notebook_entry_on_the_right_book(client):
    from prototype.api.engine import world

    sid = "S026"
    client.post("/api/admin/reset")
    t = client.get(f"/api/students/{sid}/today").json()
    b = client.get(f"/api/students/{sid}/blocks/{t['step']['topic']}").json()
    q, wrong = _wrong_mcq(b["questions"])
    assert q is not None, "the block has a gradable one-answer question"
    before = [r for r in client.get(f"/api/students/{sid}/notebook").json() if r["kind"] == "question"]

    for _ in range(2):  # the same miss twice keeps one block
        r = client.post(f"/api/students/{sid}/blocks/{b['topic']}/answers",
                        json={"answers": [{"item_id": q["item_id"], "response": wrong}]})
        assert r.status_code == 200 and r.json()["results"][0]["correct"] is False

    rows = [r for r in client.get(f"/api/students/{sid}/notebook").json() if r["kind"] == "question"]
    assert len(rows) == len(before) + 1
    row = rows[-1]
    c = row["content"]
    assert row["skill_id"] == b["topic"] and row["source_id"] == notebook_filing.question_source(q["question_id"])
    assert row["author"] == "verbatim"
    assert c["home"] == notebook_filing.home_for(world(), sid, b["topic"]) and c["home"]
    assert c["text"] and c["right"] and c["yours"] and c["yours"] != c["right"] and c["answer"] != wrong


def test_a_lesson_line_is_filed_once_under_its_skill(client):
    sid = "S026"
    body = {"source_id": "lesson-line-test-1", "skill_id": "x_rate_limiting", "text": "A token bucket allows bursts.",
            "from": "Board · a lesson"}
    first = client.post(f"/api/students/{sid}/notebook/line", json=body).json()
    again = client.post(f"/api/students/{sid}/notebook/line", json=body).json()
    assert first["state"] == "saved" and again["state"] == "already"
    assert again["block"]["block_id"] == first["block"]["block_id"]
    assert first["block"]["content"]["text"] == body["text"] and first["block"]["skill_id"] == "x_rate_limiting"


def _world(registered=(), completed=(), goal_targets=(), ext=()):
    kg = SimpleNamespace(
        courses={"A1": SimpleNamespace(teaches={"heap": 0.5}), "B2": SimpleNamespace(teaches={"heap": 0.9})},
        goals={"g": SimpleNamespace(targets=dict.fromkeys(goal_targets, 1.0))},
        ext_goal_targets={"g": dict.fromkeys(ext, 1.0)})
    p = SimpleNamespace(registered_courses=list(registered), completed_courses=dict.fromkeys(completed),
                        goal_id="g", goal_ids=["g"])
    return SimpleNamespace(kg=kg, profile=lambda sid: p)


def test_the_home_book_is_a_course_this_term_then_a_finished_one_then_the_goal():
    assert notebook_filing.home_for(_world(registered=["A1"], completed=["B2"]), "s", "heap") == "A1"
    assert notebook_filing.home_for(_world(completed=["A1", "B2"]), "s", "heap") == "B2"  # the deeper course
    assert notebook_filing.home_for(_world(goal_targets=["heap"]), "s", "heap") == "g"
    assert notebook_filing.home_for(_world(ext=["x_heap"]), "s", "x_heap") == "g"
    assert notebook_filing.home_for(_world(), "s", "heap") is None  # Loose
