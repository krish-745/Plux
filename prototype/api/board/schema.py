"""Versioned lesson scripts and the closed Board command vocabulary."""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from .components import ClosedModel, Component, Number

Id = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]
Target = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_.:-]{0,95}$")]
Text = Annotated[str, StringConstraints(min_length=1, max_length=280)]
Slot = Literal["main", "left", "right", "top", "bottom", "a", "b", "c", "d"]
BeatName = Literal["placement", "why", "build", "rule", "your_turn", "feedback", "transfer", "say_back"]


class Layout(ClosedModel):
    command: Literal["board_layout"]
    template: Literal["single", "split", "stack", "grid2x2"]


class Clear(ClosedModel):
    command: Literal["board_clear"]
    region: Slot | Literal["all"] = "all"
    keep: list[Id] = Field(default_factory=list, max_length=12)


class Write(ClosedModel):
    command: Literal["board_write"]
    id: Id
    slot: Slot | None = None
    near: Id | None = None
    kind: Literal["text", "math", "code", "list", "callout", "quote"] = "text"
    content: Text
    style: Literal["plain", "rule", "muted"] = "plain"


class Draw(ClosedModel):
    command: Literal["board_draw"]
    id: Id
    slot: Slot
    data: Component


class Step(ClosedModel):
    command: Literal["board_step"]
    component_id: Id
    op: Literal["insert"]
    value: Number


class Mark(ClosedModel):
    command: Literal["board_mark"]
    target: Target
    style: Literal["circle", "underline", "highlight", "arrow"]
    source: Target | None = Field(default=None, alias="from")


class Point(ClosedModel):
    command: Literal["board_point"]
    target: Target
    hold_ms: int = Field(default=900, ge=0, le=3000)


class Zoom(ClosedModel):
    command: Literal["board_zoom"]
    target: Target | None = None
    slot: Slot | None = None
    reset: bool = False
    scale: float = Field(default=1, ge=1, le=3)
    ms: int = Field(default=150, ge=0, le=1000)


class Say(ClosedModel):
    command: Literal["board_say"]
    text: Text


class Ask(ClosedModel):
    command: Literal["board_ask"]
    component_id: Id
    ask: Literal["choose", "fill", "tap", "type"]


class Variant(ClosedModel):
    command: Literal["board_variant"]
    component_id: Id
    data: Component


class Cite(ClosedModel):
    command: Literal["board_cite"]
    citation_id: Target


class Checkpoint(ClosedModel):
    command: Literal["board_checkpoint"]
    name: Id


Command = Annotated[
    Layout | Clear | Write | Draw | Step | Mark | Point | Zoom | Say | Ask | Variant | Cite | Checkpoint,
    Field(discriminator="command"),
]


class Beat(ClosedModel):
    name: BeatName
    commands: list[Command] = Field(min_length=1, max_length=16)


class Scene(ClosedModel):
    v: Literal[1]
    skill_id: Id
    title: Text
    beats: list[Beat] = Field(min_length=3, max_length=8)
