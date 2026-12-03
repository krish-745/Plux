"""Opt-in Board presentation sessions. Grades are local feedback."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from threading import Lock
from time import monotonic
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, FastAPI, HTTPException, Path
from pydantic import Field

from .components import ClosedModel
from .runtime import CompiledBeat, CompiledScene, Proposer, select_scene
from .schema import BeatName, Id, Target
from .stock import stock_scenes

SESSION_TTL_S = 1800
SESSION_LIMIT = 256


class Start(ClosedModel):
    skill_id: Id


class Next(ClosedModel):
    action: Literal["next"]
    beat: BeatName


class Answer(ClosedModel):
    action: Literal["answer"]
    beat: BeatName
    response: str = Field(min_length=1, max_length=64)


class Focus(ClosedModel):
    action: Literal["focus"]
    beat: BeatName
    target: Target


Action = Annotated[Next | Answer | Focus, Field(discriminator="action")]


@dataclass
class Session:
    scene: CompiledScene
    expires: float
    cursor: int = 0

    @property
    def beat(self) -> CompiledBeat | None:
        return self.scene.beats[self.cursor] if self.cursor < len(self.scene.beats) else None

    def payload(self) -> dict:
        return {"skill_id": self.scene.skill_id, "title": self.scene.title,
                "beat": self.beat.payload if self.beat else None}

    def act(self, action: Action) -> dict:
        beat = self.beat
        if beat is None or beat.payload["name"] != action.beat:
            raise HTTPException(409, "Board beat has already changed")
        if isinstance(action, Focus):
            if action.target not in beat.targets:
                raise HTTPException(404, "Board target not found")
            return {**self.payload(), "focus": action.target}
        if isinstance(action, Answer):
            if beat.check is None:
                raise HTTPException(409, "Board beat has no open check")
            correct = beat.check.grade(action.response)
            self.cursor = len(self.scene.beats) if correct and action.beat == "placement" else self.cursor + 1
            return {**self.payload(), "correct": correct}
        if beat.check is not None:
            raise HTTPException(409, "Board check needs an answer")
        self.cursor += 1
        return self.payload()


def mount_board(app: FastAPI, *, proposer: Proposer | None = None) -> None:
    router = APIRouter(prefix="/api/board", tags=["board"])
    # Session IDs are unguessable capabilities. This cache contains no student identity or answer history.
    active: OrderedDict[str, Session] = OrderedDict()
    lock = Lock()

    @router.get("/scenes")
    def list_scenes() -> list[dict]:
        return [{"skill_id": scene.skill_id, "title": scene.title} for scene in stock_scenes().values()]

    @router.post("/sessions", status_code=201)
    def start_session(body: Start) -> dict:
        scene = select_scene(body.skill_id, propose=proposer)
        if scene is None:
            raise HTTPException(404, "No stock Board scene for this skill")
        session_id = uuid4().hex
        with lock:
            now = monotonic()
            while active and next(iter(active.values())).expires <= now:
                active.popitem(last=False)
            if len(active) >= SESSION_LIMIT:
                raise HTTPException(503, "Board session capacity reached")
            session = active[session_id] = Session(scene, now + SESSION_TTL_S)
            return {"session_id": session_id, **session.payload()}

    @router.post("/sessions/{session_id}/actions")
    def act(session_id: Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")], body: Action) -> dict:
        with lock:
            session = active.get(session_id)
            if session is None or session.expires <= monotonic():
                active.pop(session_id, None)
                raise HTTPException(404, "Board session not found")
            return session.act(body)

    app.include_router(router)
