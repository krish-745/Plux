"""Plux tests run through the base's real model door, with no database and no network: the door's call log goes to
a SQLite file in a temp folder (LLM_STORE=sqlite), and the app's shared door is rebuilt for each test."""
from __future__ import annotations

import pytest

from prototype.api import llm


@pytest.fixture(autouse=True)
def door_on_sqlite(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_STORE", "sqlite")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(llm, "_llm", None)
    # the agent switch is on by default (D2); these tests cover the lanes path unless one sets it on itself
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "0")
    yield
    if llm._llm is not None:
        llm._llm.door.store.close()
    monkeypatch.setattr(llm, "_llm", None)
