"""Lint each command the moment it arrives (04b L1-L10), on top of the runtime's own Compiler.

`StreamCompiler` keeps the Board state between commands, so a command is checked against what is already on the
Board: its target exists, its slot is in the layout, its numbers match a drawn component (L8), its variant changes
the answer (L7). A command that fails leaves the state exactly as it was (a snapshot is restored), so the caller can
repair or drop that one command and carry on. Beat and scene rules run when a beat closes.

Rules added for streaming (G*), each one an answer to "can this reach the screen before the rest is written?":
- G1 data first: nothing is said or written before the first `board_draw`, so every answer is computed in code
  before any narration can mention it (04b:95 step 3).
- G2 spoken lines: a `board_say` is at most 2 sentences and 24 words (product lead's voice rule, BRIEF).
- G3 a graded beat closes at its ask: the ask is emitted at once; any command after it in that beat is rejected.
- G4 explain lessons (no checked kind fits the card): beats open with `why`, end with `say_back`, and carry no ask.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from typing import Annotated, Literal

from pydantic import Field, TypeAdapter, ValidationError

from ..blocks import OVERLAYS, Compose, LayoutError, layout
from ..components import Exercise
from ..runtime import Check, CompiledBeat, CompiledScene, Compiler, SceneRejected, _component_texts, _plain
from ..schema import Ask, Checkpoint, Cite, Clear, Draw, Layout, Mark, Point, Say, Step, Variant, Write, Zoom
from . import catalog
from .catalog import GenComponent

MAX_BEATS = 8           # schema.Scene today; PRD 04b:15 says up to 12 (see AUDIT gap 3)
MIN_BEATS = 3
MAX_COMMANDS = 16
SAY_WORDS, SAY_SENTENCES = 24, 2
GRADED = {"placement", "your_turn", "transfer"}
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?!\w|\.\d)")


class GenDraw(Draw):
    data: GenComponent


class GenVariant(Variant):
    data: GenComponent


GenCommand = Annotated[
    Layout | Clear | Write | GenDraw | Step | Mark | Point | Zoom | Say | Ask | GenVariant | Cite | Checkpoint,
    Field(discriminator="command"),
]
COMMAND = TypeAdapter(GenCommand)
BEAT_NAMES = ("placement", "why", "build", "rule", "your_turn", "feedback", "transfer", "say_back")


class GenCompiler(Compiler):
    """The runtime's compiler with the registry's components: checked kinds compute an exercise, explain
    primitives only validate (and can't be asked about), and their parts are valid targets."""

    def __init__(self, citations: frozenset[str], student_numbers: frozenset[str]):
        super().__init__(citations, student_numbers)
        self.explain: dict[str, object] = {}
        self.layouts: dict[str, dict] = {}

    def targets(self) -> frozenset[str]:
        return super().targets() | frozenset(
            f"{ident}.{part}" for ident, data in self.explain.items() if ident in self.locations
            for part in catalog.explain_parts(data))

    def component(self, ident: str, data) -> Exercise | None:
        for text in _component_texts(data):
            _plain(text)
        checked = catalog.exercise(data)
        if checked is None:
            if isinstance(data, Compose):  # code lays it out now; a block that doesn't fit is an L3 lint
                try:
                    self.layouts[ident] = layout(data, self.locations[ident])
                except LayoutError as exc:
                    raise SceneRejected(str(exc)) from exc
            self.explain[ident] = data
            words = " ".join(_component_texts(data))
            self.student_numbers = self.student_numbers | frozenset(_component_texts(data, numeric=True)) | \
                frozenset(m.group() for m in NUMBER.finditer(words))
            return None
        self.components[ident] = data
        self.checks[ident] = checked
        return checked


@dataclass
class OpenBeat:
    name: str
    commands: list[dict] = field(default_factory=list)
    raw: list[dict] = field(default_factory=list)
    check: Check | None = None
    closed_by_ask: bool = False


class StreamCompiler:
    def __init__(self, skill_id: str, *, mode: Literal["checked", "explain"] = "checked", minutes: int = 5,
                 citations: frozenset[str] = frozenset(), student_numbers: frozenset[str] = frozenset()):
        self.skill_id, self.mode, self.minutes = skill_id, mode, minutes
        self.c = GenCompiler(citations, student_numbers)
        self.beats: list[CompiledBeat] = []
        self.names: list[str] = []
        self.open: OpenBeat | None = None
        self.drawn = False
        self.finished = False
        self.normalised = 0  # ask types set by code from the computed exercise

    # ── beats ──
    def open_beat(self, name: str | None) -> None:
        if self.finished:
            raise SceneRejected("lesson already ended with its last beat")
        if self.open is not None:
            raise SceneRejected("previous beat is still open")
        if name not in BEAT_NAMES:
            raise SceneRejected("L1: unknown beat name")
        first, last = ("placement", "transfer") if self.mode == "checked" else ("why", "say_back")
        if not self.names and name != first:
            raise SceneRejected(f"lesson must open with {first}")
        if name in self.names:
            raise SceneRejected("beat names must be unique")
        if len(self.names) >= MAX_BEATS:
            raise SceneRejected("too many beats")
        if self.mode == "explain" and name in GRADED:
            raise SceneRejected("G4: an explain lesson has no graded beats")
        self.open = OpenBeat(name)
        self.names.append(name)

    def close_beat(self) -> CompiledBeat:
        beat = self.open
        if beat is None:
            raise SceneRejected("no open beat")
        if not beat.commands:
            raise SceneRejected("L1: a beat needs at least one command")
        graded = self.mode == "checked" and beat.name in GRADED
        if graded != (beat.check is not None):
            raise SceneRejected("L5: graded beats must end with an ask")
        if beat.name == "transfer":
            placement = self.beats[0].check if self.beats else None
            if beat.check is None or placement is None or beat.check.exercise.value == placement.exercise.value:
                raise SceneRejected("L7: transfer must differ from the placement answer")
        self._duration_ok(extra_check=0)
        compiled = CompiledBeat({"name": beat.name, "commands": beat.commands}, self.c.targets(), beat.check)
        self.beats.append(compiled)
        self.open = None
        if beat.name == ("transfer" if self.mode == "checked" else "say_back"):
            self.finished = True
        return compiled

    def _duration_ok(self, extra_check: int) -> None:
        checks = sum(1 for b in self.beats if b.check) + (1 if self.open and self.open.check else 0) + extra_check
        if self.c.words * 400 + self.c.moves_ms + checks * 20_000 > self.minutes * 60_000:
            raise SceneRejected("L9: lesson exceeds the session duration")

    # ── commands ──
    def command(self, raw: dict | None) -> tuple[dict, bool]:
        """Lint and apply one command. Returns (public command, beat_closed_by_ask). On SceneRejected the Board
        state is unchanged."""
        beat = self.open
        if beat is None:
            raise SceneRejected("command outside a beat")
        if raw is None:
            raise SceneRejected("L1: command is not valid JSON")
        if beat.closed_by_ask:
            raise SceneRejected("G3/L5: ask must end its beat")
        if len(beat.commands) >= MAX_COMMANDS:
            raise SceneRejected("L1: too many commands in one beat")
        try:
            cmd = COMMAND.validate_python(raw)
        except ValidationError as exc:
            raise SceneRejected(f"L1: {_first_error(exc)}") from exc
        if not self.drawn and not isinstance(cmd, (Layout, Draw)):
            raise SceneRejected("G1: draw the component before any narration or marks")
        if isinstance(cmd, Draw) and any(self.c.locations.get(i) == cmd.slot
                                         for i in {*self.c.components, *self.c.explain}):
            raise SceneRejected("G5: that slot already holds a component; board_clear it or use another slot")
        if isinstance(cmd, Say):
            words = len(cmd.text.split())
            sentences = len([s for s in re.split(r"(?<=[.!?])\s+", cmd.text.strip()) if s])
            if words > SAY_WORDS or sentences > SAY_SENTENCES:
                raise SceneRejected("G2: a spoken line is at most 2 sentences and 24 words")
        if isinstance(cmd, Checkpoint) and any(c["command"] == "board_checkpoint" for c in beat.commands):
            raise SceneRejected("one checkpoint is allowed per beat")
        if isinstance(cmd, Ask):
            if self.mode == "explain" or beat.name not in GRADED:
                raise SceneRejected("L5: only graded beats ask")
            if beat.name == "transfer" and cmd.component_id not in self.c.variants:
                raise SceneRejected("L7: transfer must use a checked variant")
            cmd = self._ask_kind(cmd)
        snapshot = copy.deepcopy(self.c)
        try:
            public, check = self.c.command(cmd)
            if isinstance(cmd, Draw) and cmd.id in self.c.layouts:
                public["layout"] = self.c.layouts[cmd.id]
            if isinstance(cmd, (Draw, Write)) and self._visible() > 12:
                raise SceneRejected("L3: more than 12 visible elements on the Board")
            if isinstance(cmd, Say):
                self._grounded(public["text"])
            if check is not None:
                beat.check = check
                self._duration_ok(extra_check=0)
        except (SceneRejected, ValueError, TypeError) as exc:
            self.c = snapshot
            beat.check = None if isinstance(cmd, Ask) else beat.check
            if isinstance(exc, SceneRejected):
                raise
            raise SceneRejected(f"L1: {exc}") from exc
        if isinstance(cmd, Draw):
            self.drawn = True
        beat.commands.append(public)
        beat.raw.append(raw)
        if isinstance(cmd, Ask):
            beat.closed_by_ask = True
            return public, True
        return public, False

    def _visible(self) -> int:
        """L3 counts what the student sees: one per element, a compose counts its visible blocks."""
        n = 0
        for ident in self.c.locations:
            data = self.c.explain.get(ident)
            n += sum(b.type not in OVERLAYS for b in data.blocks) if isinstance(data, Compose) else 1
        return n

    def _ask_kind(self, cmd: Ask) -> Ask:
        """The ask type follows from the component's computed exercise (labels → choose, a number → fill), so code
        sets it instead of failing the line: it was the commonest single rejection in the live runs."""
        check = self.c.checks.get(cmd.component_id)
        if check is None:
            return cmd
        want = "choose" if check.choices else "fill"
        if (cmd.ask in {"choose", "tap"}) == bool(check.choices):
            return cmd
        self.normalised += 1
        return cmd.model_copy(update={"ask": want})

    def _grounded(self, text: str) -> None:
        """L8 again, with a number pattern that also catches a number ending a sentence ("right of 99."): the
        runtime's NUMBER lookahead `(?![\\w.])` skips those (AUDIT finding)."""
        allowed = self.c.student_numbers | frozenset(
            n for data in self.c.components.values() for n in _component_texts(data, numeric=True))
        if {m.group() for m in NUMBER.finditer(text)} - allowed:
            raise SceneRejected("L8: narration contains an ungrounded number")

    def is_cue(self, raw: dict | None) -> bool:
        return isinstance(raw, dict) and raw.get("command") in {"board_point", "board_mark", "board_zoom",
                                                                 "board_cite", "board_checkpoint"}

    def scene(self, title: str) -> CompiledScene:
        if not self.finished:
            raise SceneRejected("lesson did not reach its last beat")
        if len(self.beats) < MIN_BEATS:
            raise SceneRejected("lesson needs at least 3 beats")
        return CompiledScene(self.skill_id, _plain(title), tuple(self.beats))

    def state_note(self) -> str:
        """What is on the Board now, for a repair prompt: ids, slots, components and their kinds."""
        kinds = {i: catalog.spec_of(d).name for i, d in {**self.c.components, **self.c.explain}.items()
                 if i in self.c.locations}
        return (f"layout slots: {sorted(self.c.slots)}; elements: {sorted(self.c.locations)}; components: {kinds}; "
                f"targets: {sorted(self.c.targets())[:24]}; beat: {self.open.name if self.open else None}")


def _first_error(exc: ValidationError) -> str:
    err = exc.errors()[0]
    where = ".".join(str(p) for p in err.get("loc", ()))
    return f"{where}: {err.get('msg', 'invalid')}"[:160]


def compile_draft(draft: dict, *, mode: str = "checked", **kw) -> CompiledScene:
    """Compile a whole stored draft (cache replay, tests) through the same streaming rules."""
    sc = StreamCompiler(draft["skill_id"], mode=mode, **kw)
    for beat in draft["beats"]:
        sc.open_beat(beat["name"])
        for raw in beat["commands"]:
            sc.command(raw)
        sc.close_beat()
    return sc.scene(draft["title"])


