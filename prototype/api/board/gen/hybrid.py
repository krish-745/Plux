"""The live hybrid scene (P1-BRIEF §1): beat 0 is code-built and on screen at once; the model's beats join as each one
passes the lints.

    cache hit  → the cached lesson, whole (source "cache")
    otherwise  → scene_start + beat 0 from code (the stock placement, or the code-built explain opener), then the
                 `scene` call streams in the background with that beat 0 as its prefix; beats 1.. arrive as `command`
                 and `beat` events the moment they pass. The finished lesson is cached, so the next open is whole.
    on failure → before any model beat joined: the rest of the code lesson plays (never stuck); after: the lesson
                 ends where it is (`complete: false`).

Every event keeps the live contract's shape; `scene_start` gains `opener` ("stock" | "explain") and `scene_end.stats`
gains `model_join_ms` (the time until the model's first beat joined, None if it never did).
"""

from __future__ import annotations

import logging
import re
import threading
import time
import uuid
from collections import deque
from collections.abc import Callable, Iterator

from ..runtime import CompiledScene
from . import prompt
from .compile import compile_draft
from .generator import SceneRun

log = logging.getLogger(__name__)


def explain_opener(card: prompt.Card) -> dict:
    """A code-built explain lesson from blocks: the card's name and a three-step plan, then say-back. No numbers in
    narration (L8), so it always compiles."""
    name = re.sub(r"\s+", " ", re.sub(r"[<>\n]|https?|www\.", " ", card.name).replace(":", " –")).strip()
    title = name if len(name) <= 40 else name[:39].rsplit(" ", 1)[0] + "…"
    plan = {"component": "compose", "template": "stack", "blocks": [
        {"type": "label", "id": "head", "text": title, "variant": "title"},
        {"type": "step", "id": "s1", "text": "What it is, in plain words", "state": "now"},
        {"type": "step", "id": "s2", "text": "One small example"},
        {"type": "step", "id": "s3", "text": "Say what it is for"}]}
    return {"v": 1, "skill_id": card.skill_id, "title": title, "beats": [
        {"name": "why", "commands": [
            {"command": "board_layout", "template": "single"},
            {"command": "board_draw", "id": "plan", "slot": "main", "data": plan},
            {"command": "board_say", "text": 'Here is the plan. <f ref="plan.s1">First</f>, what it is.'}]},
        {"name": "build", "commands": [
            {"command": "board_point", "target": "plan.s2"},
            {"command": "board_say", "text": "Next, one small example. The chat walks you through it."}]},
        {"name": "say_back", "commands": [
            {"command": "board_point", "target": "plan.s3"},
            {"command": "board_say", "text": "Now say it back in one line: what is it for?"}]}]}


def opener(card: prompt.Card) -> tuple[dict, str, str]:
    """(draft, mode, kind): the stock lesson when the card has one, else the explain opener."""
    from ..stock import stock_scripts

    stock = stock_scripts().get(card.skill_id)
    if stock is not None:
        return stock, "checked", "stock"
    return explain_opener(card), "explain", "explain"


def opening(card: prompt.Card) -> tuple[CompiledScene, str]:
    """The code lesson for a card (stock, else explain) as the runtime grades it, and its kind."""
    draft, mode, kind = opener(card)
    return compile_draft(draft, mode=mode), kind


