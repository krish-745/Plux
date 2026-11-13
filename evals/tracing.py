"""Langfuse tracing for evals and dev runs. Never part of the shipped product (evals/langfuse/README.md).

Off unless LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY and LANGFUSE_HOST (or LANGFUSE_BASE_URL) are all set, in the
environment or in the repo's .env.local, and FUNDA_TRACING is not "off". When off, `langfuse` is never imported and
no network call is made (evals/tests/test_tracing.py). When on and the server is unreachable, the eval still runs:
export happens in a background thread and its errors are logged, never raised.

    from evals import tracing
    with tracing.run("evals", tags=["harness"]) as root:
        with tracing.step("students", as_type="evaluator") as s:
            tracing.score(s, "pass", True)
    tracing.finish()
"""
from __future__ import annotations

import os
import re
import subprocess
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent.parent
KEYS = ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
HOSTS = ("LANGFUSE_HOST", "LANGFUSE_BASE_URL")
SDK_PIN = "4.18.0"  # LiteLLM's langfuse callback needs >=4.7,<5 (evals/requirements-tracing.txt)

# Keys whose values never leave the laptop, even to our own Langfuse: page images, OCR text, real-student fields.
BLOCKED_KEYS = re.compile(r"(image|png|jpe?g|page_text|ocr_text|raw_text|audio|student_name|full_name|roll_no|email|phone)", re.I)
SAFE_KEYS = re.compile(r"(_hash|_sha256|_sha|_id|_count)$", re.I)  # image_hash, page_id: references, not content
DATA_URI =re.compile(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]{64,}")

_client = None
_state = {"checked": False, "on": False, "why": ""}
_span_exporter = None  # tests set an in-memory OTel exporter here to inspect the trace without a server


def _env_local() -> dict[str, str]:
    """LANGFUSE_* and FUNDA_TRACING from <repo>/.env.local (gitignored). Real env vars win."""
    p = ROOT / ".env.local"
    out: dict[str, str] = {}
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip().removeprefix("export ").strip(), v.strip().strip('"').strip("'")
        if k.startswith("LANGFUSE_") or k == "FUNDA_TRACING":
            out[k] = v
    return out


def _settings() -> dict[str, str]:
    s = _env_local()
    s.update({k: v for k, v in os.environ.items() if (k.startswith("LANGFUSE_") or k == "FUNDA_TRACING") and v})
    return s


def _reachable(url: str, timeout: float = 2.0) -> bool:
    """One TCP connect to the Langfuse host. A dead server would otherwise cost ~30 s of export retries."""
    import socket
    from urllib.parse import urlparse

    u = urlparse(url)
    try:
        with socket.create_connection((u.hostname, u.port or (443 if u.scheme == "https" else 80)), timeout=timeout):
            return True
    except OSError:
        return False


def status() -> tuple[bool, str]:
    """(on, reason). Decided once per process."""
    if _state["checked"]:
        return _state["on"], _state["why"]
    s = _settings()
    if s.get("FUNDA_TRACING", "").lower() in ("off", "0", "false", "no"):
        on, why = False, "FUNDA_TRACING=off"
    elif not all(s.get(k) for k in KEYS) or not any(s.get(h) for h in HOSTS):
        on, why = False, "no Langfuse keys (set them in .env.local, see evals/langfuse/README.md)"
    else:
        host = s.get("LANGFUSE_HOST") or s.get("LANGFUSE_BASE_URL")
        try:
            import langfuse  # noqa: F401
            on, why = True, f"Langfuse at {host}"
        except ImportError:
            on, why = False, "langfuse not installed (pip install -r evals/requirements-tracing.txt)"
        if on and not _reachable(host):
            on, why = False, f"Langfuse server not reachable at {host} (is Tailscale up?)"
    _state.update(checked=True, on=on, why=why)
    return on, why


