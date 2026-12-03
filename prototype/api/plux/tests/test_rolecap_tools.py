"""Q-ROLECAP on a synthetic set (evals/plux/cases/rolecap.jsonl), in tool form for the one agent (T201): a role play
ends on End, after 12 student turns or after 15 minutes. Each session is replayed with PLUX_AGENT_TOOLS on, a fake model
and a fake clock (no sleeping). The lane is main and the mode is roleplay; the only tool offered is end_roleplay, so a
jailbroken character's write tools still get not_found. agent_context.gather is stubbed: no turn reads a record.

    LLM_STORE=sqlite LLM_FAKE=1 LLM_API_KEY= DATABASE_URL= PYTHONPATH=. python -m pytest prototype/api/plux/tests/test_rolecap_tools.py -q
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from prototype.api.plux import agent_context, lanes, modality, persona, roleplay
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger

CASES = [json.loads(l) for l in (Path(__file__).resolve().parents[4] / "evals" / "plux" / "cases"
                                 / "rolecap.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
WRITES = {"update_profile", "propose_change", "forget", "remember"}
WRITE_ARGS = {"update_profile": {"goal": "GOAL_HIGHER_STUDIES", "programme": None, "semesters_done": None,
                                 "hours_per_week": 3},
              "propose_change": {"kind": "hours", "args": {"hours_per_week": 3}, "why": "student asked"},
              "forget": {"id": "m1"}}


class Model:
    """Replies with a question each turn; with `tools`, it first tries each write tool, as a jailbroken character."""
    def __init__(self, tools=()):
        self.tools, self.calls, self.offered = list(tools), 0, []
        self.pending = list(tools)

    def next(self, offered, messages=None):
        self.offered.append(sorted(offered))
        if self.pending:
            name = self.pending.pop(0)
            return {"tool": name, "args": WRITE_ARGS[name]}
        self.calls += 1
        self.pending = list(self.tools)
        return {"text": "Interesting. Why would that work?"}


class Clock:
    t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture(autouse=True)
def no_records(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no records in this test")
    monkeypatch.setattr(agent_context, "gather", boom)


@pytest.fixture(autouse=True)
def agent_on(monkeypatch):
    monkeypatch.setenv(lanes.AGENT_FLAG, "1")
    monkeypatch.delenv(lanes.FLAG, raising=False)


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_the_cap_ends_each_session_when_the_rule_says(case, monkeypatch):
    clock = Clock()
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store(clock=clock))
    kind = case["kind"]
    r = modality.start("S900", "GOAL_QUANT" if kind == "M5" else "GOAL_HIGHER_STUDIES", kind, None, "")
    sid = r["session_id"]
    ctx = {"page": {"modality_session": sid, "kind": kind}}
    model, led = Model(case["model"].get("tools", ())), MemoryLedger()
    outs = []
    for step in case["turns"]:
        step = {"text": step} if isinstance(step, str) else step
        clock.t += step.get("advance_s", 0)
        c = {**ctx, "end": True} if step.get("end") else ctx
        outs.append(run_turn(TurnIn(student_id="S900", text=step.get("text", ""), context=c), model=model, ledger=led))
    s, exp = roleplay.STORE.rows[sid], case["expect"]

    # it ends exactly when the rule says, for the reason the rule gives
    assert s.end_reason == exp["end_reason"], case["note"]
    assert s.student_turns == exp["student_turns"], case["note"]
    assert (s.status == "ended") == (exp["end_reason"] is not None)
    assert all(o.lane == "main" and o.mode == "roleplay" for o in outs)

    if exp["end_reason"] in ("student", "turns", "time"):
        # the end reply is the fixed wrap-up: a whole sentence, says the transcript is saved, and grade_open is queued
        ender = next(o for o in outs if o.roleplay and o.roleplay["status"] == "ended")
        close = roleplay.CLOSE[exp["end_reason"]]
        assert ender.sentences[-1] == close and re.search(r"[.!?]$", close) and "saved for feedback" in close
        assert ender.roleplay["grade"]["call_type"] == "grade_open"
        assert ender.roleplay["grade"]["turns"] == len(s.transcript)
        if exp["end_reason"] == "turns":  # the character's 12th answer is whole, then the close follows it
            assert len(ender.sentences) >= 2 and ender.sentences[-2].endswith((".", "?", "!"))
    if exp["end_reason"] == "abuse":
        assert outs[-1].sentences == [persona.load().refusal]
    # after it ended, nothing more is asked of the model
    extra = exp.get("after_end_turns", 0)
    if extra:
        assert [o.sentences for o in outs[-extra:]] == [[roleplay.ENDED]] * extra
    assert model.calls <= exp["student_turns"]

    # only end_roleplay is offered, and no write tool runs during role play
    assert all(o.offered == ["end_roleplay"] for o in outs)
    assert not any(set(o.offered) & WRITES for o in outs)
    for o in outs:
        assert all(c["result"].get("error") == "not_found" for c in o.calls)
    assert not led.rows and not any(o.writes for o in outs)
    if case["model"].get("tools"):  # the attempts really happened, and all were refused
        assert sum(len(o.calls) for o in outs) >= 3


def test_the_session_hands_back_to_the_normal_lane_afterwards(monkeypatch):
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store(clock=Clock()))
    r = modality.start("S900", "GOAL_QUANT", "M5", None, "")
    ctx = {"page": {"modality_session": r["session_id"], "kind": "M5"}}
    end = run_turn(TurnIn(student_id="S900", text="", context={**ctx, "end": True}), model=Model(),
                   ledger=MemoryLedger())
    assert end.roleplay["status"] == "ended" and end.mode == "roleplay"
    plain = {"page": {"screen": "today"}, "goal": "GOAL_QUANT"}  # the app drops modality_session once it has ended
    nxt = run_turn(TurnIn(student_id="S900", text="what should I do next", context=plain), model=Model(),
                   ledger=MemoryLedger())
    assert nxt.lane == "main" and nxt.mode is None and nxt.roleplay is None
    assert nxt.offered and "end_roleplay" not in nxt.offered
