"""The model calls a live upload makes, through LiteLLM, configured only by env vars (LLM_MODEL, LLM_API_KEY,
LLM_API_BASE, EMBEDDING_MODEL; PS section 5). Each call has a type and a prompt version, and its answer is cached in
kg_llm_cache by (type, version, model, input hash): the model is not repeatable at temperature 0 (63% of pieces got the
same skills on a second run in the 2026-12-01 tests), so caching is what makes "same file, same answer" true.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time

log = logging.getLogger("kb.ingest.model")
TIMEOUT_S = 300  # a 40-piece tagging call took up to 25 s in tests; vision pages under 10 s
RETRIES = 2


def _retry_after(e) -> float | None:
    """Seconds the provider asked us to wait (a 429's Retry-After header), capped at a minute."""
    headers = getattr(getattr(e, "response", None), "headers", None) or {}
    try:
        return min(float(headers.get("retry-after")), 60.0)
    except (TypeError, ValueError):
        return None


def _key(kind: str, version: str, payload) -> str:
    raw = json.dumps([kind, version, os.environ.get("LLM_MODEL", ""), payload], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def cached(conn, kind: str, version: str, payload, call):
    """call() once per (kind, version, model, payload); later calls read kg_llm_cache. conn None: no cache."""
    key = _key(kind, version, payload)
    if conn is not None:
        row = conn.execute("SELECT response FROM kg_llm_cache WHERE key = %s", (key,)).fetchone()
        if row:
            return row[0]
    out = call()
    if conn is not None:
        conn.execute("INSERT INTO kg_llm_cache (key, kind, version, response) VALUES (%s, %s, %s, %s::jsonb)"
                     " ON CONFLICT (key) DO NOTHING", (key, kind, version, json.dumps(out)))
        conn.commit()
    return out


def cached_many(conn, kind: str, version: str, payloads: list, call, workers: int = 4) -> list:
    """cached() for many inputs: misses run in parallel threads (no database use there), then are stored."""
    from concurrent.futures import ThreadPoolExecutor
    keys = [_key(kind, version, p) for p in payloads]
    have = {}
    if conn is not None:
        have = dict(conn.execute("SELECT key, response FROM kg_llm_cache WHERE key = ANY(%s)", (keys,)).fetchall())
    todo = [i for i, k in enumerate(keys) if k not in have]
    with ThreadPoolExecutor(max(1, min(workers, len(todo) or 1))) as ex:
        for i, out in zip(todo, ex.map(lambda i: call(payloads[i]), todo)):
            have[keys[i]] = out
            if conn is not None:
                conn.execute("INSERT INTO kg_llm_cache (key, kind, version, response) VALUES (%s, %s, %s, %s::jsonb)"
                             " ON CONFLICT (key) DO NOTHING", (keys[i], kind, version, json.dumps(out)))
    if conn is not None and todo:
        conn.commit()
    return [have[k] for k in keys]


def complete(messages: list[dict], max_tokens: int = 16000) -> dict:
    """One chat call. Returns {text, secs, in, out}. Raises when LLM_MODEL is unset or the provider fails after retries.
    shortcut: no circuit breaker; an upload is a background job that fails with a message, so the app stays up."""
    model = os.environ.get("LLM_MODEL")
    if not model:
        raise RuntimeError("LLM_MODEL is not set")
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no fetch of the price list (PS section 5)
    import litellm
    t = time.time()
    for attempt in range(RETRIES + 1):
        try:
            r = litellm.completion(model=model, messages=messages, temperature=0, max_tokens=max_tokens,
                                   api_key=os.environ.get("LLM_API_KEY") or None,
                                   api_base=os.environ.get("LLM_API_BASE") or None,
                                   reasoning_effort=os.environ.get("LLM_REASONING_EFFORT") or None, drop_params=True,
                                   timeout=TIMEOUT_S)
            break
        except Exception as e:  # noqa: BLE001  litellm maps provider errors to its own types; only some are worth a retry
            status = getattr(e, "status_code", None)
            if attempt == RETRIES or (status is not None and status < 500 and status != 429):
                raise
            wait = _retry_after(e) or 2 * 2 ** attempt
            log.warning("model call failed (%s: %s); retry in %ss", type(e).__name__, str(e)[:200], wait)
            time.sleep(wait)
    u = getattr(r, "usage", None)
    return {"text": r.choices[0].message.content or "", "secs": round(time.time() - t, 1),
            "in": getattr(u, "prompt_tokens", 0), "out": getattr(u, "completion_tokens", 0)}
