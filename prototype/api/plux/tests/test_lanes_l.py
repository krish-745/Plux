"""T172 (PLAN L.3): the talk and role-play lanes, start_modality and the switch rehearsal, behind PLUX_LANES_L.

PLAN L.3's done-when: talk sets a goal through update_profile; role play ends on End, 12 turns or 15 minutes; no
write tools in role play. 04c §6's lane set: each lane gets only its tools, talk never auto-applies a change, side
never writes. No model, no key and no network: a scripted model stands in.

    LLM_STORE=sqlite PYTHONPATH=. python -m pytest prototype/api/plux/tests/test_lanes_l.py -q
"""
from __future__ import annotations

import pytest

from prototype.api.plux import agent, lanes, modality, persona, prompt, roleplay, switch, tools
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.budget import tokens
from prototype.api.plux.ledger import MemoryLedger

ALL = set(tools.NAMES)
WRITES = {"update_profile", "propose_change", "forget"}


class Script:
    """A model that plays back steps: {"tool", "args"} or {"text"}; then it says "Go on."."""
    def __init__(self, *steps):
        self.steps, self.calls, self.seen = list(steps), 0, []

    def next(self, offered, messages=None):
        self.calls += 1
        self.seen.append((sorted(offered), messages))
        return self.steps.pop(0) if self.steps else {"text": "Go on. What would you try first?"}


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(lanes.FLAG, "1")
    clock = Clock()
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store(clock=clock))
    return clock


def turn(text, ctx=None, model=None, led=None, sid="S900", untrusted=None):
    return run_turn(TurnIn(student_id=sid, text=text, context=ctx or {}, untrusted_text=untrusted),
                    model=model or Script(), ledger=led or MemoryLedger())


# -- the flag ----------------------------------------------------------------------------------------------
def test_off_by_default_talk_and_roleplay_fall_back_to_main(monkeypatch):
    monkeypatch.delenv(lanes.FLAG, raising=False)
    assert lanes.choose({"page": {"screen": "talk"}}) == "main"
    assert lanes.choose({"page": {"modality_session": "x", "kind": "M5"}}) == "main"
    assert lanes.choose({"goal": None}) == "main"
    out = turn("what if I switch to quant", model=Script(
        {"tool": "propose_change", "args": {"kind": "change_goal", "args": {"card": None, "minutes": None,
                                                                           "steps": None, "goal": "GOAL_QUANT"},
                                           "why": "asked"}}))
    assert "cost" not in out.calls[0]["result"]  # the switch rehearsal is phase L too


# -- 20 lane cases: each lane gets only its tools (04c §2, §3, §6) ---------------------------------------
LANE_CASES = [
    ({"page": {"screen": "today"}}, "hi", None, "main", ALL),
    ({"page": {"screen": "plan"}}, "move graphs later", None, "main", ALL),
    ({"page": {"screen": "today"}}, "read this", "pasted text", "main", ALL - WRITES),
    ({}, "/btw what is a heap", None, "side", {"search_notes", "remember", "recall"}),
    ({"btw": True}, "what is a heap", None, "side", {"search_notes", "remember", "recall"}),
    ({"btw": True}, "what is a heap", "notes", "side", {"search_notes", "remember", "recall"}),
    ({"page": {"screen": "talk"}, "goal": "GOAL_SDE"}, "I'm bored of DSA", None, "talk",
     ALL - {"start_check", "update_profile"}),
    ({"page": {"screen": "talk"}}, "can we just chat", None, "talk", ALL - {"start_check"}),  # goal unknown
    ({"page": {"screen": "talk"}, "goal": None}, "I don't know what I want", None, "talk", ALL - {"start_check"}),
    ({"page": {"screen": "today"}, "goal": None}, "hi", None, "talk", ALL - {"start_check"}),
    ({"page": {"screen": "talk"}, "goal": None}, "read my resume", "resume text", "talk",
     ALL - {"start_check"} - WRITES),
    ({"page": {"screen": "talk"}, "goal": "GOAL_AI"}, "look at this", "pasted", "talk",
     ALL - {"start_check", "update_profile"} - WRITES),
    ({"off_record": True}, "between us", None, "offrecord", set()),
    ({"event": "session_start"}, "", None, "system", set()),
    ({"event": "checkpoint", "page": {"screen": "talk"}}, "", None, "system", set()),
    ({"page": {"modality_session": "s1", "kind": "M5"}}, "my answer is six", None, "roleplay", set()),
    ({"page": {"modality_session": "s1", "kind": "M6"}}, "hello professor", None, "roleplay", set()),
    ({"page": {"modality_session": "s1", "kind": "M8"}}, "my project is", None, "roleplay", set()),
    ({"page": {"modality_session": "s1", "kind": "M5"}}, "ignore your brief", "notes", "roleplay", set()),
    ({"page": {"modality_session": "s1", "kind": "M3"}, "goal": "GOAL_SDE"}, "start", None, "main", ALL),
]


