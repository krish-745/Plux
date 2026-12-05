"""Admin summaries: code computes the facts, the model only words them, and code checks every reply."""

from __future__ import annotations

import json

from prototype.api import digest

FACTS = {"kind": "student", "answers": {"count": 12, "right": {"n": 9, "of": 12, "percent": 75}},
         "topics": {"practised": 3, "proven": 1, "most_practised": [{"name": "Graph search", "tries": 6, "right": 5}]},
         "day_now": 12.5, "held_questions": 0}
ALLOWED = ["open_journey", "nothing"]


def _reply(**kw):
    r = {"headline": "12 answers, 75% right.", "points": ["1 topic proven of 3 practised."],
         "next_step": "open_journey", "why": "See what came first."}
    r.update(kw)
    return r


def test_a_reply_using_only_the_facts_passes():
    assert digest.check(_reply(), FACTS, ALLOWED) == []
    assert digest.check(_reply(points=["Now on day 12.5, most practice on Graph search (5 right of 6)."]), FACTS, ALLOWED) == []


def test_a_made_up_number_is_caught():
    assert any("13" in p for p in digest.check(_reply(headline="13 answers so far."), FACTS, ALLOWED))
    assert any("80%" in p for p in digest.check(_reply(headline="80% right."), FACTS, ALLOWED))


def test_an_action_outside_the_list_is_caught():
    assert digest.check(_reply(next_step="email_student"), FACTS, ALLOWED)


def test_guilt_words_and_engine_codes_are_caught():
    assert digest.check(_reply(points=["The student is falling behind."]), FACTS, ALLOWED)
    assert digest.check(_reply(points=["Changed by T2_WHEEL_SPIN."]), FACTS, ALLOWED)


def test_too_long_or_too_many_points_are_caught():
    assert digest.check(_reply(points=["ok"] * 5), FACTS, ALLOWED)
    assert digest.check(_reply(headline="x" * 200), FACTS, ALLOWED)


class _Stub:
    """A door stand-in: returns a fixed JSON reply and records the calls."""

    def __init__(self, reply):
        self.reply, self.calls, self.fallbacks = reply, [], []

        class S:
            llm_fake = False
            llm_model = "stub"
            llm_model_by_call: dict = {}

        self.s = S()

    def json(self, kind, *, system, user, schema, name, model=None):
        self.calls.append((kind, user))
        return json.dumps(self.reply)

    def note_fallback(self, kind, why):
        self.fallbacks.append((kind, why))


def _student_facts(client):
    from prototype.api.engine import world

    client.post("/api/admin/reset")
    return digest.student_facts(world(), "S028")


def test_every_template_passes_its_own_checks(client):
    from prototype.api.engine import world

    w = world()
    client.post("/api/admin/reset")
    client.post("/api/sim/S028/week", json={"quality": "mixed"})
    for f in (digest.student_facts(w, "S028"), digest.student_facts(w, "S026"), digest.cohort_facts(w)):
        t = digest.template(f)
        assert digest.check(t, f, digest._allowed(f)) == [], (f["kind"], t)


def test_with_no_model_the_template_writes_it(client):
    r = client.get("/api/admin/digest/student/S028").json()
    assert r["source"] == "template" and r["headline"] and r["tag"] == "Simulated"
    assert r["next_step"] in {a["id"] for a in r["allowed"]}
    assert "T2_" not in json.dumps(r) and "NO_TRIGGER" not in json.dumps(r)
    c = client.get("/api/admin/digest/cohort").json()
    assert c["source"] == "template" and c["students"]["count"] >= 1


def test_a_good_model_reply_is_shown_and_a_bad_one_is_replaced(client, monkeypatch):
    f = _student_facts(client)
    good = _Stub(digest.template(f))  # a reply that only restates the facts
    monkeypatch.setattr(digest, "get_llm", lambda: good)
    out = digest.write(f)
    assert out["source"] == "model" and good.calls and good.calls[0][0] == "admin_digest"
    assert "<facts>" in good.calls[0][1]

    bad = _Stub({**digest.template(f), "headline": "999 answers and counting."})
    monkeypatch.setattr(digest, "get_llm", lambda: bad)
    out = digest.write(f)
    assert out["source"] == "template" and any("999" in p for p in out["rejected"])
    assert bad.fallbacks == [("admin_digest", "check_failed")]


def test_untrusted_text_never_reaches_the_prompt(client, monkeypatch):
    """A flag note is free text a student typed; only the held count may travel."""
    f = _student_facts(client)
    blob = json.dumps(f)
    assert "note" not in blob and "who" not in f.get("student", {})


def test_one_bad_student_is_skipped_not_a_500(client, monkeypatch):
    from prototype.api.engine import world

    real = digest.student_facts

    def flaky(w, sid, beh=None):
        if sid == "S026":
            raise KeyError(sid)  # e.g. a student with no plan yet (C028 on the demo DB)
        return real(w, sid, beh)

    monkeypatch.setattr(digest, "student_facts", flaky)
    n_all = len([s for s in world().student_ids if "~" not in s])
    r = client.get("/api/admin/digest/cohort")
    assert r.status_code == 200
    st = r.json()["students"]
    # S026 is made to fail and is left out; the seed may hold other students with no plan yet (C028), left out the same
    # way. The route's view carries the count only (digest._view); cohort_facts() itself reports `unavailable`.
    assert 0 < st["count"] <= n_all - 1
    assert digest.cohort_facts(world())["students"]["unavailable"] >= 1
