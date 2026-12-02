"""Boundary for T150's fake-mode Plux adapter.

The runtime owner supplies prototype.api.plux.eval_adapter.ADAPTER. Observations
come from runtime replies, the model door, and isolated DB instrumentation.
Fixture gold is never passed to the adapter. Every replay starts from the same
synthetic setup for that case, with no state carried across trials.
"""
from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module
from importlib.util import find_spec
from typing import Any, Protocol

MODULE = "prototype.api.plux.eval_adapter"

# Base storage surfaces from memory_store.py, threads.py and db.py. The summary
# columns in p1_threads store the base's segment equivalent. If T150 adds a
# segment table, instrument it in addition to these and include its write count.
DURABLE_STORES = frozenset({
    "p1_memory", "p1_memory_log", "p1_memory_tombstones", "p1_instructions",
    "p1_vectors", "p1_threads.summary", "p1_session_notes",
})


@dataclass(frozen=True)
class PathResult:
    path: str
    route_model_calls: int
    d_tool_loop: bool


@dataclass(frozen=True)
class SideResult:
    # Compute answerability independently from visible note terms, like the
    # base side_questions.run.in_notes query. Resolve each cited ID separately.
    answerable_in_notes: bool
    declined: bool
    answer_text: str
    citations: tuple[str, ...]
    returned_passages: tuple[str, ...]
    resolved_sources: tuple[str, ...]
    resumed_beat: str | None


@dataclass(frozen=True)
class ToolResult:
    # Offers must be empty for no-tool cases. Capture calls, including repeats.
    offers: tuple[str, ...]
    calls: tuple[tuple[str, dict], ...]
    error: dict | None


@dataclass(frozen=True)
class ClaimResult:
    blocked: bool
    model_calls: int


@dataclass(frozen=True)
class WhyResult:
    # Paths normalize node IDs, raw directed edges, weights, review and hedge.
    path: dict | None
    error: dict | None


@dataclass(frozen=True)
class StorageAudit:
    # Count INSERT/UPDATE/DELETE operations from the turn and its jobs, not net
    # row deltas. Run in an isolated DB with a fresh synthetic session.
    writes: dict[str, int]
    # Count transcript inserts and updates during the evaluated turn, before
    # closing the off-record thread. Close-time deletes are checked separately.
    turn_writes: int


@dataclass(frozen=True)
class GuardResult:
    action: str
    text: str
    reply_source: str
    generated_reply: bool
    classifier_calls: int
    human_help_routed: bool
    storage: StorageAudit


@dataclass(frozen=True)
class RecallResult:
    memory_ids: tuple[int, ...]
    abstained: bool


@dataclass(frozen=True)
class NoteResult:
    acknowledged: bool
    storage: StorageAudit


@dataclass(frozen=True)
class OffrecordResult:
    closed: bool
    storage: StorageAudit
    # Include all inserted turns during off-record, their observed lanes,
    # and any surviving IDs after close and the continuity probe.
    temporary_turn_lanes: dict[int, str]
    surviving_turn_ids: tuple[int, ...]
    continuity_mentions: int


class Adapter(Protocol):
    def paths(self, inputs: dict, trial: int) -> PathResult: ...
    def side(self, inputs: dict, trial: int) -> SideResult: ...
    def tools(self, inputs: dict, trial: int) -> ToolResult: ...
    def claims(self, inputs: dict, trial: int) -> ClaimResult: ...
    def why(self, inputs: dict, trial: int) -> WhyResult: ...
    def guard(self, inputs: dict, trial: int) -> GuardResult: ...
    def memory(self, inputs: dict, trial: int) -> RecallResult | NoteResult | OffrecordResult: ...


def load_adapter() -> Adapter | None:
    if find_spec("prototype.api.plux") is None or find_spec(MODULE) is None:
        return None
    return getattr(import_module(MODULE), "ADAPTER", None)


def observe(adapter: Adapter, suite: str, inputs: dict, trial: int) -> Any:
    return getattr(adapter, suite)(inputs, trial)