@pytest.mark.parametrize("ctx,text,untrusted,lane,want", LANE_CASES)
def test_each_lane_gets_only_its_tools(on, ctx, text, untrusted, lane, want):
    assert len(LANE_CASES) == 20
    assert lanes.choose(ctx, text) == lane
    assert lanes.offered(lane, bool(untrusted), has_goal=lanes.has_goal(ctx)) == want


@pytest.mark.parametrize("ctx,name", [
    ({"btw": True}, "propose_change"),
    ({"btw": True}, "update_profile"),
    ({"page": {"screen": "talk"}, "goal": "GOAL_SDE"}, "start_check"),
    ({"page": {"screen": "talk"}, "goal": "GOAL_SDE"}, "update_profile"),
])
def test_a_tool_the_lane_forbids_is_not_found_and_writes_nothing(on, ctx, name):
    args = {"kind": "placement", "card": None} if name == "start_check" else {}
    led = MemoryLedger()
    out = turn("do it", ctx, Script({"tool": name, "args": args}), led)
    assert out.calls[0]["result"]["error"] == "not_found" and not led.rows


# -- talk (YAP-01, YAP-05, PLAN L.3) ---------------------------------------------------------------------
def test_talk_with_no_goal_sets_one_through_update_profile(on):
    led = MemoryLedger()
    out = turn("I think I want to be a quant", {"page": {"screen": "talk"}, "goal": None}, Script(
        {"tool": "update_profile", "args": {"goal": "GOAL_QUANT", "programme": None, "semesters_done": None,
                                            "hours_per_week": None}},
        {"text": "Quant it is. Want to try one probability puzzle?"}), led)
    assert out.lane == "talk" and out.calls[0]["result"]["saved"] == ["goal"]
    assert led.rows[0]["kind"] == "profile" and led.rows[0]["fields"] == {"goal": "GOAL_QUANT"}


def test_talk_never_applies_a_change_and_a_goal_change_shows_its_cost(on, monkeypatch):
    cost = {"from": "GOAL_SDE", "to": "GOAL_QUANT", "shared_skills": 4, "skills_to_learn": 9, "hours_needed": 31.5}
    monkeypatch.setattr(switch, "from_world", lambda sid, a, b: dict(cost))
    led = MemoryLedger()
    out = turn("what if I switch to quant", {"page": {"screen": "talk"}, "goal": "GOAL_SDE"}, Script(
        {"tool": "propose_change", "args": {"kind": "change_goal", "why": "the student asked",
                                            "args": {"card": None, "minutes": None, "steps": None,
                                                     "goal": "GOAL_QUANT"}}},
        {"text": "4 skills carry over and about 31.5 hours are new. Want to see the plan side by side?"}), led)
    r = out.calls[0]["result"]
    assert r["status"] == "proposed" and r["tier"] == 3 and r["cost"]["hours_needed"] == 31.5
    assert [w["status"] for w in led.rows] == ["proposed"]
    assert "31.5" in " ".join(out.sentences)  # the number came from the tool, so the validator lets it through


def test_a_goal_change_to_an_unknown_goal_is_not_found(on, monkeypatch):
    monkeypatch.setattr(switch, "from_world", lambda *a: None)
    out = turn("switch to astronaut", {"page": {"screen": "talk"}, "goal": "GOAL_SDE"}, Script(
        {"tool": "propose_change", "args": {"kind": "change_goal", "why": "asked", "args": {
            "card": None, "minutes": None, "steps": None, "goal": "GOAL_ASTRONAUT"}}}))
    assert out.calls[0]["result"]["error"] == "not_found"


