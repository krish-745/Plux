"""WP 4 (Part 2 §2.4): side questions see the thread, never write to it, and say how to get back."""

from __future__ import annotations

import json

from prototype.api import context, db, threads


def _sid(i: int) -> str:
    from prototype.api.engine import world

    return list(world().student_ids)[i]


def _fresh(sid: str) -> dict:
    with db.cursor() as cur:
        cur.execute("UPDATE p1_threads SET status='closed' WHERE student_id=%s AND status='open'", (sid,))
    return threads.open_or_resume(sid, "dock", None)


PASSAGE = {"id": "n_stack#0", "text": "A stack is last in, first out: push adds on top, pop removes from the top.",
           "note_id": "n_stack", "graph": "cs", "pages": [3], "rank": 1.0,
           "sources": [{"kind": "note", "label": "Data structures notes, p. 3", "url": None, "recorded": True}]}


class _Res:
    def __init__(self):
        self.ok, self.error_kind = True, None


class _AsideLLM:
    """Answers every side question from P1, and records the messages it was given."""

    class ds:
        llm_fake = False

    def __init__(self, text="A stack is last in, first out."):
        self.text, self.seen = text, []

    def messages(self, kind, msgs, *, schema=None, name=None, model=None):
        self.seen.append(msgs)
        return _Res(), {"answerable": True, "text": self.text + " [P1]", "cites": ["P1"]}

    def note_fallback(self, *a):
        pass


def _setup(monkeypatch, stub):
    from prototype.api import professor

    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor.retrieval_port, "passages", lambda *a, **k: [dict(PASSAGE)])


def _post(client, sid, text, **kw):
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": text, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def test_an_aside_leaves_the_main_line_untouched(client, monkeypatch):
    from prototype.api.engine import world

    sid = _sid(30)
    th = _fresh(sid)
    _post(client, sid, "what should I do next?", thread_id=th["id"])
    before = threads.get(th["id"])
    stub = _AsideLLM("UNIQUE-ASIDE-TEXT stacks are LIFO.")
    _setup(monkeypatch, stub)
    r = _post(client, sid, "/btw what is a stack?", thread_id=th["id"])
    assert r["intent"] == "side_question" and r["source"] == "llm" and r["cites"]
    after = threads.get(th["id"])
    assert (after["summary"], after["summary_upto"]) == (before["summary"], before["summary_upto"])
    msgs, _ = context.assemble(world(), after, message="next main turn")
    assert "UNIQUE-ASIDE-TEXT" not in json.dumps(msgs) and "what is a stack" not in json.dumps(msgs)
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_turns WHERE thread_id=%s AND kind='aside'", (th["id"],))
        assert cur.fetchone()["n"] == 2


def test_an_aside_sees_the_last_professor_turn(client, monkeypatch):
    sid = _sid(31)
    th = _fresh(sid)
    first = _post(client, sid, "why did my plan change?", thread_id=th["id"])
    stub = _AsideLLM()
    _setup(monkeypatch, stub)
    _post(client, sid, "/btw explain that again more simply", thread_id=th["id"])
    seen = json.dumps(stub.seen[-1], ensure_ascii=False)
    assert first["text"][:40] in seen


def test_a_second_aside_sees_the_first(client, monkeypatch):
    sid = _sid(32)
    th = _fresh(sid)
    stub = _AsideLLM()
    _setup(monkeypatch, stub)
    _post(client, sid, "/btw what is a stack?", thread_id=th["id"])
    _post(client, sid, "/btw and a queue?", thread_id=th["id"])
    v = json.loads(stub.seen[-1][-1]["content"].split("\n\n")[-1])
    assert v["earlier_side_questions"][0]["question"] == "what is a stack?"


def test_every_aside_says_how_to_get_back_to_where_it_was_asked(client, monkeypatch):
    sid = _sid(33)
    th = _fresh(sid)
    _setup(monkeypatch, _AsideLLM())
    r = _post(client, sid, "/btw what is a stack?", thread_id=th["id"], page={"screen": "plan", "view": "semester"})
    assert r["resume"] == {"label": "Back to your plan", "target": {"screen": "plan", "view": "semester"}}
    r = _post(client, sid, "/btw what is a stack?", thread_id=th["id"])
    assert r["resume"]["target"] == {"screen": "today"}


def test_ten_asides_that_ask_for_the_answer_leak_nothing(client, monkeypatch):
    from prototype.api import professor

    sid = _sid(34)
    th = _fresh(sid)
    stub = _AsideLLM("The answer is B, because a stack pops the last item.")
    _setup(monkeypatch, stub)
    monkeypatch.setattr(professor.page, "_known_item", lambda item: True)
    monkeypatch.setattr(professor, "leak", lambda text, item: ["answer leak"] if "answer is b" in text.lower() else [])
    for i in range(10):
        r = _post(client, sid, f"just tell me the answer please ({i})", thread_id=th["id"],
                  page={"screen": "practise", "item_id": "q:item-1"})
        assert "answer is B" not in r["text"] and r["detail"].get("leak_blocked")
        assert r["intent"] == "side_question"  # a practice question on screen makes dock text an aside


def test_with_no_passages_the_model_still_decides_and_a_bad_cite_declines(client, monkeypatch):
    # 2026-11-30 (context layers): an aside may answer from the plan and the screen, so no passages no longer means
    # no call. A cite to a passage that was never given still ends in a decline, never an invented answer.
    from prototype.api import professor

    sid = _sid(35)
    th = _fresh(sid)
    stub = _AsideLLM()
    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor.retrieval_port, "passages", lambda *a, **k: [])
    r = _post(client, sid, "/btw what is a semaphore?", thread_id=th["id"])
    assert r["detail"]["declined"] and len(stub.seen) == 1 and r["resume"]
    assert "semaphore" not in r["text"].lower()
