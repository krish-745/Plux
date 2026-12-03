"""The only place a model is called. Config from env vars only (PS section 5).

Every call declares a call type, prompt version and (optionally) a Pydantic schema. Temperature 0,
responses cached on (call_type, prompt_version, model, input hash), a requests-per-minute limiter,
a daily cap, and retries that honour Retry-After. Invalid structured output is validated and then
repaired once by extraction of the JSON object; it is never re-prompted until it passes.
"""
import hashlib
import json
import os
import re
import time
from datetime import date
from pathlib import Path
from typing import TypeVar

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no price-map fetch

import litellm  # noqa: E402
from pydantic import BaseModel, ValidationError  # noqa: E402

from .config import Settings, get_settings  # noqa: E402

T = TypeVar("T", bound=BaseModel)


class CapReached(RuntimeError):
    pass


class LLMClient:
    def __init__(self, settings: Settings | None = None, work_dir: Path | None = None):
        self.s = settings or get_settings()
        base = work_dir or self.s.kb_work_dir
        if base is None:
            raise RuntimeError("KB_WORK_DIR not set")
        self.cache_dir = Path(base) / "llm_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.counter = self.cache_dir / f"calls_{date.today().isoformat()}.txt"
        self._last = 0.0

    # -- bookkeeping -------------------------------------------------------
    def _calls_today(self) -> int:
        return int(self.counter.read_text()) if self.counter.exists() else 0

    def _throttle(self):
        gap = 60.0 / max(self.s.kb_llm_rpm, 1)
        wait = self._last + gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()

    def _key(self, call_type, prompt_version, model, payload) -> str:
        raw = json.dumps([call_type, prompt_version, model, payload], sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    # -- public ------------------------------------------------------------
    def complete(self, *, call_type: str, prompt_version: str, system: str, user: str,
                 schema: type[T] | None = None, timeout: int = 90, max_retries: int = 4):
        model = self.s.llm_model
        if not model:
            raise RuntimeError("LLM_MODEL not set")
        key = self._key(call_type, prompt_version, model, [system, user, schema.__name__ if schema else None])
        cached = self.cache_dir / f"{key}.json"
        if cached.exists():
            text = json.loads(cached.read_text(encoding="utf-8"))["text"]
            return self._parse(text, schema)

        if self._calls_today() >= self.s.kb_llm_daily_cap:
            raise CapReached(f"daily cap {self.s.kb_llm_daily_cap} reached")
        kwargs = dict(model=model, temperature=0, timeout=timeout,
                      messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        if self.s.llm_api_key:
            kwargs["api_key"] = self.s.llm_api_key
        if self.s.llm_api_base:
            kwargs["api_base"] = self.s.llm_api_base
        if schema is not None:
            kwargs["response_format"] = {"type": "json_object"}

        for attempt in range(max_retries + 1):
            self._throttle()
            try:
                resp = litellm.completion(**kwargs)
                break
            except (litellm.RateLimitError, litellm.Timeout, litellm.ServiceUnavailableError,
                    litellm.InternalServerError) as e:
                if attempt == max_retries:
                    raise
                retry_after = getattr(getattr(e, "response", None), "headers", {}) or {}
                delay = float(retry_after.get("retry-after", 2 ** (attempt + 2)))
                time.sleep(min(delay, 120))
        self.counter.write_text(str(self._calls_today() + 1))
        text = resp.choices[0].message.content or ""
        cached.write_text(json.dumps({"text": text, "call_type": call_type,
                                      "prompt_version": prompt_version, "model": model}), encoding="utf-8")
        return self._parse(text, schema)

    @staticmethod
    def _parse(text: str, schema: type[T] | None):
        if schema is None:
            return text
        m = re.search(r"\{.*\}", text, re.S)  # one repair: strip prose/code fences around the object
        try:
            return schema.model_validate_json(m.group(0) if m else text)
        except ValidationError as e:
            raise ValueError(f"model output failed schema {schema.__name__}: {str(e)[:200]}") from e

    def embed(self, texts: list[str]) -> list[list[float]]:
        model = self.s.embedding_model
        if not model:
            raise RuntimeError("EMBEDDING_MODEL not set")
        kw = {"api_key": self.s.llm_api_key} if self.s.llm_api_key else {}
        if self.s.llm_api_base:
            kw["api_base"] = self.s.llm_api_base
        r = litellm.embedding(model=model, input=texts, **kw)
        return [d["embedding"] for d in r.data]