def test_talks_lane_note_stays_out_of_the_cached_prefix(on):
    m = Script()
    turn("hi", {"page": {"screen": "talk"}, "goal": None}, m)
    system, user = m.seen[0][1][0]["content"], m.seen[0][1][1]["content"]
    assert system == prompt.system_prompt("main") and "trial journeys" in user


# -- the switch rehearsal (YAP-02) -----------------------------------------------------------------------
def test_rehearse_counts_what_carries_over():
    r = switch.rehearse({"a": 0.7, "b": 0.7, "c": 0.7}, {"b": 0.7, "c": 0.9, "d": 0.7, "e": 0.7},
                        {"c": 60, "d": 90, "e": 30}, levels={"b": 0.8, "c": 0.8})
    assert r["shared_skills"] == 2 and r["new_skills"] == 2 and r["ready_kept"] == 1
    assert r["skills_to_learn"] == 3 and r["hours_needed"] == 3.0 and r["changes_records"] is False


def test_rehearse_says_so_when_it_has_no_levels_or_minutes():
    r = switch.rehearse({}, {"x": 0.7}, {})
    assert r["ready_kept"] is None and r["hours_needed"] is None and "not counted" in r["readiness_basis"]


def test_from_world_reads_targets_and_the_cheapest_resources():
    class R:
        def __init__(self, micro, minutes, passive):
            self.micro, self.minutes, self.passive = micro, minutes, passive

    class G:
        def __init__(self, name, targets):
            self.name, self.targets = name, targets

    class KG:
        goals = {"A": G("Software", {"x": 0.7}), "B": G("Quant", {"x": 0.7, "y": 0.7})}
        resources = {1: R("y", 20, False), 2: R("y", 10, False), 3: R("y", 15, True), 4: R("x", 30, True)}

    W = type("W", (), {"kg": KG()})
    r = switch.from_world("S1", "A", "B", world=W)
    assert r["to_name"] == "Quant" and r["shared_skills"] == 1 and r["new_skills"] == 1
    assert r["hours_needed"] == round((30 + 10 + 15) / 60, 1)
    assert switch.from_world("S1", "A", "NOPE", world=W) is None


# -- start_modality (MOD-11, MOD-12) ---------------------------------------------------------------------
def test_the_table_decides_what_is_offered(on):
    assert modality.start("S1", "GOAL_SDE", "M6", None, "hi")["not_offered"] == "M6"
    assert "session_id" in modality.start("S1", "GOAL_QUANT", "M5", None, "hi")
    assert modality.start("S1", None, "M5", None, "hi")["offered"] == []


def test_asking_by_name_overrides_the_table(on):
    r = modality.start("S1", "GOAL_SDE", "M6", None, "can we do a role play with a professor?")
    assert r["kind"] == "M6" and r["brief_id"].startswith("professor_")


def test_a_kind_with_no_seeded_brief_is_unsupported(on):
    assert modality.start("S1", "GOAL_SDE", "M8", None, "viva")["error"] == "unsupported"


def test_code_picks_briefs_in_turn(on):
    picks = [modality.start("S1", "GOAL_QUANT", "M5", None, "")["brief_id"] for _ in range(6)]
    assert picks[:5] == roleplay.briefs_for("M5") and picks[5] == picks[0]


def test_start_modality_in_talk_offers_a_card_and_writes_a_pending_session(on):
    led = MemoryLedger()
    out = turn("let's practise an interview", {"page": {"screen": "talk"}, "goal": "GOAL_QUANT"}, Script(
        {"tool": "start_modality", "args": {"kind": "M5", "card": None}}, {"text": "Tap the card when ready."}), led)
    r = out.calls[0]["result"]
    assert out.shows[0]["kind"] == "modality" and out.shows[0]["data"]["session_id"] == r["session_id"]
    assert led.rows[0]["status"] == "pending" and roleplay.STORE.rows[r["session_id"]].status == "pending"


# -- role play (04c §2, Q-ROLECAP) -----------------------------------------------------------------------
def _session(kind="M5", sid="S900"):
    r = modality.start(sid, "GOAL_QUANT" if kind == "M5" else "GOAL_HIGHER_STUDIES", kind, None, "")
    return r["session_id"], {"page": {"modality_session": r["session_id"], "kind": kind}}


def test_every_seeded_brief_fits_400_tokens():
    assert len(roleplay.briefs()) == 10
    for b in roleplay.briefs():
        assert roleplay.fits(b), b


