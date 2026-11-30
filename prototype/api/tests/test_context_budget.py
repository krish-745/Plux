"""WP 2 (Part 2 §2.1, §2.5): the context assembler. Pure checks on `context.build`, plus one retry check."""

from __future__ import annotations

import json
import random

import pytest

from prototype.api import context


@pytest.fixture(autouse=True)
def _part2_budget(monkeypatch):
    """The budget mechanics at the Part 2 sizes (9K / 3K / 1.5K); the 30 Nov defaults are 50K / 35K / 10K (04i §2)."""
    monkeypatch.setenv("CHAT_CONTEXT_TARGET", "9000")
    monkeypatch.setenv("CHAT_RECENT_TOKENS", "3000")
    monkeypatch.setenv("CHAT_FOLD_TOKENS", "1500")
from prototype.api.context import Inputs


def _blob(rng: random.Random, n: int) -> str:
    words = ["stack", "queue", "CSX06", "graph", "dynamic_programming", "v3", "evenings", "लेकिन", "theek", "hai"]
    return " ".join(rng.choice(words) for _ in range(n))


def _oversized(rng: random.Random, sid: str) -> Inputs:
    """Everything bigger than its cap: a long card, 80 memory lines, a long summary, 60 long turns, many passages."""
    turns = [{"id": i, "role": "student" if i % 2 else "professor", "kind": "main", "intent": None,
              "text": _blob(rng, rng.randint(20, 400))} for i in range(1, 61)]
    return Inputs(
        tone="Warm and encouraging: " + _blob(rng, 200),
        card={"goal": "GOAL_AI", "goal_id": "GOAL_AI", "weekly_hours": 12, "semester": 5, "id": sid,
              "preferences": [_blob(rng, 40) for _ in range(20)]},
        memory_lines=[f"- [about] fact-{i} (id {i}): " + _blob(rng, 25) for i in range(80)],
        session_notes=[_blob(rng, 150) for _ in range(3)],
        summary=_blob(rng, 900),
        turns=turns,
        plan={"plan_version": 7, "this_semester_courses": ["CSX06", "CSX07"] * 10,
              "this_week_topics": [f"topic_{i}" for i in range(40)],
              "recent_evidence": [{"topic": "stack_ops", "score": 0.8, "day": 3.0}] * 3,
              "readiness": {"goal": "AI", "proven": 3, "practising": 4, "topics": 30, "has_topic_map": True}},
        page={"screen": "plan", "view": "week", "showing": [f"topic_{i}" for i in range(30)]},
        facts={"intent": "explain_topic", "notes": [{"id": f"N{i}", "text": _blob(rng, 500)} for i in range(10)]},
        memory_bodies=[_blob(rng, 200) for _ in range(5)],
        message=_blob(rng, 600),
    )


def _v(msgs: list[dict]) -> dict:
    assert msgs[-1]["role"] == "user"
    return json.loads(msgs[-1]["content"].split("\n\n")[-1])


def test_property_never_over_target_never_drops_a_kept_section_and_is_stable():
    rng = random.Random(7)
    for i in range(200):
        window = [4096, 8192, 32768, 1_000_000][i % 4]
        target = context.target_for(window, 700)
        inp = _oversized(rng, f"S{i:03d}")
        msgs, about = context.build(inp, target=target)
        assert about["tokens"] <= target, (window, about)
        blocks = {b["section"]: b["text"] for b in msgs[0]["content"]}
        assert blocks["S0"] == context.S0
        assert blocks["S1"].startswith("How to talk:") and blocks["S2"].startswith("Student card:")
        v = _v(msgs)
        assert v["plan"]["plan_version"] == 7 and v["plan"]["recent_evidence"]
        assert v["page"]["screen"] == "plan" and v["student_message"]
        again, about2 = context.build(inp, target=target)
        assert json.dumps(again, sort_keys=True) == json.dumps(msgs, sort_keys=True) and about2 == about


def test_s0_is_byte_identical_across_students_and_under_its_cap():
    rng = random.Random(1)
    a, _ = context.build(_oversized(rng, "S001"), target=9000)
    b, _ = context.build(_oversized(rng, "S002"), target=9000)
    assert a[0]["content"][0] == b[0]["content"][0]
    assert context.est(context.S0) <= context.CAPS["S0"]


def test_sections_come_in_the_fixed_order():
    rng = random.Random(2)
    msgs, about = context.build(_oversized(rng, "S003"), target=30000)
    order = [b["section"] for b in msgs[0]["content"]]
    assert order == ["S0", "S1", "S2", "S3_index", "S3_notes", "S4"]
    assert [m["role"] for m in msgs[1:]][-1] == "user"
    roles = [m["role"] for m in msgs[1:]]
    assert roles[0] == "user" and all(x != y for x, y in zip(roles, roles[1:]))  # alternation, user first


def test_a_small_target_shrinks_in_order_and_keeps_the_floor():
    rng = random.Random(3)
    inp = _oversized(rng, "S004")
    _, loose = context.build(inp, target=30000)
    _, tight = context.build(inp, target=4000)
    assert loose["level"] < tight["level"]
    assert tight["sections"]["S0"] == loose["sections"]["S0"]


class _Res:
    def __init__(self, ok: bool, kind: str | None):
        self.ok, self.error_kind = ok, kind


class _Stream:
    def __init__(self, pieces, res):
        self.pieces, self.result = pieces, None
        self._res = res

    def __iter__(self):
        def gen():
            yield from self.pieces
            self.result = self._res
        return gen()

    def events(self):  # the door's stream gives ("thinking"|"text", piece); this stub only has text
        it = iter(self)
        try:
            for p in it:
                yield ("text", p)
        finally:
            it.close()


class _LLM:
    """A stub door: the first reply call overflows the window, the second answers."""

    class ds:
        llm_fake = False

    def __init__(self):
        self.calls = 0
        self.fallbacks = []

    def stream(self, kind, msgs):
        self.calls += 1
        if self.calls == 1:
            return _Stream([], _Res(False, "context_window"))
        return _Stream(["Your goal is still AI. ", "Keep going."], _Res(True, None))

    def note_fallback(self, kind, why):
        self.fallbacks.append(why)


def test_a_context_window_error_gets_exactly_one_tighter_retry(client, monkeypatch):
    from prototype.api import professor
    from prototype.api.engine import world

    w = world()
    sid = list(w.student_ids)[0]
    stub = _LLM()
    levels = []
    real = context.assemble

    def spy(*a, **k):
        levels.append(k.get("min_level", 0))
        return real(*a, **k)

    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor.context, "assemble", spy)
    r = professor.turn(w, sid, "why did my plan change?")
    assert stub.calls == 2 and len(levels) == 2 and levels[1] > levels[0]
    assert r["source"] == "llm" and "Keep going." in r["text"]
    assert r["context"]["sections"]["S0"] > 0
