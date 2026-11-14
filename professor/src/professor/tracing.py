"""Optional Langfuse tracing for the Professor server (D015, T016). Off in the submitted build.

Copied from `app/tracing.py` (wbs/6.1-llm-tracing, 9581fc3) so both servers share one contract: the same
settings, off switch, probe and masking. When `app/` and `professor/` merge, keep one copy.

On only when LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY and LANGFUSE_HOST (or LANGFUSE_BASE_URL) are all set, the
`langfuse` extra is installed (`pip install .[tracing]`), FUNDA_TRACING is not "off", and the host answers a
2-second probe. Otherwise every helper is a no-op: `langfuse` is never imported and no network call is made
(PS section 5: no outbound call except the model provider). Settings come from environment variables only.

Text (prompts, replies, embedded text) is sent only when FUNDA_TRACE_CONTENT=1, and only for synthetic data.
Tracing errors are logged and swallowed; they never fail a request or a model call.

Contract shared with evals/tracing.py on wbs/2.2-harness.
"""

from __future__ import annotations

import logging
import os
import re
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from urllib.parse import urlparse

log = logging.getLogger(__name__)

BLOCKED_KEYS = re.compile(
    r"(image|png|jpe?g|page_text|ocr_text|raw_text|audio|student_name|full_name|roll_no|email|phone)", re.I
)
SAFE_KEYS = re.compile(r"(_hash|_sha256|_sha|_id|_count)$", re.I)
DATA_URI = re.compile(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]{64,}")

_client: Any = None
_state: dict[str, Any] = {"checked": False, "on": False, "why": ""}
_span_exporter: Any = None  # tests inject an in-memory OTel exporter


def _env(name: str) -> str | None:
    return os.environ.get(name) or None


def _host() -> str | None:
    return _env("LANGFUSE_HOST") or _env("LANGFUSE_BASE_URL")


def _reachable(url: str, timeout: float = 2.0) -> bool:
    u = urlparse(url)
    try:
        with socket.create_connection((u.hostname, u.port or (443 if u.scheme == "https" else 80)), timeout=timeout):
            return True
    except (OSError, ValueError):
        return False


def status() -> tuple[bool, str]:
    """(on, reason), decided once per process."""
    if _state["checked"]:
        return _state["on"], _state["why"]
    host = _host()
    if (_env("FUNDA_TRACING") or "").lower() in ("off", "0", "false", "no"):
        on, why = False, "FUNDA_TRACING=off"
    elif not (_env("LANGFUSE_PUBLIC_KEY") and _env("LANGFUSE_SECRET_KEY") and host):
        on, why = False, "no Langfuse keys"
    else:
        try:
            import langfuse  # noqa: F401

            on, why = True, f"Langfuse at {host}"
        except ImportError:
            on, why = False, "langfuse not installed (pip install .[tracing])"
        if on and not _reachable(host):
            on, why = False, f"Langfuse not reachable at {host}"
    _state.update(checked=True, on=on, why=why)
    if on:
        log.info("tracing on: %s", why)
    return on, why


def content_on() -> bool:
    return (_env("FUNDA_TRACE_CONTENT") or "") == "1"


def mask(*, data: Any, **_: Any) -> Any:
    """Withhold page text, media and student fields before export. A net, not a licence."""
    if isinstance(data, dict):
        return {k: ("[withheld]" if BLOCKED_KEYS.search(str(k)) and not SAFE_KEYS.search(str(k)) else mask(data=v))
                for k, v in data.items()}
    if isinstance(data, (list, tuple)):
        return [mask(data=v) for v in data]
    if isinstance(data, str):
        return DATA_URI.sub("[media withheld]", data)
    return data


def client() -> Any:
    global _client
    on, _ = status()
    if not on:
        return None
    if _client is None:
        from langfuse import Langfuse

        _client = Langfuse(
            public_key=_env("LANGFUSE_PUBLIC_KEY"),
            secret_key=_env("LANGFUSE_SECRET_KEY"),
            host=_host(),
            environment=_env("LANGFUSE_TRACING_ENVIRONMENT") or "dev",
            release=_env("FUNDA_RELEASE"),
            mask=mask,
            timeout=10,
            span_exporter=_span_exporter,
        )
    return _client


@contextmanager
def observe(name: str, *, as_type: str = "span", input: Any = None, metadata: dict | None = None,
            **kw: Any) -> Iterator[Any]:
    """An observation nested under the current one (or a new trace). Yields None when tracing is off.
    Exceptions from the wrapped code pass through untouched; tracing's own errors are swallowed."""
    lf = client()
    if lf is None:
        yield None
        return
    try:
        cm = lf.start_as_current_observation(name=name, as_type=as_type, input=input, metadata=metadata, **kw)
        obs = cm.__enter__()
    except Exception:  # noqa: BLE001
        log.warning("tracing: could not start %s", name, exc_info=True)
        yield None
        return
    try:
        yield obs
    except BaseException as e:
        _safe(obs.update, level="ERROR", status_message=f"{type(e).__name__}: {str(e)[:200]}")
        _safe(cm.__exit__, type(e), e, e.__traceback__)
        raise
    else:
        _safe(cm.__exit__, None, None, None)


def _safe(fn: Any, *a: Any, **k: Any) -> None:
    try:
        fn(*a, **k)
    except Exception:  # noqa: BLE001
        log.warning("tracing: %s failed", getattr(fn, "__name__", fn), exc_info=True)


def update(obs: Any, **kw: Any) -> None:
    if obs is not None:
        _safe(obs.update, **kw)


def score(obs: Any, name: str, value: Any, *, comment: str | None = None) -> None:
    if obs is None or value is None:
        return
    if isinstance(value, bool):
        _safe(obs.score, name=name, value=1.0 if value else 0.0, data_type="BOOLEAN", comment=comment)
    elif isinstance(value, (int, float)):
        _safe(obs.score, name=name, value=float(value), data_type="NUMERIC", comment=comment)
    else:
        _safe(obs.score, name=name, value=str(value)[:200], data_type="CATEGORICAL", comment=comment)


def current_trace_id() -> str | None:
    lf = client()
    if lf is None:
        return None
    try:
        return lf.get_current_trace_id()
    except Exception:  # noqa: BLE001
        return None


def flush() -> None:
    if _client is not None:
        _safe(_client.flush)
