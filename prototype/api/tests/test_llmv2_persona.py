"""LLM v2 step 13: the persona block, block 1b (docs/prd_v2/04c-agent-and-tools.md §5, AGT-04).

The text lives in prototype/api/persona/plux.md, versioned in git and hashed into each turn's trace. It sits right
after S0 (the fixed rules), so S0 + persona + tool schemas form the cached prefix. Counts use litellm.token_counter
(decided 2026-12-01: real token counts, from the tokenizer files litellm ships, so no download at runtime)."""

from __future__ import annotations

import pytest

from prototype.api import context as C

TEXT = "You are Plux. Short sentences, everyday words."


@pytest.fixture
def persona(tmp_path, monkeypatch):
    f = tmp_path / "plux.md"
    monkeypatch.setattr(C, "PERSONA_PATH", f)
    C.persona.cache_clear()
    yield f
    C.persona.cache_clear()


def _build(**kw):
    return C.build(C.Inputs(card={"goal": "x"}, message="hi", **kw), target=100_000)


def test_no_file_no_section(persona):
    assert C.persona() == ("", None)
    msgs, about = _build(persona="")
    assert "S0_persona" not in [p["section"] for p in msgs[0]["content"]]
    assert about["persona_hash"] is None


def test_file_is_read_and_hashed(persona):
    persona.write_text(TEXT + "\n")
    text, h = C.persona()
    assert text == TEXT and len(h) == 12
    persona.write_text(TEXT + " Changed.\n")
    C.persona.cache_clear()
    assert C.persona()[1] != h


def test_persona_sits_right_after_the_fixed_rules(persona):
    msgs, about = _build(persona=TEXT, tone="warm")
    keys = [p["section"] for p in msgs[0]["content"]]
    assert keys[:3] == ["S0", "S0_persona", "S1"]
    assert msgs[0]["content"][1]["text"] == TEXT
    assert about["persona_hash"] == C.persona_hash(TEXT)


def test_persona_is_never_cut():
    assert "S0_persona" in C.NEVER_CUT
    msgs, _ = C.build(C.Inputs(card={}, message="hi", persona=TEXT, summary="x " * 2000), target=50,
                      min_level=C.MAX_LEVEL)
    assert any(p["section"] == "S0_persona" for p in msgs[0]["content"])


def test_gather_carries_the_persona(persona, monkeypatch):
    persona.write_text(TEXT)
    monkeypatch.setattr(C, "frontier_of", lambda w, sid, page: [])
    monkeypatch.setattr(C, "tone_of", lambda sid: "")
    monkeypatch.setattr(C, "card_of", lambda w, sid: {})
    monkeypatch.setattr(C, "plan_of", lambda w, sid: {})
    monkeypatch.setattr(C, "frozen_s3", lambda thread: {})
    monkeypatch.setattr(C, "unsummarised", lambda thread: [])
    inp = C.gather(None, {"id": "th1", "student_id": "S1"}, message="hi")
    assert inp.persona == TEXT


def test_exact_tokens_counts_offline():
    n = C.exact_tokens("hello world, this is a test")
    assert 4 <= n <= 10


# ---- the budget checks on the shipped file (04c §9, §10) ----

SHIPPED = C.PERSONA_PATH


def _shipped() -> str:
    if not SHIPPED.exists():
        pytest.skip(f"no persona yet at {SHIPPED}: the text waits for the human's approval")
    return SHIPPED.read_text(encoding="utf-8").strip()


def test_persona_under_600_tokens():
    assert C.exact_tokens(_shipped()) <= C.PERSONA_CAP


def test_cache_floor_the_cached_prefix_reaches_1024_tokens():
    """Decided 2026-12-01: S0 (307) + a persona capped at 600 can't reach 1,024, so the check counts what the provider
    caches on the tool loop: the tool schemas, then S0 and the persona. Both tool lists, so a speech turn caches too."""
    import json

    from prototype.api import tools

    head = C.exact_tokens(C.S0) + C.exact_tokens(C.persona()[0])
    for speech in (False, True):
        assert head + C.exact_tokens(json.dumps(tools.openai_tools(speech=speech))) >= C.CACHE_FLOOR
