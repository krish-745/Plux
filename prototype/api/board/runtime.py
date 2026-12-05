"""Validate and compile a lesson before the first beat can reach the browser."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from typing import Protocol

from pydantic import ValidationError

from prototype.api.config import ROOT, get_door_settings

from .components import Component, Exercise, Tree, exercise
from .schema import Ask, Checkpoint, Cite, Clear, Draw, Layout, Mark, Point, Say, Scene, Step, Variant, Write, Zoom

SCENE_OUTPUT_TOKENS = 2500
SLOTS = {"single": {"main"}, "split": {"left", "right"}, "stack": {"top", "bottom"},
         "grid2x2": {"a", "b", "c", "d"}}
FOCUS = re.compile(r'<f ref="([a-z][a-z0-9_.:-]{0,95})"(?: do="(circle|zoom|underline)")?>([^<>]+)</f>')
UNSAFE_TEXT = re.compile(r"[<>]|(?:https?://|www\.|javascript:|data:|\]\s*\()", re.IGNORECASE)
# a number may end a sentence ("right of 99."): only a following letter, digit or decimal part extends it
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?!\w|\.\d)")
RESPONSE_NUMBER = re.compile(r"[+-]?\d+(?:\.\d+|/\d+)?")
KEY_DISCLOSURE = re.compile(
    r"\b(?:answer(?:[ _-]key)?|correct (?:answer|option)|solution)\s*(?:[:=]|is\b)", re.IGNORECASE
)


class SceneRejected(ValueError):
    """Internal lint diagnostic. It is never returned to the browser."""


class Proposer(Protocol):
    def __call__(self, skill_id: str, repair: str | None) -> dict | None: ...


@dataclass(frozen=True)
class Check:
    exercise: Exercise

    def grade(self, response: str) -> bool:
        value = self.exercise.value
        if self.exercise.choices:
            return any(response == f"option-{i}" and label == value
                       for i, label in enumerate(self.exercise.choices))
        response = response.strip()
        if len(response) > 32 or not RESPONSE_NUMBER.fullmatch(response):
            return False
        try:
            submitted = Fraction(response)
            places = self.exercise.round_places
            return submitted == value or (
                places is not None and "." in response and submitted == round(value, places)
            )
        except (ValueError, ZeroDivisionError):
            return False


@dataclass(frozen=True)
class CompiledBeat:
    payload: dict
    targets: frozenset[str]
    check: Check | None


@dataclass(frozen=True)
class CompiledScene:
    skill_id: str
    title: str
    beats: tuple[CompiledBeat, ...]


@lru_cache(maxsize=1)
def base_skill_ids() -> frozenset[str]:
    """Load the same skill releases the base's offline seed uses."""
    return frozenset(row["id"] for path in (ROOT / "seed_data" / "kg").glob("*/kg_skills.json")
                     for row in json.loads(path.read_text(encoding="utf-8")))


def _plain(text: str) -> str:
    if UNSAFE_TEXT.search(text):
        raise SceneRejected("markup and links are not Board text")
    if KEY_DISCLOSURE.search(text):
        raise SceneRejected("L6: authored answer disclosure")
    return text


def _component_texts(data: Component, *, numeric: bool = False) -> set[str]:
    values = set()

    def collect(item):
        if isinstance(item, dict):
            for value in item.values():
                collect(value)
        elif isinstance(item, list):
            for value in item:
                collect(value)
        elif (numeric and type(item) is int) or (not numeric and isinstance(item, str)):
            values.add(str(item))

    collect(data.model_dump())
    return values


