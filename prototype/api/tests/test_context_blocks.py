"""B-2d.4 and B-2d.6: context blocks 3b (session goal), 6 (recalled past chat) and 7 (extra by question type).

PLAN's checks: a goal pointing outside the plan is refused; a refer-back adds dated turns; Learn adds past misses."""

from __future__ import annotations

import pytest

from prototype.api import context, session_goal


@pytest.fixture(autouse=True)
def _db(client):
    yield


def _student(client):
    from prototype.api import engine

    w = engine.world()
    return w, client.get("/api/students").json()[0]["id"]


# ---------------- 3b: session goal ----------------

def test_the_code_goal_passes_its_own_check(client):
    w, sid = _student(client)
    goal = session_goal.propose(w, sid)
    if goal is None:
        pytest.skip("no next step for this student")
    assert goal["by"] == "code" and goal["topic"] in session_goal.plan_topics(w, sid)
    assert session_goal.check(w, sid, goal) == (True, None)


def test_a_goal_outside_the_plan_is_refused(client):
    w, sid = _student(client)
    goal = session_goal.propose(w, sid)
    if goal is None:
        pytest.skip("no next step for this student")
    inside = session_goal.plan_topics(w, sid)
    outside = next(t for t in w.kg.micro if t not in inside)
    assert session_goal.check(w, sid, {**goal, "topic": outside})[0] is False
    assert session_goal.check(w, sid, {**goal, "topic": "not_a_real_skill_x"})[0] is False
    assert session_goal.check(w, sid, {**goal, "minutes": 600})[0] is False
    kept, why = session_goal.adjust(w, sid, goal, {"topic": outside})
    assert kept == goal and why  # the model's change is refused; the code goal stands
    shorter, why = session_goal.adjust(w, sid, goal, {"minutes": 20})
    assert why is None and shorter["minutes"] == 20 and shorter["by"] == "model"


def test_the_goal_is_block_3b_in_the_system_prompt():
    inp = context.Inputs(session_goal="Session goal: Graphs (`graphs`), about 30 minutes.", message="hi")
    msgs, about = context.build(inp, target=20000)
    system = [p["text"] for p in msgs[0]["content"]]
    assert any(t.startswith("Session goal:") for t in system) and about["sections"]["S3b"] > 0


# ---------------- 6: recalled past chat ----------------

def test_a_refer_back_adds_dated_turns_from_other_chats(client):
    from prototype.api import db, threads

    _, sid = _student(client)
    old = client.post("/api/professor/turn", json={"student_id": sid, "text": "I want to revise heapsort on the metro"}).json()
    threads.close(old["thread_id"], "new_chat")
    new = threads.open_or_resume(sid, "dock", None)
    got = context.recall(sid, new["id"], "what did I say earlier about heapsort?")
    assert got and any("heapsort" in r["text"].lower() for r in got)
    assert all("day" in r and r["who"] in ("you", "Professor") for r in got)
    assert context.recall(sid, new["id"], "explain heapsort") == []  # no refer-back, no recall
    with db.cursor() as cur:  # a forgotten turn never comes back
        cur.execute("UPDATE p1_turns SET redacted=true WHERE thread_id=%s", (old["thread_id"],))
    assert context.recall(sid, new["id"], "what did I say earlier about heapsort?") == []


def test_recalled_chat_and_extra_ride_in_the_payload_and_go_first_when_tight():
    inp = context.Inputs(message="what did I say earlier?", recalled=[{"day": "day 3", "who": "you", "text": "x"}],
                         extra={"past_misses": [{"day": 2.0, "question": "q1", "attempts": 2}]})
    msgs, _ = context.build(inp, target=20000)
    assert "recalled_chat" in msgs[-1]["content"] and "past_misses" in msgs[-1]["content"]
    msgs, about = context.build(inp, target=20000, min_level=3)
    assert "recalled_chat" not in msgs[-1]["content"] and "past_misses" not in msgs[-1]["content"]


# ---------------- 7: extra context by question type ----------------

class _Ev:
    def __init__(self, node, score, item="q1", day=4.0):
        self.node_id, self.raw_score, self.item_id, self.timestamp_days, self.attempts = node, score, item, day, 2


class _Store:
    def __init__(self, evs):
        self._evs = evs

    def events(self, sid):
        return self._evs


class _W:
    def __init__(self, evs):
        self.store = _Store(evs)


def test_learn_adds_past_misses_and_other_questions_add_nothing():
    w = _W([_Ev("graphs", 100.0), _Ev("graphs", 0.0, "q7"), _Ev("trees", 0.0)])
    learn = context.extra_for(w, "S1", {"intent": "explain_topic", "topic": {"id": "graphs"}}, None)
    assert learn == {"past_misses": [{"day": 4.0, "question": "q7", "attempts": 2}]}
    assert context.extra_for(w, "S1", {"intent": "show_plan"}, None) == {}
    practise = context.extra_for(w, "S1", {"intent": "what_next"}, {"screen": "practise", "topic": "trees"})
    assert practise["past_misses"][0]["question"] == "q1"
