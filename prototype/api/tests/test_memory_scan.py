"""04i §3 (30 Nov): facts are saved on the turn they are said, through the gate, by a job queued with the turn (so a
crash leaves it pending for the next start). Tests run with no model: the rules' catch is kept as said."""

from __future__ import annotations

from prototype.api import db, jobs, memory_store

SID = "S031"


def _clean():
    with db.cursor() as cur:
        for t in ("p1_memory", "p1_memory_log", "p1_memory_tombstones", "p1_instructions"):
            cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (SID,))
        cur.execute("DELETE FROM p1_jobs WHERE kind='memory_scan'")


def _say(client, text):
    return client.post("/api/professor/turn", json={"student_id": SID, "text": text}).json()


def _queued() -> list[str]:
    with db.cursor() as cur:
        cur.execute("SELECT key FROM p1_jobs WHERE kind='memory_scan' AND status='pending'")
        return [r["key"] for r in cur.fetchall()]


def test_a_stated_limit_is_saved_on_the_turn(client):
    _clean()
    _say(client, "I have no laptop on weekdays so I study on my phone")
    assert _queued(), "the check is queued with the turn, so a crash can't lose it"
    jobs.run_pending(ignore_delay=True)
    live = memory_store.rows(SID)
    assert any("laptop" in r["description"].lower() for r in live)
    assert not _queued()


def test_a_question_saves_nothing(client):
    _clean()
    _say(client, "what is a deadlock?")
    jobs.run_pending(ignore_delay=True)
    assert memory_store.rows(SID) == []


def test_what_the_gate_refuses_is_not_saved(client):
    _clean()
    _say(client, "I prefer studying at night because my roommate is loud in the evenings")  # another person
    jobs.run_pending(ignore_delay=True)
    assert memory_store.rows(SID, ("active", "proposed")) == []


def test_word_match_stems(client):
    """evals/memory_switch: 'english' word match finds a memory said in another form of the word."""
    _clean()
    memory_store.save(SID, {"type": "about", "name": "train-commute", "description": "Commutes 90 minutes by train.",
                            "body": "You commute 90 minutes each way by train."})
    got, _ = memory_store.bodies(SID, "what should I revise while commuting on trains?")
    assert any(r["name"] == "train-commute" for r in got)


def test_rules():
    assert memory_store.rule_hits("my exam is on 12 December") == ["goals"]
    assert "learning" in memory_store.rule_hits("I learn best with diagrams")
    assert "about" in memory_store.rule_hits("I only have two hours on weekdays")
    assert memory_store.rule_hits("explain merge sort") == []
