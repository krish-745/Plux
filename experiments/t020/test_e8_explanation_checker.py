"""E8: how well do the two explanation checkers catch planted errors, and is the LLM call bounded?

Fixtures: experiments/t020/fixtures/e8_cases.json (40 real plan deltas, one planted error each, 10 per type;
built by e8_build_fixtures.py). Checkers under test:
  app    = app.llm.explain.check_text(text, facts)     facts = the delta as JSON (what the prototype gives its model)
  proto  = experiments.prototype_1.narrate.check(text, facts)
  wide   = proto's idea with the code pattern widened to the real catalogue's format (proposal, not wired in)
Run: python -m pytest experiments/t020/test_e8_explanation_checker.py -q
"""

from __future__ import annotations

import json
import re
import threading
import time
from collections import Counter
from pathlib import Path

import pytest

from app.llm import explain as app_explain
from experiments.prototype_1 import narrate as proto
from experiments.prototype_1.schemas import PlanDelta

DATA = json.loads((Path(__file__).parent / "fixtures" / "e8_cases.json").read_text())
CASES = DATA["cases"]
TYPES = ["wrong_number", "wrong_real_code", "nonexistent_code", "false_claim"]


def f_of(c):
    return proto.facts(PlanDelta(**c["delta"]))


def app_flags(text, f):
    return not app_explain.check_text(text, f).ok


def proto_flags(text, f):
    return bool(proto.check(text, f))


WIDE = re.compile(r"\b[A-Z]{2,4}\d{2,3}\b")


def wide_flags(text, f):
    known = set(WIDE.findall(json.dumps(f)))
    return bool(set(WIDE.findall(text)) - known)


def fair_flags(text, f, shown):
    """app check_text with the numbers the template displays added to the allowed set (the facts keep full
    precision, the text rounds them). Codes and numbers outside facts + shown text are flagged."""
    return not app_explain.check_text(text, {**f, "_displayed": shown}).ok


def combo_flags(text, f, shown):
    return fair_flags(text, f, shown) or wide_flags(text, f)


CHECKERS = {"app": app_flags, "proto": proto_flags, "wide_codes": wide_flags,
            "app_fair_numbers": fair_flags, "app_fair_plus_wide_codes": combo_flags}
NEEDS_SHOWN = {"app_fair_numbers", "app_fair_plus_wide_codes"}


def run(name, fn, c, text):
    return fn(text, f_of(c), c["original"]) if name in NEEDS_SHOWN else fn(text, f_of(c))


def measure():
    out = {}
    for name, fn in CHECKERS.items():
        caught = {t: 0 for t in TYPES}
        for c in CASES:
            caught[c["type"]] += run(name, fn, c, c["planted"])
        fp = [c["id"] for c in CASES if run(name, fn, c, c["original"])]
        out[name] = dict(caught=caught, false_positives=len(fp), fp_ids=fp)
    return out


def test_fixtures_are_what_they_say():
    assert len(CASES) == 40 and Counter(c["type"] for c in CASES) == {t: 10 for t in TYPES}
    assert len({c["src"] for c in CASES}) == 40
    assert all(c["planted"] != c["original"] for c in CASES)
    cat = set(DATA["catalogue"])
    for c in CASES:
        codes = set(re.findall(r"\b[A-Z]{3}\d{2}\b", c["planted"]) + re.findall(r"\b[A-Z]{2}\d{3}\b", c["planted"]))
        if c["type"] == "nonexistent_code":
            assert codes - cat, c["id"]
        if c["type"] == "wrong_real_code":
            assert (codes - set(re.findall(r"\b[A-Z]{3}\d{2}\b", json.dumps(f_of(c))))) <= cat and codes & cat


def test_catch_rates_pinned():
    """Pins today's numbers so a checker change shows up as a diff. See out/e8/REPORT.md for the reading."""
    m = measure()
    (Path(__file__).parent / "out" / "e8" / "catch_rates.json").write_text(json.dumps(m, indent=1))
    assert m == json.loads((Path(__file__).parent / "fixtures" / "e8_expected.json").read_text())