def hybrid_events(card: prompt.Card, *, cache=None, seed: int = 0, level: str = "beginner", language: str = "en",
                  clock: Callable[[], float] = time.monotonic, run_kw: dict | None = None,
                  stats: dict | None = None, session_id: str | None = None) -> Iterator[dict]:
    """The live lesson for one card. `stats` (if given) is filled with first_beat_ms, model_join_ms, source,
    complete, scene (the lesson to grade from: the model's, the code lesson, or the beats that joined) and the
    SceneRun's own stats."""
    t0 = clock()
    out = stats if stats is not None else {}
    run_kw = dict(run_kw or {})
    key = (card.skill_id, level, language, prompt.scene_version(), seed)
    if cache is not None and cache.get(key) is not None:
        run = SceneRun(card, cache=cache, seed=seed, level=level, language=language, clock=clock, **run_kw)
        for ev in run.events():
            if ev["type"] == "beat" and ev["index"] == 0:
                out["first_beat_ms"] = int((clock() - t0) * 1000)
            yield ev
        out.update(source="cache", complete=True, model_join_ms=None, scene=run.compiled, run=run.stats)
        return
    draft, mode, kind = opener(card)
    lesson = compile_draft(draft, mode=mode)
    sid = session_id or uuid.uuid4().hex[:16]
    yield {"type": "scene_start", "session_id": sid, "skill_id": card.skill_id, "title": lesson.title,
           "source": "model", "opener": kind, "beats": len(lesson.beats)}
    yield {"type": "beat", "session_id": sid, "index": 0, "beat": lesson.beats[0].payload}
    out["first_beat_ms"] = int((clock() - t0) * 1000)
    out["model_join_ms"] = None
    run = SceneRun(card, cache=cache, seed=seed, level=level, language=language, clock=clock, mode=mode,
                   prefix=[draft["beats"][0]], session_id=sid, **run_kw)
    joined = False
    try:
        for ev in run.events():
            if ev["type"] in ("scene_start", "scene_end", "error"):
                continue
            if ev["type"] == "beat" and not joined:
                joined = True
                out["model_join_ms"] = int((clock() - t0) * 1000)
            yield ev
    except Exception:  # noqa: BLE001 - a model that breaks mid-run is a failed model
        log.warning("hybrid model run failed", exc_info=True)
        run.stats.complete = False
    if run.stats.complete:
        source, complete, scene = "model", True, run.compiled
    elif not joined:  # the model never joined: the code lesson carries on from beat 1
        for i, beat in enumerate(lesson.beats[1:], start=1):
            yield {"type": "beat", "session_id": sid, "index": i, "beat": beat.payload}
        source, complete, scene = kind, True, lesson
    else:
        sc = getattr(run, "sc", None)
        source, complete = "model", False
        scene = CompiledScene(lesson.skill_id, lesson.title, tuple(sc.beats if sc else lesson.beats[:1]))
    out.update(source=source, complete=complete, scene=scene, run=run.stats)
    yield {"type": "scene_end", "session_id": sid, "source": source, "complete": complete,
           "stats": {"first_beat_ms": out["first_beat_ms"], "model_join_ms": out["model_join_ms"],
                     "total_ms": int((clock() - t0) * 1000)}}


def asks(payload: dict) -> bool:
    return any(c.get("command") == "board_ask" for c in payload["commands"])


class Handoff:
    """The seam between the model's thread and the student (live.py). Beats that pass the lints arrive in `push`;
    they go out in order and stop after one that asks, until `release` (the student answered). The model never runs
    ahead of a question, and generating is never held. `settle` swaps in the lesson to grade from and sends
    `scene_end` once every beat is out. One lock guards the queue, the hold and the swap."""

    def __init__(self, *, send_beat: Callable[[str, int, dict], None], send_end: Callable[[str, dict], None],
                 swap: Callable[[CompiledScene], None], turn_id: str, held: bool):
        self.send_beat, self.send_end, self.swap = send_beat, send_end, swap
        self.turn_id, self.held = turn_id, held  # held: beat 0, the opener's, asks
        self.lock = threading.Lock()
        self.queue: deque[tuple[int, dict]] = deque()
        self.end: dict | None = None
        self.settled = threading.Event()

    def push(self, index: int, payload: dict) -> None:
        with self.lock:
            self.queue.append((index, payload))
            self._flush()

    def release(self, turn_id: str) -> None:
        with self.lock:
            self.turn_id, self.held = turn_id, False
            self._flush()

    def settle(self, scene: CompiledScene | None, end: dict | None) -> None:
        with self.lock:
            if scene is not None:
                self.swap(scene)
            self.end = end
            self.settled.set()
            self._flush()

    def _flush(self) -> None:
        while self.queue and not self.held:
            index, payload = self.queue.popleft()
            self.held = asks(payload)
            self.send_beat(self.turn_id, index, payload)
        if self.end is not None and not self.queue and self.settled.is_set():
            end, self.end = self.end, None
            self.send_end(self.turn_id, end)


def stream(card: prompt.Card, hand: Handoff, *, cache=None, session_id: str, run_kw: dict | None = None) -> None:
    """Run the hybrid lesson in the calling thread. Every beat after beat 0 (live.py sent that one) goes to `hand`."""
    stats: dict = {}
    end = None
    try:
        for ev in hybrid_events(card, cache=cache, stats=stats, session_id=session_id, run_kw=run_kw):
            if ev["type"] == "beat" and ev["index"] > 0:
                hand.push(ev["index"], ev["beat"])
            elif ev["type"] == "scene_end":
                end = ev
    except Exception:  # noqa: BLE001 - never leave the student waiting on a lesson that will not settle
        log.warning("hybrid stream failed", exc_info=True)
    finally:
        hand.settle(stats.get("scene"), end)