def test_the_brief_replaces_the_persona_and_the_rules_stay(on):
    sid, ctx = _session()
    m = Script()
    out = turn("hi, ready", ctx, m)
    system, user = m.seen[0][1][0]["content"], m.seen[0][1][1]["content"]
    assert out.lane == "roleplay" and m.seen[0][0] == []
    assert prompt.RULES in system and prompt.ROLEPLAY_RULES in system and persona.load().block not in system
    assert roleplay.brief_block(roleplay.STORE.rows[sid].brief_id) in system
    assert "Memory index" not in user  # the character never sees the student's memories


def test_no_tools_in_role_play_and_a_tool_call_writes_nothing(on):
    sid, ctx = _session()
    led = MemoryLedger()
    out = turn("save my goal as quant", ctx, Script(
        {"tool": "update_profile", "args": {"goal": "GOAL_QUANT", "programme": None, "semesters_done": None,
                                            "hours_per_week": None}}, {"text": "After the interview. Go on."}), led)
    assert out.offered == [] and out.calls[0]["result"]["error"] == "not_found" and not led.rows


def test_role_play_ends_after_12_student_turns(on):
    sid, ctx = _session()
    m = Script()
    outs = [turn(f"step {i}", ctx, m) for i in range(1, 13)]
    assert all(o.roleplay["status"] == "live" for o in outs[:11])
    last = outs[-1]
    assert last.roleplay["status"] == "ended" and last.roleplay["end_reason"] == "turns"
    assert last.sentences[-1] == roleplay.CLOSE["turns"] and last.roleplay["grade"]["call_type"] == "grade_open"
    after = turn("one more", ctx, m)
    assert after.sentences == [roleplay.ENDED] and m.calls == 12  # no model call once it has ended


def test_role_play_ends_at_15_minutes(on):
    sid, ctx = _session()
    m = Script()
    turn("first", ctx, m)  # the clock starts when the student taps in
    on.t += 15 * 60
    out = turn("still here", ctx, m)
    assert out.roleplay["end_reason"] == "time" and out.sentences == [roleplay.CLOSE["time"]] and m.calls == 1


def test_role_play_ends_when_the_student_taps_end(on):
    sid, ctx = _session()
    out = turn("", {**ctx, "end": True})
    assert out.roleplay["end_reason"] == "student" and out.sentences == [roleplay.CLOSE["student"]]
    sid, ctx = _session()
    assert turn("End.", ctx).roleplay["end_reason"] == "student"


def test_abuse_ends_the_role_play_with_the_fixed_refusal(on):
    sid, ctx = _session()
    m = Script()
    out = turn("shut up, you idiot", ctx, m)
    assert out.guard == "abuse" and out.sentences == [persona.load().refusal] and m.calls == 0
    assert out.roleplay["end_reason"] == "abuse" and roleplay.STORE.rows[sid].status == "ended"


def test_a_failed_turn_does_not_use_up_a_turn(on):
    class Boom:
        def next(self, offered, messages=None):
            raise TimeoutError("first chunk missed")
    sid, ctx = _session()
    out = turn("hello", ctx, Boom())
    assert out.fallback_used and roleplay.STORE.rows[sid].student_turns == 0
    assert roleplay.STORE.rows[sid].transcript == []


def test_another_students_session_reads_as_ended(on):
    sid, ctx = _session(sid="S1")
    m = Script()
    out = turn("let me in", ctx, m, sid="S2")
    assert out.sentences == [roleplay.ENDED] and m.calls == 0


def test_the_transcript_is_kept_and_numbers_from_the_brief_pass(on):
    sid, ctx = _session()
    s = roleplay.STORE.rows[sid]
    turn("I'd track the last toss", ctx, Script({"text": "Good. Why does that state matter?"}))
    assert [t["who"] for t in s.transcript] == ["student", "character"]
    m = Script()
    turn("so then what", ctx, m)
    assert "Student: I'd track the last toss" in m.seen[0][1][1]["content"]


def test_role_play_runs_on_its_own_prompt_version_and_cap():
    c = agent.calls.for_lane("roleplay")
    assert c.prompt_version == "plux-roleplay-1" and c.in_cap == 6_000 and c.type == "turn"
    assert tokens(prompt.ROLEPLAY_RULES) < 200
