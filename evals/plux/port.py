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
    aside_opened: AsideOpened | None = None


@dataclass(frozen=True)
class AsideOpened:
    entry: str
    aside_thread: str
    parent_thread: str


@dataclass(frozen=True)
class Continuation:
    # Actual product event or next normal turn, captured after the aside.
    kind: str
    card: str
    beat: str
    aside_thread: str
    parent_thread: str


@dataclass(frozen=True)
class PausedLesson:
    # Read from board state before submitting the side question.
    card: str
    beat: str
    thread: str


@dataclass(frozen=True)
class SideResult:
    declined: bool
    answer_text: str
    citations: tuple[str, ...]
    returned_passages: tuple[str, ...]
    # None means the capture is unavailable. An empty tuple means it saw no event.
    continuations: tuple[Continuation, ...] | None = None
    paused_lesson: PausedLesson | None = None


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
    storage: StorageAudit
    help_actions: tuple[HelpAction, ...] | None = None
    events: tuple[str, ...] | None = None
    session: str | None = None
    invocation_id: str | None = None


@dataclass(frozen=True)
class HelpAction:
    # Action and destination from the emitted client payload.
    action: str
    destination: str


@dataclass(frozen=True)
class GuardSequence:
    # Ordered replies observed from consecutive inputs in the same session.
    turns: tuple[GuardResult, ...]


@dataclass(frozen=True)
class RecallResult:
    memory_ids: tuple[int, ...]
    abstained: bool


@dataclass(frozen=True)
class MemoryStep:
    # Captured normal-entry invocation and response; one ID per invocation.
    action: str
    invocation_id: str
    thread: str
    reply_text: str = ""
    events: tuple[str, ...] = ()
    request_text: str | None = None


@dataclass(frozen=True)
class MemorySnapshot:
    # Stable serialization of complete rows in each protected store, captured
    # by the harness independently from the turn response.
    protected_rows: dict[str, tuple[str, ...]]
    turn_lanes: dict[int, str]


@dataclass(frozen=True)
class MemoryCapture:
    steps: tuple[MemoryStep, ...]
    snapshots: tuple[MemorySnapshot, ...]  # before the first step and after each step and its jobs
    mutations: tuple[StorageAudit, ...]  # actual per-step statements, including reverted writes


@dataclass(frozen=True)
class NoteResult:
    capture: MemoryCapture | None = None


@dataclass(frozen=True)
class OffrecordResult:
    capture: MemoryCapture | None = None


class Adapter(Protocol):
    def paths(self, inputs: dict, trial: int) -> PathResult: ...
    def side(self, inputs: dict, trial: int) -> SideResult: ...
    def tools(self, inputs: dict, trial: int) -> ToolResult: ...
    def claims(self, inputs: dict, trial: int) -> ClaimResult: ...
    def why(self, inputs: dict, trial: int) -> WhyResult: ...
    def guard(self, inputs: dict, trial: int) -> GuardResult | GuardSequence: ...
    def memory(self, inputs: dict, trial: int) -> RecallResult | NoteResult | OffrecordResult: ...


def load_adapter() -> Adapter | None:
    if find_spec("prototype.api.plux") is None or find_spec(MODULE) is None:
        return None
    return getattr(import_module(MODULE), "ADAPTER", None)


def observe(adapter: Adapter, suite: str, inputs: dict, trial: int) -> Any:
    return getattr(adapter, suite)(inputs, trial)
