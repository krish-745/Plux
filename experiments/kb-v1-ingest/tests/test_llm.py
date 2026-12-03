import json
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from kb import llm as llm_mod
from kb.config import Settings
from kb.llm import CapReached, LLMClient


class Out(BaseModel):
    n: int


def _fake(text):
    calls = []

    def completion(**kw):
        calls.append(kw)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])
    return completion, calls


def client(tmp_path, cap=5):
    return LLMClient(Settings(llm_model="test/model", kb_llm_daily_cap=cap, kb_llm_rpm=6000), work_dir=tmp_path)


def test_cache_and_schema_and_temperature(tmp_path, monkeypatch):
    fn, calls = _fake('noise {"n": 3} trailing')
    monkeypatch.setattr(llm_mod.litellm, "completion", fn)
    c = client(tmp_path)
    r1 = c.complete(call_type="t", prompt_version="v1", system="s", user="u", schema=Out)
    r2 = c.complete(call_type="t", prompt_version="v1", system="s", user="u", schema=Out)
    assert r1.n == r2.n == 3
    assert len(calls) == 1 and calls[0]["temperature"] == 0
    c.complete(call_type="t", prompt_version="v2", system="s", user="u", schema=Out)
    assert len(calls) == 2  # new prompt version misses the cache


def test_daily_cap(tmp_path, monkeypatch):
    fn, _ = _fake("ok")
    monkeypatch.setattr(llm_mod.litellm, "completion", fn)
    c = client(tmp_path, cap=1)
    c.complete(call_type="t", prompt_version="v", system="s", user="a")
    with pytest.raises(CapReached):
        c.complete(call_type="t", prompt_version="v", system="s", user="b")


def test_invalid_output_not_retried(tmp_path, monkeypatch):
    fn, calls = _fake('{"n": "x"}')
    monkeypatch.setattr(llm_mod.litellm, "completion", fn)
    with pytest.raises(ValueError):
        client(tmp_path).complete(call_type="t", prompt_version="v", system="s", user="u", schema=Out)
    assert len(calls) == 1
