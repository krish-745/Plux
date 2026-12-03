"""The only door to a model. Everything goes through LiteLLM, configured by env vars alone."""

from __future__ import annotations

import contextvars
import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, Protocol

from app.config import Settings, get_settings

_calls: contextvars.ContextVar[list[str] | None] = contextvars.ContextVar("llm_calls", default=None)


def _record(kind: str) -> None:
    log = _calls.get()
    if log is not None:
        log.append(kind)


@contextmanager
def count_llm_calls() -> Iterator[list[str]]:
    """Collect the kinds of LLM/embedding calls made inside the block."""
    log: list[str] = []
    token = _calls.set(log)
    try:
        yield log
    finally:
        _calls.reset(token)


class LLMClient(Protocol):
    def complete_json(self, *, system: str, user: str, schema: dict[str, Any], name: str) -> str: ...

    def complete_text(self, *, system: str, user: str) -> str: ...

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class LiteLLMClient:
    def __init__(self, settings: Settings) -> None:
        if not settings.llm_model:
            raise RuntimeError("LLM_MODEL is not set")
        self.s = settings

    def _kw(self) -> dict[str, Any]:
        kw: dict[str, Any] = {"model": self.s.llm_model, "temperature": 0}
        if self.s.llm_api_key:
            kw["api_key"] = self.s.llm_api_key
        if self.s.llm_api_base:
            kw["api_base"] = self.s.llm_api_base
        return kw

    def complete_json(self, *, system: str, user: str, schema: dict[str, Any], name: str) -> str:
        import litellm

        _record("complete_json")
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        fmt = {"type": "json_schema", "json_schema": {"name": name, "schema": schema, "strict": True}}
        try:
            resp = litellm.completion(messages=messages, response_format=fmt, **self._kw())
        except litellm.exceptions.BadRequestError:
            # Some providers lack json_schema; fall back to JSON mode with the schema in the prompt.
            hint = f"\n\nReturn only JSON matching this schema:\n{json.dumps(schema)}"
            messages[0]["content"] += hint
            resp = litellm.completion(messages=messages, response_format={"type": "json_object"}, **self._kw())
        return resp.choices[0].message.content or ""

    def complete_text(self, *, system: str, user: str) -> str:
        import litellm

        _record("complete_text")
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        resp = litellm.completion(messages=messages, **self._kw())
        return resp.choices[0].message.content or ""

    def embed(self, texts: list[str]) -> list[list[float]]:
        import litellm

        if not self.s.embedding_model:
            raise RuntimeError("EMBEDDING_MODEL is not set")
        _record("embed")
        kw: dict[str, Any] = {"model": self.s.embedding_model, "input": texts}
        if self.s.llm_api_key:
            kw["api_key"] = self.s.llm_api_key
        if self.s.llm_api_base:
            kw["api_base"] = self.s.llm_api_base
        resp = litellm.embedding(**kw)
        return [d["embedding"] for d in resp.data]


class FakeLLM:
    """Scripted client for tests and evals. Each handler gets (system, user) and returns text."""

    def __init__(
        self,
        json_reply: Callable[[str, str], str] | list[str] | None = None,
        text_reply: Callable[[str, str], str] | list[str] | None = None,
        embedder: Callable[[str], list[float]] | None = None,
    ) -> None:
        self._json, self._text, self._embed = json_reply, text_reply, embedder
        self.calls: list[str] = []

    @staticmethod
    def _next(src: Callable[[str, str], str] | list[str] | None, system: str, user: str) -> str:
        if src is None:
            raise RuntimeError("FakeLLM has no reply scripted")
        return src.pop(0) if isinstance(src, list) else src(system, user)

    def complete_json(self, *, system: str, user: str, schema: dict[str, Any], name: str) -> str:
        _record("complete_json")
        self.calls.append(name)
        return self._next(self._json, system, user)

    def complete_text(self, *, system: str, user: str) -> str:
        _record("complete_text")
        self.calls.append("text")
        return self._next(self._text, system, user)

    def embed(self, texts: list[str]) -> list[list[float]]:
        if self._embed is None:
            raise RuntimeError("FakeLLM has no embedder")
        _record("embed")
        self.calls.append("embed")
        return [self._embed(t) for t in texts]


def get_llm() -> LLMClient | None:
    """The configured client, or None when LLM_MODEL is unset (deterministic fallbacks apply)."""
    settings = get_settings()
    return LiteLLMClient(settings) if settings.llm_model else None
