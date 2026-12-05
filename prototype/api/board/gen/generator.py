"""The streaming scene generator: model → NDJSON lines → per-line lints → live contract events.

One `scene` call through the door (`llm.stream`, LiteLLM; 04g §1: Terra, 6,000 in / 2,500 out, 20 s, first beat
streamed). The model writes NDJSON (DECISIONS 2), one Board command per line. Each line is linted the moment its
newline arrives; a graded beat is sent the moment its ask lands (the ask ends it), any other beat when the next
beat's first line or the end arrives. Events follow the live contract (BRIEF):

    scene_start {session_id, skill_id, title, source, beats}
    command     {session_id, beat, index, command}      ← lane D addition: draw each command as it is written
    beat        {session_id, index, beat:{name, commands}}
    scene_end   {session_id, source, complete, stats}   ← lane D addition: the lesson is whole (or cut)

Failures (04b:96-97, LLM-RULES, DECISIONS 2): a failing pointer cue (point, mark, zoom, cite, checkpoint) or a line
after its beat's ask is dropped; any other failing line gets one repair try, alone (the line, the lint's error and
the Board state). A failed repair ends the model lesson: before beat 0 is out, the verified stock lesson plays; after
it, the lesson ends where it is (`complete: false`). Nothing is re-prompted until it passes. The whole scene is
validated once more at the end before it is cached.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

from prototype.api.modeldoor import registry

from ..runtime import CompiledScene, SceneRejected
from . import prompt
from .compile import StreamCompiler, compile_draft
from .parser import LineParser

CALL_TYPE = "scene"
MAX_REPAIRS = 3  # one try per line (DECISIONS 2); past three bad lines the lesson is not worth patching


def ensure_call_type() -> None:
    """04g §1 declares a `scene` call type; the 6.4 registry has no row for it yet (AUDIT gap 5). Until the row is in
    modeldoor/registry.py, register the same values here so the door doesn't refuse it: cached (shared: the prompt
    holds no student data), 2,500 output tokens, retries inside 20 s."""
    if registry.get(CALL_TYPE) is None:
        registry.CALLS[CALL_TYPE] = registry.CallType(
            CALL_TYPE, "chat", True, "shared", "writing a Board lesson as a streamed command list (04b A.5)",
            retry_s=20.0, max_tokens=2500)


@dataclass
class Stats:
    source: str = "model"
    mode: str = "checked"
    first_piece_ms: int | None = None    # the first text chunk from the door
    first_command_ms: int | None = None
    first_beat_ms: int | None = None
    total_ms: int | None = None
    lines: int = 0
    commands_ok: int = 0
    rejected: list[str] = field(default_factory=list)
    dropped: int = 0
    repairs: int = 0
    repairs_ok: int = 0
    first_try_pass: bool = True
    complete: bool = False
    fallback: str | None = None   # why the model lesson was replaced or cut
    calls: list[dict] = field(default_factory=list)  # the door's own result rows (call_id → its call log)


class _Abort(Exception):
    pass


def _door_stream(messages: list[dict]):
    from prototype.api.llm import get_llm

    llm = get_llm()
    if llm is None:
        raise _Abort("no model configured")
    return llm.stream(CALL_TYPE, messages)


def _door_complete(messages: list[dict]):
    from prototype.api.llm import get_llm

    llm = get_llm()
    if llm is None:
        raise _Abort("no model configured")
    return llm.messages(CALL_TYPE, messages)[0]


def _row(result) -> dict:
    keys = ("call_id", "model", "latency_ms", "input_tokens", "output_tokens", "reasoning_tokens", "cost_usd",
            "cached", "fake", "ok", "error", "finish_reason", "cache_read_tokens")
    return {k: getattr(result, k, None) for k in keys} if result is not None else {}


class SceneRun:
    """One lesson for one card. Iterate `events()`; afterwards read `compiled`, `draft` and `stats`."""

    def __init__(self, card: prompt.Card, *, level: str = "beginner", language: str = "en", seed: int = 0,
                 goal: str | None = None, cache=None, stream_fn: Callable | None = None,
                 complete_fn: Callable | None = None, clock: Callable[[], float] = time.monotonic,
                 prefix: list[dict] | None = None, mode: str | None = None, session_id: str | None = None):
        ensure_call_type()
        self.card, self.level, self.language, self.seed, self.goal = card, level, language, seed, goal
        self.cache = cache
        self.stream_fn = stream_fn or _door_stream
        self.complete_fn = complete_fn or _door_complete
        self.clock = clock
        self.session_id = session_id or uuid.uuid4().hex[:16]
        self.prefix = prefix or []  # beats code already put on screen (the hybrid opener); the model continues
        self.mode = mode
        self.bad_beat: tuple | None = None
        self.renamed: dict[tuple, str] = {}
        self.compiled: CompiledScene | None = None
        self.draft: dict | None = None
        self.stats = Stats()
        self.title: str | None = None
        self.declared: int | None = None
        self.raw_beats: list[dict] = []
        self.emitted = 0
        self.started = False
        self._t0 = 0.0

    def _ms(self) -> int:
        return int((self.clock() - self._t0) * 1000)

    def _ev(self, kind: str, **body) -> dict:
        return {"type": kind, "session_id": self.session_id, **body}

    def key(self) -> tuple:
        """04b:98: (card, level, language, scene_version, seed)."""
        return (self.card.skill_id, self.level, self.language, prompt.scene_version(), self.seed)

    def _end(self) -> dict:
        self.stats.total_ms = self._ms()
        return self._ev("scene_end", source=self.stats.source, complete=self.stats.complete,
                        stats={"first_command_ms": self.stats.first_command_ms,
                               "first_beat_ms": self.stats.first_beat_ms, "total_ms": self.stats.total_ms})

    # ── the run ──
    def events(self) -> Iterator[dict]:
        self._t0 = self.clock()
        hit = self.cache.get(self.key()) if self.cache is not None else None
        if hit is not None:
            yield from self._replay(hit)
        else:
            try:
                yield from self._generate()
            except _Abort as why:
                self.stats.fallback = str(why)
                yield from self._after_abort()
        yield self._end()

    def _replay(self, hit: dict) -> Iterator[dict]:
        self.stats.source, self.stats.mode = "cache", hit["mode"]
        scene = compile_draft(hit["draft"], mode=hit["mode"])
        self.compiled, self.draft = scene, hit["draft"]
        yield self._ev("scene_start", skill_id=scene.skill_id, title=scene.title, source="cache",
                       beats=len(scene.beats))
        for i, beat in enumerate(scene.beats):
            if i == 0:
                self.stats.first_beat_ms = self.stats.first_command_ms = self._ms()
            yield self._ev("beat", index=i, beat=beat.payload)
        self.stats.complete = True

    def _generate(self) -> Iterator[dict]:
        self.msgs, mode = prompt.messages(self.card, level=self.level, language=self.language, seed=self.seed,
                                          goal=self.goal, mode=self.mode, prefix=self.prefix)
        self.stats.mode = mode
        self.sc = StreamCompiler(self.card.skill_id, mode=mode)
        for beat in self.prefix:  # replay the opener's beats so its ids, targets and checks are on the Board
            self.sc.open_beat(beat["name"])
            for raw in beat["commands"]:
                self.sc.command(raw)
            self.sc.close_beat()
            self.raw_beats.append({"name": beat["name"], "commands": list(beat["commands"])})
        self.emitted = len(self.prefix)
        self.started = self.started or bool(self.prefix)
        parser = LineParser()
        stream = self.stream_fn(self.msgs)
        try:
            for piece in stream:
                if self.stats.first_piece_ms is None and piece.strip():
                    self.stats.first_piece_ms = self._ms()
                for ev in parser.feed(piece):
                    yield from self._event(ev)
                if self.sc.finished:
                    break  # the last beat closed: stop reading (and paying for) anything after it
            if not self.sc.finished:
                for ev in parser.finish():
                    yield from self._event(ev)
        finally:
            close = getattr(stream, "close", None)
            if close:
                close()
            self.stats.calls.insert(0, _row(getattr(stream, "result", None)))
            self.stats.lines = parser.lines
        result = getattr(stream, "result", None)
        if result is not None and not getattr(result, "ok", True) and not self.emitted:
            raise _Abort(f"door: {(result.error or '')[:80]}")
        if self.sc.open is not None:
            yield from self._close()
        if not self.sc.finished:
            raise _Abort("stream ended before the last beat")
        title = self.title or self.card.name
        self.draft = {"v": 1, "skill_id": self.card.skill_id, "title": title, "beats": self.raw_beats}
        try:
            self.sc.scene(title)
            self.compiled = compile_draft(self.draft, mode=mode)  # the whole scene, once more (DECISIONS 2)
        except SceneRejected as exc:
            raise _Abort(f"final check: {exc}") from exc
        self.stats.complete = True
        if self.cache is not None:
            self.cache.put(self.key(), {"draft": self.draft, "mode": mode, "model": self.stats.calls[0].get("model")})

    def _start(self) -> Iterator[dict]:
        if not self.started:
            self.started = True
            yield self._ev("scene_start", skill_id=self.card.skill_id, title=(self.title or self.card.name)[:80],
                           source="model", beats=max(3, min(self.declared or 3, 8)))

    def _event(self, ev: tuple, *, repairing: bool = False) -> Iterator[dict]:
        if ev[0] == "header":
            head = ev[1]
            self.title = head.get("title") if isinstance(head.get("title"), str) else None
            self.declared = head.get("beats") if type(head.get("beats")) is int else None
            yield from self._start()
            return
        _, beat, name, cmd, raw = ev
        yield from self._start()
        try:
            yield from self._line(beat, name, cmd)
        except SceneRejected as exc:
            self.stats.rejected.append(str(exc))
            self.stats.first_try_pass = False
            if repairing:
                raise _Abort(f"repair failed: {exc}") from exc
            explain_ask = self.sc.mode == "explain" and isinstance(cmd, dict) and cmd.get("command") == "board_ask"
            if self.sc.is_cue(cmd) or str(exc).startswith("G3") or explain_ask:  # an ask in explain mode: dropped
                self.stats.dropped += 1
                return
            yield from self._repair(raw, str(exc))

    def _line(self, beat: int | None, name: str | None, cmd: dict | None) -> Iterator[dict]:
        sc = self.sc
        if beat is None or name is None or cmd is None:
            raise SceneRejected("L1: a line needs beat, name and cmd")
        current = len(self.raw_beats) - 1
        name = self.renamed.get((beat, name), name)
        if beat == current + 1:
            if sc.open is not None:
                yield from self._close()
            try:
                sc.open_beat(name)
            except SceneRejected:
                self.bad_beat = (beat, name)  # repaired like any line; its later lines follow the new name
                raise
            if self.bad_beat and self.bad_beat[0] == beat:
                self.renamed[self.bad_beat] = name
            self.raw_beats.append({"name": name, "commands": []})
        elif beat == current and self.raw_beats[current]["name"] == name:
            if sc.open is None:
                raise SceneRejected("G3/L5: a line after its beat's ask")
        else:
            raise SceneRejected("L1: beat index or name out of order")
        public, closed = sc.command(cmd)
        self.stats.commands_ok += 1
        if self.stats.first_command_ms is None:
            self.stats.first_command_ms = self._ms()
        self.raw_beats[-1]["commands"].append(cmd)
        yield self._ev("command", beat=len(self.raw_beats) - 1, index=len(sc.open.commands) - 1, command=public)
        if closed:
            yield from self._close()

    def _close(self) -> Iterator[dict]:
        try:
            compiled = self.sc.close_beat()
        except SceneRejected as exc:
            self.stats.rejected.append(str(exc))
            self.stats.first_try_pass = False
            yield from self._repair("(the end of the beat)", str(exc))
            if self.sc.open is None:
                return  # the repair's own ask closed and sent the beat
            try:
                compiled = self.sc.close_beat()
            except SceneRejected as again:
                raise _Abort(f"beat after repair: {again}") from again
        if self.emitted == 0:
            self.stats.first_beat_ms = self._ms()
        yield self._ev("beat", index=self.emitted, beat=compiled.payload)
        self.emitted += 1

    def _repair(self, bad: str, error: str) -> Iterator[dict]:
        if self.stats.repairs >= MAX_REPAIRS:
            raise _Abort(f"too many bad lines: {error}")
        self.stats.repairs += 1
        msgs = prompt.repair_messages(self.msgs, beat=self.sc.open.name if self.sc.open else "?", bad=bad,
                                      error=error, state=self.sc.state_note())
        result = self.complete_fn(msgs)
        self.stats.calls.append(_row(result))
        parser = LineParser()
        events = parser.feed((getattr(result, "text", "") or "") + "\n") if getattr(result, "ok", True) else []
        lines = [ev for ev in events if ev[0] == "line"]
        if not lines:
            raise _Abort(f"repair gave no lines for: {error}")
        for ev in lines:
            yield from self._event(ev, repairing=True)
        self.stats.repairs_ok += 1

    def _after_abort(self) -> Iterator[dict]:
        if self.emitted:
            self.stats.complete = False  # beats are already on screen: the lesson ends where it is
            return
        from ..stock import stock_scenes

        stock = stock_scenes().get(self.card.skill_id)
        if stock is None:
            self.stats.source = "none"
            yield self._ev("error", code="no_lesson", message="No lesson for this card yet.")
            return
        self.stats.source, self.compiled = "stock", stock
        yield self._ev("scene_start", skill_id=stock.skill_id, title=stock.title, source="stock",
                       beats=len(stock.beats))
        for i, beat in enumerate(stock.beats):
            if i == 0:
                self.stats.first_beat_ms = self._ms()
            yield self._ev("beat", index=i, beat=beat.payload)
        self.stats.complete = True


def run_scene(card: prompt.Card, **kw: Any) -> tuple[list[dict], SceneRun]:
    run = SceneRun(card, **kw)
    return list(run.events()), run
