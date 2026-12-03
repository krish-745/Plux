"""D015 and R-269: every model call goes through the model door (prototype/api/modeldoor), which traces it in dev.
A new direct LiteLLM call anywhere else in the app fails here, whatever the import form. And the submitted build
traces nothing: tracing is off by default, the image has no Langfuse package, and only compose.tracing.yaml (dev)
turns it on. No database needed."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# the only app files that may touch litellm: the door (calls), its capability probe, and the door's own constructor
ALLOWED = {"prototype/api/llm.py", "prototype/api/modeldoor/door.py", "prototype/api/modeldoor/capabilities.py"}
# offline tools: kb's graph build, and kb.vectors' loader fallback (the app sets vectors.door_embed at start)
OFFLINE = ("kb/src/kb/ingest/", "kb/src/kb/vectors.py")
# the stream-1 planner CLI's own client (app/llm/client.py, with its own tracing hook). The API image copies app/ but
# never imports it: test_the_api_never_loads_the_planner_llm_client. plux/budget.py only holds the regex that counts.
LEGACY = {"app/llm/client.py"}
SCANNERS = {"prototype/api/plux/budget.py"}
USES = re.compile(r"(^\s*(import|from)\s+litellm\b|\blitellm\s*\.\s*\w+|__import__\(\s*['\"]litellm|import_module\(\s*['\"]litellm"
                  r"|\bfrom\s+litellm\b)", re.M)
CALLS = re.compile(r"\blitellm\s*\.\s*(a?completion|a?embedding|responses|aresponses|text_completion|transcription|"
                   r"atranscription|speech|aspeech|image_generation|moderation)\b")


def _sources():
    for base in ("prototype", "kb/src", "app"):
        for p in (ROOT / base).rglob("*.py"):
            rel = p.relative_to(ROOT).as_posix()
            if "/tests/" in rel or rel.startswith(OFFLINE):
                continue
            yield rel, p.read_text(encoding="utf-8")


def test_no_app_file_touches_litellm_outside_the_door():
    found = {rel for rel, src in _sources() if USES.search(src)} - LEGACY - SCANNERS
    assert found <= ALLOWED, f"direct LiteLLM use outside the model door: {sorted(found - ALLOWED)}"


def test_only_the_door_makes_litellm_calls():
    callers = {rel for rel, src in _sources() if CALLS.search(src)} - LEGACY
    assert callers <= {"prototype/api/modeldoor/door.py"}, f"model calls outside the door: {sorted(callers)}"


def test_the_api_never_loads_the_planner_llm_client():
    """app/llm/client.py calls LiteLLM itself. The API must not import it, directly or through another module."""
    import sys

    import prototype.api.main  # noqa: F401

    assert "app.llm.client" not in sys.modules and "app.pipeline" not in sys.modules


def test_the_door_traces_each_call_through_the_tracing_hook():
    src = (ROOT / "prototype/api/modeldoor/door.py").read_text(encoding="utf-8")
    assert "from app import tracing" in src and src.count("tracing.observe(") >= 2  # completion and embedding paths


def test_the_submitted_build_has_tracing_off():
    compose = (ROOT / "prototype/compose.yaml").read_text(encoding="utf-8")
    assert "FUNDA_TRACING: ${FUNDA_TRACING:-off}" in compose and "TRACING:" not in compose.replace("FUNDA_TRACING:", "")
    assert "LANGFUSE" not in compose
    dev = (ROOT / "prototype/compose.tracing.yaml").read_text(encoding="utf-8")
    assert 'TRACING: "1"' in dev and 'FUNDA_TRACING: "on"' in dev  # the dev overlay is the only switch
    docker = (ROOT / "prototype/api/Dockerfile").read_text(encoding="utf-8")
    assert "ARG TRACING=0" in docker and 'if [ "$TRACING" = "1" ]' in docker
    for lock in ("prototype/api/requirements.lock", "prototype/api/requirements.txt"):
        f = ROOT / lock
        if f.exists():
            assert "langfuse" not in f.read_text(encoding="utf-8").lower(), lock


def test_nothing_in_the_app_enables_litellm_callbacks():
    for rel, src in _sources():
        assert "success_callback" not in src and "failure_callback" not in src, rel
        assert "enable_litellm" not in src, rel