class Compiler:
    def __init__(self, citations: frozenset[str], student_numbers: frozenset[str]):
        self.citations = citations
        self.student_numbers = student_numbers
        self.slots = SLOTS["single"]
        self.ids: set[str] = set()
        self.locations: dict[str, str] = {}
        self.components: dict[str, Component] = {}
        self.checks: dict[str, Exercise] = {}
        self.variants: set[str] = set()
        self.moves_ms = 0
        self.words = 0

    def targets(self) -> frozenset[str]:
        return frozenset(self.locations) | frozenset(
            f"{ident}.{part}" for ident, item in self.checks.items() for part in item.parts
        )

    def target(self, value: str) -> None:
        if value not in self.targets():
            raise SceneRejected("L2: target does not exist or is a hidden result")

    def add(self, ident: str, slot: str) -> None:
        if ident in self.ids:
            raise SceneRejected("L1: element ids must be unique")
        if slot not in self.slots:
            raise SceneRejected("L2: slot is absent from the active layout")
        if len(self.locations) >= 12:
            raise SceneRejected("L3: too many board elements")
        self.ids.add(ident)
        self.locations[ident] = slot

    def component(self, ident: str, data: Component) -> Exercise:
        for text in _component_texts(data):
            _plain(text)
        checked = exercise(data)
        self.components[ident] = data
        self.checks[ident] = checked
        return checked

    def text(self, text: str) -> tuple[str, list[dict]]:
        clean = ""
        focus = []
        end = 0
        for tag in FOCUS.finditer(text):
            ref, action, label = tag.groups()
            self.target(ref)
            clean += text[end:tag.start()]
            focus.append({"target": ref, "action": action or "point", "offset": len(clean)})
            clean += label
            end = tag.end()
        clean = _plain(clean + text[end:])
        start = 0
        for sentence in re.finditer(r"\.(?=\s|$)|[!?]|$", clean):
            boundary = sentence.end()
            tags = [tag for tag in focus if start <= tag["offset"] < boundary]
            clauses = {len(re.split(r"[,;:]", clean[start:tag["offset"]])) for tag in tags}
            if len(tags) > 2 or len(clauses) < len(tags):
                raise SceneRejected("L4: too many focus tags in a sentence or clause")
            start = boundary
        self.words += len(clean.split())
        return clean, focus

    def command(self, cmd) -> tuple[dict, Check | None]:
        public = cmd.model_dump(mode="json", exclude_none=True, by_alias=True)
        if isinstance(cmd, Layout):
            slots = SLOTS[cmd.template]
            if set(self.locations.values()) - slots:
                raise SceneRejected("L2: layout drops occupied slots")
            self.slots = slots
        elif isinstance(cmd, Clear):
            if cmd.region != "all" and cmd.region not in self.slots or set(cmd.keep) - self.locations.keys():
                raise SceneRejected("L2: clear references an absent slot or element")
            for ident, slot in list(self.locations.items()):
                if cmd.region in ("all", slot) and ident not in cmd.keep:
                    del self.locations[ident]
                    self.components.pop(ident, None)
                    self.checks.pop(ident, None)
        elif isinstance(cmd, (Write, Say)):
            field = "content" if isinstance(cmd, Write) else "text"
            clean, focus = self.text(getattr(cmd, field))
            public.update({field: clean, "focus": focus})
            if isinstance(cmd, Write):
                if (cmd.slot is None) == (cmd.near is None):
                    raise SceneRejected("L2: write needs exactly one slot or nearby element")
                if cmd.near is not None and cmd.near not in self.locations:
                    raise SceneRejected("L2: nearby element is absent")
                slot = cmd.slot if cmd.slot is not None else self.locations[cmd.near]
                cap = 250 if slot == "main" else 120
                if len(clean) > cap or cmd.style == "rule" and len(clean.split()) > 9:
                    raise SceneRejected("L3: board text exceeds its slot or rule length")
                self.add(cmd.id, slot)
            else:
                allowed = self.student_numbers | frozenset(
                    number for data in self.components.values() for number in _component_texts(data, numeric=True)
                )
                if {m.group() for m in NUMBER.finditer(clean)} - allowed:
                    raise SceneRejected("L8: narration contains an ungrounded number")
        elif isinstance(cmd, Draw):
            if cmd.id not in self.ids and any(self.locations.get(i) == cmd.slot for i in self.components):
                raise SceneRejected("G5: that slot already holds a component; board_clear it or use another slot")
            self.add(cmd.id, cmd.slot)
            self.component(cmd.id, cmd.data)
        elif isinstance(cmd, (Variant, Step, Ask)):
            data = self.components.get(cmd.component_id)
            if data is None:
                raise SceneRejected("L2: checked component is absent")
            previous = self.checks[cmd.component_id]
            if isinstance(cmd, Variant):
                current = self.component(cmd.component_id, cmd.data)
                if type(data) is not type(cmd.data) or data == cmd.data or previous.value == current.value:
                    raise SceneRejected("L7: variant needs fresh data and a different result")
                self.variants.add(cmd.component_id)
            elif isinstance(cmd, Step):
                if not isinstance(data, Tree) or cmd.value == data.insert:
                    raise SceneRejected("unsupported operation or step reveals the checked insertion")
                changed = Tree(component="tree", keys=[*data.keys, cmd.value], insert=data.insert)
                self.component(cmd.component_id, changed)
            else:
                choices = previous.choices
                if bool(choices) != (cmd.ask in {"choose", "tap"}):
                    raise SceneRejected("ask type does not match the checked component")
                public.update(prompt=previous.prompt, options=[
                    {"id": f"option-{i}", "label": label} for i, label in enumerate(choices)
                ])
                return public, Check(previous)
        elif isinstance(cmd, (Point, Mark)):
            self.target(cmd.target)
            if isinstance(cmd, Point):
                self.moves_ms += cmd.hold_ms
            elif (cmd.style == "arrow") != (cmd.source is not None):
                raise SceneRejected("arrow needs a source")
            elif cmd.source is not None:
                self.target(cmd.source)
        elif isinstance(cmd, Zoom):
            if sum((cmd.target is not None, cmd.slot is not None, cmd.reset)) != 1:
                raise SceneRejected("zoom needs one target, slot, or reset")
            if cmd.target is not None:
                self.target(cmd.target)
            if cmd.slot is not None and cmd.slot not in self.slots:
                raise SceneRejected("L2: zoom slot is absent")
            self.moves_ms += cmd.ms
        elif isinstance(cmd, Cite) and cmd.citation_id not in self.citations:
            raise SceneRejected("L10: citation was not retrieved for this lesson")
        return public, None


