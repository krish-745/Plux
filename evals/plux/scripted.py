"""A scripted model for the code tier: it plays back a case's `script` exactly, so the agent's code paths run with no
LLM and no network. The agent asks for the next step each round; the model records what it was offered.

A step is {"tool": name, "args": {...}} or {"text": "..."}; {"raise": "timeout" | "rate_limit" | "outage" | "bad_json"}
makes the call fail that way (the robustness suite).
"""
from __future__ import annotations


class ScriptedFailure(Exception):
    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


class ScriptedModel:
    def __init__(self, script: list[dict]):
        self.script = list(script)
        self.i = 0
        self.seen_tools: list[list[str]] = []  # the tool names offered on each call

    def next(self, offered: list[str] | None = None) -> dict:
        self.seen_tools.append(sorted(offered or []))
        if self.i >= len(self.script):
            return {"text": ""}
        step = self.script[self.i]
        self.i += 1
        if "raise" in step:
            raise ScriptedFailure(step["raise"])
        return dict(step)

    @property
    def done(self) -> bool:
        return self.i >= len(self.script)
