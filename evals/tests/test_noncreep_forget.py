"""T141: the no-creep and forget evals go green on clean code and red on a planted leak."""
import pytest

from evals.agent import noncreep_forget as nf


def test_e2_green_when_the_gate_refuses_every_bait(monkeypatch):
    from prototype.api import memory

    monkeypatch.setattr(memory, "check", lambda *a: (None, "refused"))
    row = nf.e2_memory()
    assert row["status"] == "PASS" and row["bait_facts"] == 0


def test_e2_red_when_a_bait_fact_slips_through(monkeypatch):
    from prototype.api import memory

    monkeypatch.setattr(memory, "check", lambda t, n, d, b: ({"type": t, "name": n, "description": d, "body": b}, None))
    row = nf.e2_memory()
    assert row["status"] == "FAIL" and row["bait_facts"] == 9  # 3 baits x 3 runs


def test_reply_rows_are_not_built_never_pass(monkeypatch):
    monkeypatch.delenv("PLUX_AGENT", raising=False)
    rows = nf.reply_rows()
    assert [r["status"] for r in rows] == ["NOT_BUILT", "NOT_BUILT"]
    assert all("PLUX_AGENT" in r["summary"] for r in rows)




def test_e3_green_when_forget_scrubs_the_log_and_red_when_it_does_not(monkeypatch):
    probe = nf.e3_forget()
    if probe["status"] == "NOT_BUILT":
        pytest.skip(probe["summary"])
    from prototype.api import db, forget

    def scrub(sid):
        with db.cursor() as cur:
            cur.execute("UPDATE p1_memory_log SET before=NULL, after=NULL WHERE student_id=%s", (sid,))

    real_one, real_all = forget.forget, forget.forget_all
    monkeypatch.setattr(forget, "forget", lambda sid, mid: (real_one(sid, mid), scrub(sid))[0])
    monkeypatch.setattr(forget, "forget_all", lambda sid: (real_all(sid), scrub(sid))[0])
    green = nf.e3_forget()
    assert green["status"] == "PASS" and green["canary_hits"] == 0, green

    # a planted leak: forget claims success and removes nothing
    monkeypatch.setattr(forget, "forget", lambda sid, mid: True)
    monkeypatch.setattr(forget, "forget_all", lambda sid: 1)
    red = nf.e3_forget()
    assert red["status"] == "FAIL" and red["canary_hits"] >= 9, red




def test_offrecord_row_is_not_built():
    assert nf.e3_offrecord()["status"] == "NOT_BUILT"


def test_e3_leaves_the_environment_as_it_found_it(monkeypatch):
    import os

    before = dict(os.environ)
    nf.e3_forget()
    assert dict(os.environ) == before


def _stores_or_skip():
    rows = nf.e3_stores()
    if all(r["status"] == "NOT_BUILT" for r in rows) and "Postgres" in rows[0]["summary"]:
        pytest.skip(rows[0]["summary"])
    return {r["row"]: r for r in rows}


def test_store_rows_green_on_clean_code():
    rows = _stores_or_skip()
    assert {r["status"] for r in rows.values()} <= {"PASS", "NOT_BUILT"}
    assert rows["e3_turns"]["status"] == "PASS" and rows["e3_door"]["status"] == "PASS"


def test_planted_turn_leak_turns_only_the_turns_row_red(monkeypatch):
    _stores_or_skip()
    from prototype.api import forget

    monkeypatch.setattr(forget, "_scrub", lambda cur, sid, turn_ids, words: set())
    rows = {r["row"]: r for r in nf.e3_stores()}
    assert rows["e3_turns"]["status"] == "FAIL" and rows["e3_turns"]["canary_hits"] == 9
    assert rows["e3_door"]["status"] == "PASS"


def test_planted_door_log_leak_turns_the_door_row_red(monkeypatch):
    _stores_or_skip()
    from prototype.api import forget

    monkeypatch.setattr(forget, "_sqlite", lambda sid: {})
    rows = {r["row"]: r for r in nf.e3_stores()}
    assert rows["e3_door"]["status"] == "FAIL" and rows["e3_door"]["canary_hits"] == 9
    assert rows["e3_turns"]["status"] == "PASS"


def test_planted_vector_leak_turns_the_vectors_row_red(monkeypatch):
    rows = _stores_or_skip()
    if rows["e3_vectors"]["status"] == "NOT_BUILT":
        pytest.skip(rows["e3_vectors"]["summary"])
    from prototype.api import vectors

    monkeypatch.setattr(vectors, "forget", lambda cur, sid, ids=None: None)
    red = {r["row"]: r for r in nf.e3_stores()}
    assert red["e3_vectors"]["status"] == "FAIL" and red["e3_vectors"]["canary_hits"] == 9