def validate_scene(
    draft: dict, *, expected_skill: str, minutes: int = 5,
    citations: frozenset[str] = frozenset(), student_numbers: frozenset[str] = frozenset(),
) -> CompiledScene:
    try:
        # The model door owns provider limits. Bound the returned script independently before compiling it.
        size = len(json.dumps(draft, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())
        if size > SCENE_OUTPUT_TOKENS * 4:
            raise SceneRejected("scene exceeds the output budget")
        scene = Scene.model_validate(draft)
        if scene.skill_id != expected_skill or scene.skill_id not in base_skill_ids():
            raise SceneRejected("unknown or mismatched base skill")
        return _compile(scene, minutes, citations, student_numbers)
    except (ValidationError, ValueError, TypeError, RecursionError) as exc:
        if isinstance(exc, SceneRejected):
            raise
        raise SceneRejected("L1: invalid scene or checked component data") from exc


def _compile(scene: Scene, minutes: int, citations: frozenset[str], numbers: frozenset[str]) -> CompiledScene:
    names = [beat.name for beat in scene.beats]
    if names[0] != "placement" or names[-1] != "transfer" or len(set(names)) != len(names):
        raise SceneRejected("lesson needs unique beats opening with placement and ending with transfer")
    compiler = Compiler(citations, numbers)
    beats = []
    for beat in scene.beats:
        commands, check = [], None
        if sum(isinstance(command, Checkpoint) for command in beat.commands) > 1:
            raise SceneRejected("one checkpoint is allowed per beat")
        for index, command in enumerate(beat.commands):
            if isinstance(command, Ask):
                if index != len(beat.commands) - 1:
                    raise SceneRejected("L5/L6: ask must end its beat")
                if beat.name == "transfer" and command.component_id not in compiler.variants:
                    raise SceneRejected("L7: transfer must use a checked variant")
            public, check = compiler.command(command)
            commands.append(public)
        if bool(check) != (beat.name in {"placement", "your_turn", "transfer"}):
            raise SceneRejected("L5: graded beats must end with an ask")
        if beat.name == "transfer":
            placement = beats[0].check
            if check is None or placement is None or check.exercise.value == placement.exercise.value:
                raise SceneRejected("L7: transfer must differ from the placement answer")
        beats.append(CompiledBeat({"name": beat.name, "commands": commands}, compiler.targets(), check))
    if compiler.words * 400 + compiler.moves_ms + sum(20_000 for beat in beats if beat.check) > minutes * 60_000:
        raise SceneRejected("L9: lesson exceeds the session duration")
    return CompiledScene(scene.skill_id, _plain(scene.title), tuple(beats))


def select_scene(
    skill_id: str, *, propose: Proposer | None = None, minutes: int = 5,
    citations: frozenset[str] = frozenset(), student_numbers: frozenset[str] = frozenset(),
) -> CompiledScene | None:
    """Accept structured output from a trusted caller. Invalid output falls back by skill."""
    from .stock import stock_scenes

    settings = get_door_settings()
    if propose is not None and skill_id in base_skill_ids() and settings.models and not settings.llm_fake:
        repair = None
        for _ in range(2):
            try:
                draft = propose(skill_id, repair)
                if draft is None:
                    break
                return validate_scene(draft, expected_skill=skill_id, minutes=minutes,
                                      citations=citations, student_numbers=student_numbers)
            except SceneRejected as exc:
                repair = str(exc)
            except TimeoutError:
                break
    return stock_scenes().get(skill_id)
