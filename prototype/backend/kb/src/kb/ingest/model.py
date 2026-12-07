"""The model calls a live upload makes, through LiteLLM, configured only by env vars (LLM_MODEL, LLM_API_KEY,
LLM_API_BASE, EMBEDDING_MODEL; PS section 5). Each call has a type and a prompt version, and its answer is cached in
kg_llm_cache by (type, version, model, input hash): the model is not repeatable at temperature 0 (63% of pieces got the
same skills on a second run in the 2026-12-01 tests), so caching is what makes "same file, same answer" true.

Every call is bounded by us: LiteLLM gets max_retries=0 and a 300 s timeout, and retry() makes at most 3 attempts with
at most 60 s between them, so one call's worst case is about 17 minutes (under the worker's 30-minute heartbeat limit).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

log = logging.getLogger("kb.ingest.model")
TIMEOUT_S = 300  # a 40-piece tagging call took up to 25 s in tests; vision pages under 10 s
RETRIES = 2
MAX_WAIT_S = 60.0
sleep = time.sleep  # tests replace it with a recorder
heartbeat = None  # the worker sets a callable, called on the main thread after every finished provider call


class ConfigError(RuntimeError):
    """The model isn't set up (no model name, a wrong key, no access): retrying can't help, and the file is fine."""


def beat():
    if heartbeat is not None:
        heartbeat()


def _retry_after(e) -> float | None:
    """Seconds the provider asked us to wait (a 429's Retry-After header), capped at MAX_WAIT_S; None when absent."""
    headers = getattr(getattr(e, "response", None), "headers", None) or {}
    try:
        return min(max(float(headers.get("retry-after")), 0.0), MAX_WAIT_S)
    except (TypeError, ValueError):
        return None


def retry(fn):
    """fn() with at most RETRIES more attempts on errors worth retrying: no status (network), 408, 429 and 5xx.
    401 and 403 raise ConfigError; any other 4xx raises at once."""
    for attempt in range(RETRIES + 1):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001  litellm maps provider errors to its own types
            status = getattr(e, "status_code", None)
            if status in (401, 403):
                raise ConfigError(f"{type(e).__name__}: {str(e)[:200]}") from e
            transient = status is None or status in (408, 429) or status >= 500
            if attempt == RETRIES or not transient:
                raise
            wait = _retry_after(e)
            wait = min(2 * 2 ** attempt, MAX_WAIT_S) if wait is None else wait
            log.warning("model call failed (%s: %s); retry in %ss", type(e).__name__, str(e)[:200], wait)
            sleep(wait)


def _key(kind: str, version: str, payload) -> str:
    raw = json.dumps([kind, version, os.environ.get("LLM_MODEL", ""), payload], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get(conn, kind: str, version: str, payload):
    """The stored answer for this input, or None."""
    if conn is None:
        return None
    row = conn.execute("SELECT response FROM kg_llm_cache WHERE key = %s", (_key(kind, version, payload),)).fetchone()
    return row[0] if row else None


def put(conn, kind: str, version: str, payload, value):
    """Store value for this input and return what is stored: when another worker stored first, its answer wins, so two
    workers missing the same key end with the same answer."""
    if conn is None:
        return value
    key = _key(kind, version, payload)
    row = conn.execute("INSERT INTO kg_llm_cache (key, kind, version, response) VALUES (%s, %s, %s, %s::jsonb)"
                       " ON CONFLICT (key) DO NOTHING RETURNING response", (key, kind, version, json.dumps(value))).fetchone()
    if row is None:
        row = conn.execute("SELECT response FROM kg_llm_cache WHERE key = %s", (key,)).fetchone()
    conn.commit()
    return row[0]


def cached(conn, kind: str, version: str, payload, call):
    """call() once per (kind, version, model, payload); later calls read kg_llm_cache. conn None: no cache."""
    have = get(conn, kind, version, payload)
    if have is not None:
        return have
    out = call()
    beat()
    return put(conn, kind, version, payload, out)


def cached_many(conn, kind: str, version: str, payloads: list, call, workers: int = 4) -> list:
    """cached() for many inputs. Misses run in parallel threads (no database use there); each success is stored and
    committed as it arrives, so a later failure keeps the pages already read. The first error is raised only after
    every call has finished."""
    keys = [_key(kind, version, p) for p in payloads]
    have = {}
    if conn is not None:
        have = dict(conn.execute("SELECT key, response FROM kg_llm_cache WHERE key = ANY(%s)", (keys,)).fetchall())
    first = {}
    for i, k in enumerate(keys):
        first.setdefault(k, i)
    todo = [i for k, i in first.items() if k not in have]  # each missing key once (identical pages: one call)
    error = None
    if todo:
        with ThreadPoolExecutor(max(1, min(workers, len(todo)))) as ex:
            futures = {ex.submit(call, payloads[i]): i for i in todo}
            for f in as_completed(futures):
                i = futures[f]
                try:
                    out = f.result()
                except Exception as e:  # noqa: BLE001  keep the others; raise after all have finished
                    error = error or e
                    continue
                beat()
                have[keys[i]] = put(conn, kind, version, payloads[i], out)
    if error is not None:
        raise error
    return [have[k] for k in keys]


def _litellm():
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no fetch of the price list (PS section 5)
    import litellm
    return litellm


def complete(messages: list[dict], max_tokens: int = 16000) -> dict:
    """One chat call, retried by retry(). Returns {text, secs, in, out}.
    shortcut: no circuit breaker; an upload is a background job that fails with a message, so the app stays up."""
    model = os.environ.get("LLM_MODEL")
    if not model:
        raise ConfigError("LLM_MODEL is not set")
    litellm = _litellm()
    t = time.time()
    r = retry(lambda: litellm.completion(
        model=model, messages=messages, temperature=0, max_tokens=max_tokens,
        api_key=os.environ.get("LLM_API_KEY") or None, api_base=os.environ.get("LLM_API_BASE") or None,
        reasoning_effort=os.environ.get("LLM_REASONING_EFFORT") or None, drop_params=True,
        timeout=TIMEOUT_S, max_retries=0))
    u = getattr(r, "usage", None)
    return {"text": r.choices[0].message.content or "", "secs": round(time.time() - t, 1),
            "in": getattr(u, "prompt_tokens", 0), "out": getattr(u, "completion_tokens", 0)}


def embedder():
    """An Embed for EMBEDDING_MODEL with our bound (300 s, no SDK retries) and retry() around each call."""
    from kb import vectors
    if not os.environ.get("EMBEDDING_MODEL"):
        raise ConfigError("EMBEDDING_MODEL is not set")
    _litellm()
    emb = vectors.litellm_embed(timeout=TIMEOUT_S)

    def embed(texts):
        out = retry(lambda: emb(texts))
        beat()
        return out
    embed.tokens = 0
    return embed