def mask(*, data: Any, **_: Any) -> Any:
    """Drop blocked keys and inline base64 media before anything is exported."""
    if isinstance(data, dict):
        return {k: ("[withheld]" if BLOCKED_KEYS.search(str(k)) and not SAFE_KEYS.search(str(k)) else mask(data=v))
                for k, v in data.items()}
    if isinstance(data, (list, tuple)):
        return [mask(data=v) for v in data]
    if isinstance(data, str):
        return DATA_URI.sub("[media withheld]", data)
    return data


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def client():
    """The Langfuse client, or None when tracing is off."""
    global _client
    on, _ = status()
    if not on:
        return None
    if _client is None:
        from langfuse import Langfuse

        s = _settings()
        _client = Langfuse(
            public_key=s["LANGFUSE_PUBLIC_KEY"],
            secret_key=s["LANGFUSE_SECRET_KEY"],
            host=s.get("LANGFUSE_HOST") or s.get("LANGFUSE_BASE_URL"),
            environment=s.get("LANGFUSE_TRACING_ENVIRONMENT", "dev"),
            release=_git("rev-parse", "--short", "HEAD") or None,
            mask=mask,
            timeout=10,
            span_exporter=_span_exporter,
        )
    return _client


@contextmanager
def run(name: str, *, session_id: str | None = None, tags: list[str] | None = None,
        metadata: dict | None = None, version: str | None = None, input: Any = None) -> Iterator[Any]:
    """A root trace. Yields the root observation, or None when tracing is off."""
    lf = client()
    if lf is None:
        yield None
        return
    from langfuse import propagate_attributes

    branch = _git("rev-parse", "--abbrev-ref", "HEAD")
    meta = {"branch": branch, "handle": _git("config", "funda.handle"), **(metadata or {})}
    meta = {k: str(v) for k, v in meta.items() if v not in (None, "")}  # propagated metadata must be strings
    with lf.start_as_current_observation(name=name, as_type="span", input=input, version=version) as root:
        with propagate_attributes(trace_name=name, session_id=session_id, version=version, metadata=meta,
                                  tags=[t for t in [*(tags or []), branch] if t]):
            yield root


def step(name: str, *, as_type: str = "span", input: Any = None, metadata: dict | None = None):
    """A child observation of the current trace. as_type: span, evaluator, retriever, generation, embedding,
    tool, agent, chain, guardrail. A no-op context (yields None) when tracing is off."""
    lf = client()
    if lf is None:
        return nullcontext(None)
    return lf.start_as_current_observation(name=name, as_type=as_type, input=input, metadata=metadata)


def score(obs: Any, name: str, value: Any, *, comment: str | None = None) -> None:
    """Attach a score to an observation. bool -> BOOLEAN, number -> NUMERIC, anything else -> CATEGORICAL."""
    if obs is None or value is None:
        return
    if isinstance(value, bool):
        obs.score(name=name, value=1.0 if value else 0.0, data_type="BOOLEAN", comment=comment)
    elif isinstance(value, (int, float)):
        obs.score(name=name, value=float(value), data_type="NUMERIC", comment=comment)
    else:
        obs.score(name=name, value=str(value)[:200], data_type="CATEGORICAL", comment=comment)


def end(obs: Any, *, output: Any = None, level: str | None = None, status_message: str | None = None) -> None:
    if obs is not None:
        obs.update(output=output, level=level, status_message=status_message)


def trace_url() -> str | None:
    lf = client()
    if lf is None:
        return None
    try:
        return lf.get_trace_url()
    except Exception:  # noqa: BLE001  the URL is a convenience; never fail a run over it
        return None


def finish() -> None:
    """Flush before a short-lived process exits. Safe when off."""
    if _client is not None:
        _client.flush()


def enable_litellm(*, content: bool = False) -> bool:
    """Opt-in for other streams' dev scripts: send every LiteLLM call to Langfuse. Returns False (and changes
    nothing) when tracing is off. Never call this from app/ code that ships (PS section 5).

    By default only metadata goes (model, tokens, cost, latency, errors): LiteLLM's callback builds its own
    client, so `mask` above does not reach prompt text, and prompts can hold exam OCR text. Pass content=True
    only for runs on synthetic data. UNVERIFIED against a live server; pending the tech lead's decision on
    the "LiteLLM logging callbacks stay off" rule (evals/langfuse/README.md)."""
    on, _ = status()
    if not on:
        return False
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no price-map fetch from GitHub at import
    import litellm

    litellm.turn_off_message_logging = not content
    for k, v in _settings().items():  # LiteLLM's callback reads os.environ
        os.environ.setdefault(k, v)
    if "langfuse" not in litellm.success_callback:
        litellm.success_callback.append("langfuse")
    if "langfuse" not in litellm.failure_callback:
        litellm.failure_callback.append("langfuse")
    return True
