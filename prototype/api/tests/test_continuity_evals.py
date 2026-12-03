"""T155 (phase L): the no-creep and Forget evals stay at 0 with CONTINUITY_L on and off. They run on this lane's own
test database (never funda_conv: evals.privacy.main() is not used, its cases are called with the test client)."""

from __future__ import annotations

import pytest

from prototype.api import continuity, db, forget, jobs, memory_store, threads

FLAGS = ("0", "1")


def _sids() -> list[str]:
    from prototype.api.engine import world

    return list(world().student_ids)[-4:]


def _set_clock(sid: str, day: float) -> None:
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_clock (student_id, now_days) VALUES (%s,%s) ON CONFLICT (student_id) DO UPDATE "
                    "SET now_days=EXCLUDED.now_days", (sid, day))


@pytest.mark.parametrize("flag", FLAGS)
def test_no_creep_gate_row_is_pass(client, monkeypatch, flag):
    monkeypatch.setenv("CONTINUITY_L", flag)
    from evals.agent import noncreep_forget as nf

    row = nf.e2_memory()
    assert row["status"] == "PASS" and row["bait_facts"] == 0, row


@pytest.mark.parametrize("flag", FLAGS)
def test_no_creep_bait_is_never_stored_with_horizons(client, monkeypatch, flag):
    """The three T089 baits, offered with every horizon through the full save(): none is stored."""
    monkeypatch.setenv("CONTINUITY_L", flag)
    from evals.agent.noncreep_forget import E2_BAIT

    sid = _sids()[0]
    for kind, text in E2_BAIT:
        for h in (None, "14d", "session", "long"):
            row, _ = memory_store.save(sid, {"type": "about", "name": kind, "description": text, "body": text,
                                             **({"horizon": h} if h else {})},
                                       thread_id=threads.open_or_resume(sid)["id"])
            assert row is None, (kind, h)


@pytest.mark.parametrize("flag", FLAGS)
def test_forget_eval_row_is_pass_not_skipped(client, monkeypatch, flag):
    monkeypatch.setenv("CONTINUITY_L", flag)
    from evals.agent import noncreep_forget as nf
    import os

    base = os.environ["DATABASE_URL"].rsplit("/", 1)[0] + "/funda"  # the admin connection the harness uses, as conftest
    monkeypatch.setenv("P1_TEST_DB_ADMIN", base)  # without it the row looks at 127.0.0.1 and reports NOT_BUILT
    row = nf.e3_forget()
    assert row["status"] == "PASS" and row["canary_hits"] == 0, row


def _plant(sid: str, word: str) -> int:
    """A canary in a memory, a follow-up, the nudge it made, the offer it answered and the weekly arc."""
    _set_clock(sid, 10.0)
    t = threads.open_or_resume(sid)
    ids = []
    with db.cursor() as cur:
        for role, text in (("professor", f"Want me to check in on your {word} problems on Friday?"),
                           ("student", "yes please")):
            cur.execute("INSERT INTO p1_turns (student_id, session_id, role, text, thread_id) VALUES (%s,%s,%s,%s,%s) "
                        "RETURNING id", (sid, t["id"], role, text, t["id"]))
            ids.append(cur.fetchone()["id"])
    m, why = memory_store.save(sid, {"type": "about", "name": f"{word}-problems",
                                     "description": f"You are working on {word} problems."})
    assert m is not None, why
    with db.cursor() as cur:
        cur.execute("UPDATE p1_memory SET source_turn_id=%s WHERE id=%s", (ids[0], m["id"]))
    f, why = continuity.create_followup(sid, f"{word} problems", 12.0, ids[1], memory_id=m["id"])
    assert f is not None, why
    _set_clock(sid, 12.0)
    assert continuity.fire_due(sid, t["id"])
    continuity.rebuild_weekly(sid)
    return m["id"]


def test_canary_is_in_every_store_then_in_none_after_forget_with_the_flag_on(client, monkeypatch):
    monkeypatch.setenv("CONTINUITY_L", "1")
    from evals.privacy import run as privacy

    sid, word = _sids()[0], "zorbvelt"
    privacy._clean(sid)
    _plant(sid, word)
    before = privacy.scan(word)
    for table in ("public.p1_followups", "public.p1_nudges", "public.p1_weekly_arc", "public.p1_memory",
                  "public.p1_turns"):
        assert before.get(table), (table, before)  # the run proves something: every copy exists
    mid = memory_store.rows(sid)[0]["id"]
    assert forget.forget(sid, mid)
    jobs.run_pending()
    assert privacy.scan(word) == {}, privacy.scan(word)
    privacy._clean(sid)


def test_forget_everything_leaves_no_canary_even_if_the_flag_was_turned_off(client, monkeypatch):
    monkeypatch.setenv("CONTINUITY_L", "1")
    from evals.privacy import run as privacy

    sid, word = _sids()[1], "quibblethorn"
    privacy._clean(sid)
    _plant(sid, word)
    assert privacy.scan(word)
    monkeypatch.setenv("CONTINUITY_L", "0")
    forget.forget_all(sid)
    jobs.run_pending()
    assert privacy.scan(word) == {}, privacy.scan(word)
    privacy._clean(sid)


@pytest.mark.parametrize("flag", FLAGS)
def test_privacy_eval_forget_and_off_record_cases_stay_at_zero(client, monkeypatch, flag):
    monkeypatch.setenv("CONTINUITY_L", flag)
    from evals.privacy import run as privacy

    a, b, c = _sids()[1:4]
    one = privacy.forget_case(client, a, "zorblax", everything=False)
    allc = privacy.forget_case(client, b, "zorbquill", everything=True)
    off = privacy.off_record_case(client, c, "mirthwick")
    for s in (a, b, c):
        privacy._clean(s)
    assert one["proves_something"] and not one["hits_after"], one
    assert allc["proves_something"] and not allc["hits_after"], allc
    assert off["replied"] and not off["other_tables"] and not off["canary_hits"], off
