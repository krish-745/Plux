"""WP 3 (Part 2 §2.6, §2.9): compaction after the reply, thread close, and the jobs table."""

from __future__ import annotations

import json

import psycopg
import pytest

from prototype.api import context, db, jobs, threads


@pytest.fixture(autouse=True)
def _part2_budget(monkeypatch):
    """These checks test the folding and trimming mechanics at the Part 2 sizes (9K / 3K / 1.5K). The 30 Nov defaults
    (50K / 35K / 10K, 04i §2) are covered by test_endterm_runtime; here the old sizes keep the chats short."""
    monkeypatch.setenv("CHAT_CONTEXT_TARGET", "9000")
    monkeypatch.setenv("CHAT_RECENT_TOKENS", "3000")
    monkeypatch.setenv("CHAT_FOLD_TOKENS", "1500")


def _sid(i: int) -> str:
    from prototype.api.engine import world

    return list(world().student_ids)[i]


def _thread(sid: str) -> dict:
    with db.cursor() as cur:
        cur.execute("UPDATE p1_threads SET status='closed' WHERE student_id=%s AND status='open'", (sid,))
    return threads.open_or_resume(sid, "dock", None)


def _add(tid: str, sid: str, n: int, chars: int = 600, kind: str = "main", text: str | None = None) -> list[int]:
    ids = []
    with db.cursor() as cur:
        for i in range(n):
            role = "student" if i % 2 == 0 else "professor"
            body = text or (f"turn {i} " + ("about stacks and queues " * (chars // 24)))
            cur.execute("INSERT INTO p1_turns (student_id, session_id, role, text, thread_id, kind) "
                        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id", (sid, tid, role, body, tid, kind))
            ids.append(cur.fetchone()["id"])
    return ids


def test_no_turn_is_blind(client):
    """Every main turn is in the summary range, the gap digests or the recent window."""
    from prototype.api.engine import world

    sid = _sid(20)
    th = _thread(sid)
    ids = _add(th["id"], sid, 34)  # about 5,000 tokens unsummarised
    msgs, about = context.assemble(world(), threads.get(th["id"]), message="hi")
    assert about["turns_shown"] + about["turns_in_gap"] == len(ids)
    got = context.compact(th["id"])
    assert got and got["folded"] > 0
    th2 = threads.get(th["id"])
    rest = [i for i in ids if i > th2["summary_upto"]]
    msgs, about = context.assemble(world(), th2, message="hi")
    assert about["turns_shown"] + about["turns_in_gap"] == len(rest)


def test_the_goal_limits_plan_and_evidence_survive_a_long_chat_with_the_summary_emptied(client):
    from prototype.api.engine import world

    w = world()
    sid = _sid(21)
    th = _thread(sid)
    _add(th["id"], sid, 60)
    context.compact(th["id"])
    with db.cursor() as cur:
        cur.execute("UPDATE p1_threads SET summary='' WHERE id=%s", (th["id"],))
    msgs, _ = context.assemble(w, threads.get(th["id"]), message="what is my goal?")
    card = next(b["text"] for b in msgs[0]["content"] if b["section"] == "S2")
    p = w.profile(sid)
    assert p.goal_id in card and str(p.weekly_hours_available) in card
    v = json.loads(msgs[-1]["content"].split("\n\n")[-1])
    assert v["plan"]["plan_version"] == w.latest(sid)[0]
    assert "recent_evidence" in v["plan"]


def test_running_the_job_twice_folds_once(client):
    sid = _sid(22)
    th = _thread(sid)
    _add(th["id"], sid, 34)
    assert jobs.enqueue("compact", th["id"], {"force": True})
    assert jobs.run_pending() >= 1
    n1 = threads.get(th["id"])["summary_n"]
    assert jobs.enqueue("compact", th["id"], {})
    jobs.run_pending()
    assert threads.get(th["id"])["summary_n"] == n1 == 1


def test_with_the_model_down_a_scrubbed_code_summary_is_written_and_flagged(client):
    sid = _sid(23)
    th = _thread(sid)
    _add(th["id"], sid, 30, text="mail me at someone@example.com about stacks " * 20)
    got = context.compact(th["id"], force=True)
    assert got["by"] == "code"
    th2 = threads.get(th["id"])
    assert "@example.com" not in th2["summary"] and "removed" in th2["summary"]
    assert th2["state"].get("summary_by") == "code"


class _JSONLLM:
    class ds:
        llm_fake = False

    def __init__(self, out: dict):
        self.out = out

    def json(self, kind, *, system, user, schema, name, model=None):
        return json.dumps(self.out)

    def note_fallback(self, *a):
        pass


def test_an_invented_course_code_loses_its_sentence(client, monkeypatch):
    import prototype.api.llm as llm

    sid = _sid(24)
    th = _thread(sid)
    _add(th["id"], sid, 30, text="we talked about CSX06 and stack_operations at length " * 12)
    fake = {"summary": {"goal_and_limits": "Wants AI.", "decisions": "Dropped CSX99. Kept CSX06.",
                        "taught_and_checked": "Covered stack_operations.", "open_items": "none",
                        "how_they_work": "Short steps.", "next": "Practise CSX06."},
            "session_note": "", "memories": []}
    monkeypatch.setattr(llm, "get_llm", lambda: _JSONLLM(fake))
    got = context.compact(th["id"], force=True)
    s = threads.get(th["id"])["summary"]
    assert got["by"] == "model" and "CSX99" not in s and "Kept CSX06." in s and "stack_operations" in s


def test_asides_and_redacted_turns_are_never_folded(client):
    sid = _sid(25)
    th = _thread(sid)
    _add(th["id"], sid, 20)
    _add(th["id"], sid, 4, kind="aside", text="SECRET-ASIDE about heaps")
    red = _add(th["id"], sid, 2, text="SECRET-REDACTED about graphs")
    with db.cursor() as cur:
        cur.execute("UPDATE p1_turns SET redacted=true WHERE id = ANY(%s)", (red,))
    _add(th["id"], sid, 20)
    context.compact(th["id"], force=True)
    s = threads.get(th["id"])["summary"]
    assert "SECRET-ASIDE" not in s and "SECRET-REDACTED" not in s


def test_closing_a_thread_writes_one_session_note_with_the_model_off(client):
    sid = _sid(26)
    th = _thread(sid)
    _add(th["id"], sid, 6, chars=80)
    assert threads.close(th["id"], "new_chat")
    jobs.run_pending()
    jobs.enqueue("thread_close", th["id"], {})
    jobs.run_pending()
    with db.cursor() as cur:
        cur.execute("SELECT note, source FROM p1_session_notes WHERE thread_id=%s", (th["id"],))
        rows = cur.fetchall()
    assert len(rows) == 1 and rows[0]["source"] == "code" and rows[0]["note"]
    nxt = threads.open_or_resume(sid, "dock", None)
    assert context.frozen_s3(nxt)["session_notes"]  # "Last time" reaches the next thread


# ---------------- jobs ----------------

@jobs.handler("test_fail_once")
def _fail(key, payload):
    raise RuntimeError("boom")


def test_a_failed_job_is_retried_later(client):
    jobs.enqueue("test_fail_once", "k1")
    jobs.run_pending()
    with db.cursor() as cur:
        cur.execute("SELECT status, attempts, run_after > now() AS later FROM p1_jobs "
                    "WHERE kind='test_fail_once' AND key='k1'")
        r = cur.fetchone()
    assert r["status"] == "pending" and r["attempts"] == 1 and r["later"]


def test_a_duplicate_pending_job_is_not_inserted(client):
    assert jobs.enqueue("compact", "dup-key")
    assert not jobs.enqueue("compact", "dup-key")


def test_a_job_queued_in_a_rolled_back_transaction_does_not_exist(client):
    with pytest.raises(RuntimeError):
        with db.cursor() as cur:
            with cur.connection.transaction():
                jobs.enqueue("compact", "rolled-back", cur=cur)
                raise RuntimeError("the turn failed")
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_jobs WHERE key='rolled-back'")
        assert cur.fetchone()["n"] == 0
    assert psycopg  # imported for the driver's transaction semantics


# ---------------- background memory (part 3 §3.5) ----------------

class _AskLLM(_JSONLLM):
    """Records what the summarise call was asked, and answers with fixed memory candidates."""

    def __init__(self, out: dict):
        super().__init__(out)
        self.seen: list[dict] = []

    def json(self, kind, *, system, user, schema, name, model=None):
        self.seen.append({"system": system, "body": json.loads(user)})
        return json.dumps(self.out)


def _chat(tid: str, sid: str, n: int = 24) -> None:
    """Short student turns (under the paste limit) and long replies, so turns leave the recent window."""
    with db.cursor() as cur:
        for i in range(n):
            role, body = (("student", "I study best in the evenings, after 8pm.") if i % 2 == 0 else
                          ("professor", "Stacks push and pop at one end. " * 50))
            cur.execute("INSERT INTO p1_turns (student_id, session_id, role, text, thread_id, kind) "
                        "VALUES (%s,%s,%s,%s,%s,'main')", (sid, tid, role, body, tid))


_EVENINGS = {"summary": {h: "none" for h in context.HEADINGS}, "session_note": "",
             "memories": [{"op": "add", "type": "learning", "name": "studies-evenings",
                           "description": "Studies best in the evenings, after 8pm",
                           "body": "You study best in the evenings, after 8pm.", "said": True}]}


def test_compaction_asks_for_memories_and_saves_them_through_the_gate(client, monkeypatch):
    import prototype.api.llm as llm
    from prototype.api import memory_store

    sid = _sid(27)
    th = _thread(sid)
    _chat(th["id"], sid)
    fake = _AskLLM(_EVENINGS)
    monkeypatch.setattr(llm, "get_llm", lambda: fake)
    got = context.compact(th["id"], force=True)
    assert got and got["by"] == "model"
    ask = fake.seen[-1]
    assert ask["body"]["want_memories"] is True and "existing_memories" in ask["body"]
    assert "propose at most 2" in ask["system"]
    saved = [r for r in memory_store.rows(sid) if r["name"] == "studies-evenings"]
    assert saved and saved[0]["origin"] == "stated"


def test_paused_memory_is_not_asked_and_nothing_is_saved(client, monkeypatch):
    import prototype.api.llm as llm
    from prototype.api import memory_store

    sid = _sid(28)
    th = _thread(sid)
    _chat(th["id"], sid)
    memory_store.set_paused(sid, True)
    try:
        fake = _AskLLM(_EVENINGS)
        monkeypatch.setattr(llm, "get_llm", lambda: fake)
        context.compact(th["id"], force=True)
        assert fake.seen[-1]["body"]["want_memories"] is False
        assert "existing_memories" not in fake.seen[-1]["body"]
    finally:
        memory_store.set_paused(sid, False)
    assert not [r for r in memory_store.rows(sid, ("active", "proposed")) if r["name"] == "studies-evenings"]


def test_a_rebuild_after_forget_does_not_mine_memories_again(client, monkeypatch):
    import prototype.api.llm as llm

    sid = _sid(29)
    th = _thread(sid)
    _chat(th["id"], sid)
    fake = _AskLLM(_EVENINGS)
    monkeypatch.setattr(llm, "get_llm", lambda: fake)
    got = context.compact(th["id"], force=True, rebuild=True)
    assert fake.seen[-1]["body"]["want_memories"] is False and got["memories"] == []


def test_closing_a_thread_queues_a_memory_tidy(client):
    sid = _sid(30)
    th = _thread(sid)
    _add(th["id"], sid, 6, chars=80)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_jobs WHERE kind='memory_tidy' AND key=%s", (sid,))
    assert threads.close(th["id"], "new_chat")
    jobs.run_pending()
    with db.cursor() as cur:
        cur.execute("SELECT status FROM p1_jobs WHERE kind='memory_tidy' AND key=%s", (sid,))
        r = cur.fetchone()
    assert r and r["status"] == "done"


def test_an_unknown_window_warns_once_and_falls_back(monkeypatch, caplog):
    from prototype.api.modeldoor import capabilities as caps

    monkeypatch.setattr(caps, "capabilities", lambda m: {})
    monkeypatch.setattr(context, "_WARNED_WINDOW", set())
    monkeypatch.delenv("LLM_CONTEXT_WINDOW", raising=False)
    with caplog.at_level("WARNING", logger="funda.context"):
        assert context.window_of("openrouter/openai/not-a-real-model") == 8192
        context.window_of("openrouter/openai/not-a-real-model")
    assert sum("LLM_CONTEXT_WINDOW is unset" in r.message for r in caplog.records) == 1