# --- timeout ---------------------------------------------------------------------------------------

class Hang:
    """complete_text blocks for `secs` (bounded, so the test cannot hang)."""

    def __init__(self, secs):
        self.secs, self.calls = secs, 0

    def complete_text(self, *, system, user):
        self.calls += 1
        threading.Event().wait(self.secs)
        return "late"


def _timed(fn, cap):
    box = {}
    t = threading.Thread(target=lambda: box.setdefault("v", fn()), daemon=True)
    t0 = time.monotonic()
    t.start()
    t.join(cap)
    return box.get("v"), time.monotonic() - t0, t.is_alive()


FACTS = {"goals": ["x"], "course_count": 2}


def test_today_there_is_no_timeout(monkeypatch):
    monkeypatch.delenv("LLM_EXPLAIN_TIMEOUT_S", raising=False)
    out, dt, alive = _timed(lambda: app_explain._narrate(FACTS, "s", "TEMPLATE", Hang(1.5)), cap=0.8)
    assert alive and out is None  # still waiting after 0.8 s of a 1.5 s hang: the response time is the model's
    time.sleep(1.5)  # let the daemon thread finish


def test_flag_bounds_app_explain(monkeypatch):
    monkeypatch.setenv("LLM_EXPLAIN_TIMEOUT_S", "0.4")
    llm = Hang(3)
    out, dt, alive = _timed(lambda: app_explain._narrate(FACTS, "s", "TEMPLATE", llm), cap=2.5)
    assert not alive and out.source == "template" and out.text == "TEMPLATE"
    assert dt < 1.0 and llm.calls == 1  # one budget for both attempts, no second call after the deadline


def test_flag_covers_a_rejected_retry(monkeypatch):
    """First reply is rejected by the checker, second hangs: total time still within one budget."""
    monkeypatch.setenv("LLM_EXPLAIN_TIMEOUT_S", "0.5")

    class Slow:
        n = 0

        def complete_text(self, *, system, user):
            Slow.n += 1
            if Slow.n == 1:
                return "Take CS999 now."
            threading.Event().wait(3)
            return "late"

    out, dt, alive = _timed(lambda: app_explain._narrate(FACTS, "s", "TEMPLATE", Slow()), cap=2.5)
    assert not alive and out.source == "template" and out.rejected_attempts == 1 and dt < 1.0


def test_flag_off_is_unchanged(monkeypatch):
    monkeypatch.delenv("LLM_EXPLAIN_TIMEOUT_S", raising=False)
    from app.llm.client import FakeLLM

    ok = app_explain._narrate(FACTS, "s", "T", FakeLLM(text_reply=["There are 2 courses."]))
    assert ok.source == "llm"
    with pytest.raises(RuntimeError):  # an LLM error still propagates when the flag is off (today's behaviour)
        app_explain._narrate(FACTS, "s", "T", FakeLLM())


def test_flag_on_error_falls_back(monkeypatch):
    monkeypatch.setenv("LLM_EXPLAIN_TIMEOUT_S", "5")
    from app.llm.client import FakeLLM

    out = app_explain._narrate(FACTS, "s", "T", FakeLLM())  # raises inside: provider down
    assert out.source == "template" and out.text == "T"
    good = app_explain._narrate(FACTS, "s", "T", FakeLLM(text_reply=["There are 2 courses."]))
    assert good.source == "llm"


def test_flag_bounds_prototype_narrate(monkeypatch):
    c = CASES[0]
    delta = PlanDelta(**c["delta"])
    monkeypatch.setenv("LLM_EXPLAIN_TIMEOUT_S", "0.4")
    out, dt, alive = _timed(lambda: proto.narrate(delta, Hang(3)), cap=2.5)
    assert not alive and out["source"] == "template" and out["llm_error"] == "TimeoutError"
    assert out["text"] == proto.template(delta) and dt < 1.0
    monkeypatch.delenv("LLM_EXPLAIN_TIMEOUT_S")
    out, dt, alive = _timed(lambda: proto.narrate(delta, Hang(1.2)), cap=0.6)
    assert alive  # no cap today
    time.sleep(1.3)
