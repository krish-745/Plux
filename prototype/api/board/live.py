"""The live Board channel (5 Dec): Plux's agent, the lesson, grading and the voice on one socket.

    WS   /api/board/live?student_id=<id>   the channel (contract: /tmp brief "The live contract"; changes noted there)
    POST /api/board/live/turn              fallback: the same events as text/event-stream (say events carry a TTS ref)
    POST /api/board/live/answer            fallback: grade one answer -> {"events": [...]}
    POST /api/board/live/interrupt         fallback: store spoken_upto for a line
    GET  /api/board/students               the demo's synthetic students, persona -> id

Mounted only with FUNDA_BOARD_RUNTIME=1, beside board/routes.py. Code picks the lesson, never the model: the stock and
cached scenes only (P0); a model-written scene is P1. The pick runs beside the agent, so beat 0 can reach the Board
before the reply does: ground() and the lesson keywords on the student's words first, then what the agent showed or
searched. Grading is code (runtime.Check) and the answer key never leaves the server before the student answers.
Spoken lines obey the voice-copy rule in code (live_events.py) and the voice says only server-held text.
"""
from __future__ import annotations

import asyncio
import itertools
import json
import logging
import os
import queue
import re
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import live_events as lev
from .gen.cache import Pregen, SceneCache
from .gen.generator import SceneRun
from .gen.hybrid import Handoff, opening, stream
from .live_tools import LIVE_TOOLS, MAX_LIVE_COMMANDS, TOOL_DEFS, LiveBoard, explain_lesson, run_live_tool
from .runtime import CompiledScene, Proposer, base_skill_ids
from .stock import stock_scenes

log = logging.getLogger("funda.board.live")

# persona (the frontend's journey.personaId) -> a seed student: config.DEMO_STUDENTS, one place for the demo three.


def _students() -> list[dict]:
    try:
        from prototype.api import views
        from prototype.api.engine import world

        return [{k: s[k] for k in ("id", "persona", "label")} for s in views.demo_students(world())]
    except Exception:  # noqa: BLE001 - the Board shows no picker rather than failing
        log.warning("board students unavailable", exc_info=True)
        return []
QUESTION = re.compile(r"\?|^\s*(what|why|how|when|where|which|who|is|are|does|do|can|could|explain|tell|show|"
                      r"give|define|meaning|difference|example)\b", re.I)
HISTORY_TURNS = 8
STORE_MAX = 256
LINES_MAX = 4096
GROUND_WAIT_S = 6.0
AUDIO_WAIT_S = 60.0
RELATION = re.compile(r"\b(?:link(?:ed|s)?|relat(?:e|ed|es|ion|ionship)|connect(?:ed|s|ion)?|compare[sd]?|"
                      r"difference between|similar(?:ity)?|versus|vs)\b", re.I)
VOICE_ASK = ("Your reply is read aloud: at most 3 short sentences, plain words, numerals, no lists, code or note ids. "
             "Detail goes on the Board.")
LEARN = re.compile(r"\b(?:teach|learn|show me|explain|walk me through|lesson on|start)\b", re.I)
ASIDE_ASK = ("The student is chatting or asking a side question while a lesson is open. Answer it in chat, briefly; "
             "don't start a lesson.")
TEACH_ASK = ("If the student asks to learn something, teach it straight away; the Board shows the lesson. While you "
             "talk you may draw or point on the Board with the board_* tools (at most 2).")
# Code's words for the stock lessons: a skill the student's words name outright (whole-word prefixes, lower case).
KEYWORDS = {
    "bst_search_insert": ("bst", "binary search tree", "search tree"),
    "fnd_aarrr_funnel": ("aarrr", "funnel", "pirate metric"),
    "recursion_call_stack": ("recursion", "recursive", "call stack", "factorial"),
    "fcfs_sjf_srtf": ("fcfs", "sjf", "srtf", "scheduling", "shortest job", "first come first serve"),
    "sql_select_where": ("sql", "where clause", "select statement", "select query"),
    "fnd_prioritising_rice": ("rice score", "rice framework", "prioritis", "prioritiz"),
    "fnd_ltv_cac_ratio": ("ltv", "cac", "lifetime value", "customer acquisition cost"),
    "classification_metrics": ("precision", "recall", "confusion matrix", "f1 score", "classification metric"),
    "x_matrix_multiplication": ("matrix multiplication", "multiply matri", "matrix product"),
    "des_wcag_contrast_ratios": ("wcag", "contrast ratio", "colour contrast", "color contrast"),
}

# Tests and the live run swap these: the agent's model (None: the door's, as run_turn picks it) and ground().
MODEL_FACTORY: Callable[[str], Any] | None = None
WARM_IN_FAKE = False  # tests: let the warm schedule on the fake model


def _scene_root():
    from pathlib import Path

    root = os.environ.get("P1_DATA_DIR")
    return Path(root) / "board_scenes" if root else None


SCENES = SceneCache(_scene_root())  # lane D's per-card cache: memory, plus files under P1_DATA_DIR/board_scenes
PREGEN = Pregen(SCENES, SceneRun)
_SEQ = itertools.count(1)
_SEQ_LOCK = threading.Lock()


def next_seq() -> int:
    with _SEQ_LOCK:
        return next(_SEQ)


class _Store:
    """A small bounded LRU, shared by threads. Holds no answer keys the browser can reach."""

    def __init__(self, cap: int = STORE_MAX) -> None:
        self.cap, self.items, self.lock = cap, OrderedDict(), threading.Lock()

    def put(self, key: Any, value: Any) -> None:
        with self.lock:
            self.items[key] = value
            self.items.move_to_end(key)
            while len(self.items) > self.cap:
                self.items.popitem(last=False)

    def get(self, key: Any) -> Any:
        with self.lock:
            v = self.items.get(key)
            if v is not None:
                self.items.move_to_end(key)
            return v


@dataclass
class Conversation:
    student_id: str
    turns: list[dict] = field(default_factory=list)   # {role: student|professor, text}
    board: dict | None = None                         # {skill, name, session_id}
    spoken_upto: dict | None = None                   # the last interrupt: {turn_id, seq, ms, heard}
    live_board: LiveBoard = field(default_factory=lambda: LiveBoard())  # what Plux drew while talking


@dataclass
class Lesson:
    scene: CompiledScene
    student_id: str
    source: str
    conversation_id: str
    cursor: int = 0                                   # the beat waiting for an answer; len(beats) when done
    answers: list[dict] = field(default_factory=list)
    handoff: Handoff | None = None                    # until the hold after beat 0 (gen/hybrid.py)
    hold_at: int | None = None                        # an outline lesson waits here for Plux's reply (teach_scene)
    wrapped: bool = False                             # the closing line has been said

    @property
    def done(self) -> bool:
        return self.cursor >= len(self.scene.beats)


@dataclass
class Line:
    seq: int
    turn_id: str
    student_id: str
    conversation_id: str | None
    text: str                                         # shown and, via speakable(), spoken
    duration_ms: int | None = None


CONVERSATIONS = _Store()
LESSONS = _Store()
LINES = _Store(LINES_MAX)


# -- speech ---------------------------------------------------------------------------------------------------------

def speech_up() -> bool:
    """Can the server voice speak right now? VOICE_FAKE answers yes with silence (tests need no container)."""
    try:
        from prototype.api.speech import config as sc

        s = sc.get_speech_settings()
        if s.voice != "on" or s.tts_engine == "off":
            return False
        if s.voice_fake:
            return True
        if s.tts_engine in sc.BROWSER_TTS:
            return s.tts_where == "server" and sc.server_voice() is not None
        return sc.voice_up()
    except Exception:  # noqa: BLE001
        log.warning("speech check failed", exc_info=True)
        return False


def _spoken_form(text: str) -> tuple[str, str]:
    from prototype.api.speech.normalise import lang_of, speakable

    return " ".join(speakable(text)), lang_of(text)


class AudioWorker:
    """One per socket: synthesises say lines in order from server-held text and sends binary frames. `cancel()`
    (barge-in) drops every queued line and stops the one being made between chunks."""

    def __init__(self, chan: Channel) -> None:
        self.chan, self.q, self.gen = chan, queue.Queue(), 0
        self.lock = threading.Lock()
        threading.Thread(target=self._loop, daemon=True, name="board-live-audio").start()

    def put(self, turn: Turn | None, line: Line) -> None:
        if turn:
            turn.audio_pending(+1)
        self.q.put((self.gen, turn, line))

    def cancel(self) -> list[int]:
        with self.lock:
            self.gen += 1
        dropped = []
        while True:
            try:
                _, turn, line = self.q.get_nowait()
            except queue.Empty:
                return dropped
            dropped.append(line.seq)
            if turn:
                turn.audio_pending(-1)

    def close(self) -> None:
        self.cancel()
        self.q.put(None)

    def _loop(self) -> None:
        from prototype.api.speech import tts

        while True:
            item = self.q.get()
            if item is None:
                return
            gen, turn, line = item
            try:
                if gen == self.gen:
                    self._speak(tts, gen, turn, line)
            except Exception:  # noqa: BLE001 - captions carry on
                log.warning("board live audio failed", exc_info=True)
                self.chan.emit(line.turn_id, "error", code="audio_failed", message="Captions only for this line.")
            finally:
                if turn:
                    turn.audio_pending(-1)

    def _speak(self, tts, gen: int, turn: Turn | None, line: Line) -> None:
        say, lang = _spoken_form(line.text)
        stream = tts.open_stream(say, lang) if say else None
        if stream is None:
            self.chan.emit(line.turn_id, "error", code="speech_down", message="Captions only.")
            return
        self.chan.emit(line.turn_id, "audio_start", seq=line.seq, rate=lev.RATE, format="pcm_s16le")
        sent, carry, cut = 0, b"", False
        try:
            for chunk in stream:
                if gen != self.gen:
                    cut = True
                    break
                data = carry + chunk
                carry = data[len(data) & ~1:] if len(data) % 2 else b""
                data = data[:len(data) - len(carry)]
                if not data:
                    continue
                self.chan.send_bytes(lev.audio_frame(line.seq, data))
                if turn and sent == 0:
                    turn.clock.mark("first_audio_ms")
                sent += len(data)
        except Exception:  # a stalled or dropped voice stream: end the line cleanly so the Board never waits on it
            log.warning("board live audio stream broke after %d bytes", sent, exc_info=True)
        finally:
            close = getattr(stream, "close", None)
            if close:
                close()
        line.duration_ms = lev.pcm_ms(sent)
        end = {"seq": line.seq, "duration_ms": line.duration_ms}
        if cut:
            end["interrupted"] = True
        self.chan.emit(line.turn_id, "audio_end", **end)


# -- the channel ----------------------------------------------------------------------------------------------------

class Channel:
    """What a turn talks to. `send` takes a dict (JSON) or bytes (an audio frame) and must be thread-safe.
    `audio`: frames over this channel (the socket); else say events carry a ref for /speech/tts (the SSE fallback)."""

    def __init__(self, student_id: str, send: Callable[[Any], None], audio: bool) -> None:
        self.student_id, self._send = student_id, send
        self.speech = bool(audio) and speech_up()
        self.audio = AudioWorker(self) if self.speech else None
        self.refs = not audio
        self.current: Turn | None = None

    def emit(self, turn_id: str, kind: str, **data: Any) -> None:
        self._send({"type": kind, "turn_id": turn_id, **data})

    def send_bytes(self, frame: bytes) -> None:
        self._send(frame)

    def say(self, turn: Turn | None, turn_id: str, conversation_id: str | None, text: str,
            focus: list[dict] | None = None, voice: bool = True) -> int:
        """One say event for a line that passes the rule, then its audio when the turn asked for voice."""
        seq = next_seq()
        _say_with_seq(self, turn, turn_id, conversation_id, seq, text, focus or [], voice)
        return seq

    def interrupt(self, seq: int | None, spoken_upto_ms: int | None) -> dict:
        dropped = self.audio.cancel() if self.audio else []
        return store_interrupt(self.student_id, seq, spoken_upto_ms, dropped)

    def close(self) -> None:
        if self.audio:
            self.audio.close()


def _store_ref(turn_id: str, line: Line, student_id: str) -> str | None:
    """SSE clients fetch the voice by ref (§5.3): the server stores the line first."""
    try:
        from prototype.api.speech import spoken

        return spoken.put(f"turn:{turn_id}:{line.seq}", student_id, _spoken_form(line.text)[0] or line.text)
    except Exception:  # noqa: BLE001
        log.warning("spoken line not stored", exc_info=True)
        return None


def store_interrupt(student_id: str, seq: int | None, ms: int | None, dropped: list[int] | None = None) -> dict:
    """Talking over Plux (VOX-03): keep how far the line got. The next turn's history carries only what was heard."""
    line: Line | None = LINES.get(seq) if seq is not None else None
    if line is None or line.student_id != student_id:
        return {"stored": False, "dropped": dropped or []}
    ms = max(0, int(ms or 0))
    chars = len(line.text)
    if line.duration_ms:
        chars = min(chars, int(len(line.text) * ms / max(1, line.duration_ms)))
    heard = line.text[:chars].rsplit(" ", 1)[0] if chars < len(line.text) else line.text
    upto = {"turn_id": line.turn_id, "seq": seq, "ms": ms, "heard": heard}
    conv: Conversation | None = CONVERSATIONS.get(line.conversation_id) if line.conversation_id else None
    if conv is not None and conv.student_id == student_id:
        conv.spoken_upto = upto
        for t in reversed(conv.turns):
            if t["role"] == "professor" and t.get("turn_id") == line.turn_id:
                t["heard"] = _heard_reply(t, line)
                break
    return {"stored": True, "spoken_upto": upto, "dropped": dropped or []}


def _heard_reply(t: dict, line: Line) -> str:
    """The reply as the student heard it: the spoken lines before the cut one, and the cut one's start."""
    heard = [x.text for x in (LINES.get(s) for s in t.get("seqs", [])) if x is not None and x.seq < line.seq]
    upto = (CONVERSATIONS.get(line.conversation_id) or Conversation("")).spoken_upto or {}
    return " ".join([*heard, upto.get("heard", "")]).strip() + " (cut off)"


# -- the lesson pick ------------------------------------------------------------------------------------------------

def scene_key(skill: str) -> tuple:
    """04b:98 / lane D: (card, level, language, scene_version, seed)."""
    from .gen import prompt

    return (skill, "beginner", "en", prompt.scene_version(), 0)


def cached(skill: str) -> CompiledScene | None:
    """A model scene made ahead and stored in lane D's cache, recompiled through the same lints."""
    from .gen.compile import compile_draft

    hit = SCENES.get(scene_key(skill))
    if hit is None:
        return None
    try:
        return compile_draft(hit["draft"], mode=hit["mode"])
    except Exception:  # noqa: BLE001 - a stale entry: stock or explain serves instead
        log.warning("cached scene for %s did not recompile", skill, exc_info=True)
        return None


def has_lesson(skill: str) -> bool:
    """A verified lesson is ready: cached (made ahead) or stock."""
    return skill in stock_scenes() or SCENES.get(scene_key(skill)) is not None


def _own_lesson(skill: str) -> tuple[CompiledScene, str] | None:
    scene = cached(skill)
    if scene is not None:
        return scene, "cache"
    if skill in stock_scenes():
        return stock_scenes()[skill], "stock"
    scene = explain_lesson(skill)
    return (scene, "explain") if scene is not None else None


def part_skills(topic: str) -> list[str]:
    """The skills `part_of` a group topic (the *_l2_* ids a student's model and plan carry), in id order."""
    try:
        from prototype.api import db

        with db.cursor() as cur:
            cur.execute("SELECT e.src FROM kg_edges e JOIN kg_nodes n ON n.id = e.src AND n.kind = 'skill' "
                        "WHERE e.type = 'part_of' AND e.dst = %s ORDER BY e.src", (topic,))
            return [r["src"] for r in cur.fetchall()]
    except Exception:  # noqa: BLE001
        log.warning("board live part_of lookup failed", exc_info=True)
        return []


def resolve_skill(skill: str) -> str:
    """A group topic with no lesson of its own stands for the skill lesson_for would teach from it."""
    if _own_lesson(skill) is not None:
        return skill
    parts = part_skills(skill)
    return next((p for p in parts if has_lesson(p)), None) or next((p for p in parts if explain_lesson(p) is not None), skill)


def lesson_for(skill: str) -> tuple[CompiledScene, str] | None:
    """Cache first (made ahead), then stock, then the code-built explain lesson: a known card is never chat only.
    A group topic (no lesson of its own) teaches one of its skills: a made-ahead or stock one first, else the first
    that explains."""
    own = _own_lesson(skill)
    if own is not None:
        return own
    parts = part_skills(skill)
    for part in parts:
        if has_lesson(part):
            return _own_lesson(part)
    for part in parts:
        scene = explain_lesson(part)
        if scene is not None:
            return scene, "explain"
    return None


def drawable() -> dict[str, bool]:
    """Skills with a ready verified lesson (kept for the keyword pick)."""
    return {k: True for k in KEYWORDS if has_lesson(k)}


def keyword_skills(text: str) -> list[str]:
    low = (text or "").lower()
    hits = []
    for skill, words in KEYWORDS.items():
        n = sum(1 for w in words if re.search(rf"\b{re.escape(w)}", low))
        if n:
            hits.append((-n, skill))
    return [s for _, s in sorted(hits)]


def ground_skills(student_id: str, text: str) -> dict:
    """ground() over the student's graphs: {skills, near, ms}. Never raises."""
    t = time.monotonic()
    out: dict = {"skills": [], "near": [], "error": None}
    try:
        from kb.ground import ground

        from prototype.api import engine, retrieve

        graphs = retrieve.graphs_for(engine.world().profile(student_id))
        g = ground(graphs, text, k=3)
        out["skills"] = list(g.skills)
        try:
            from kb import retrieve as kb_retrieve

            out["near"] = kb_retrieve._skills_of(graphs, g.nodes[:8])
        except Exception:  # noqa: BLE001
            out["near"] = []
    except Exception as e:  # noqa: BLE001 - the keywords and the agent still pick
        log.warning("board live ground failed", exc_info=True)
        out["error"] = type(e).__name__
    out["ms"] = int((time.monotonic() - t) * 1000)
    return out


GROUND: Callable[[str, str], dict] = ground_skills


def _covers(note_ids: list[str]) -> list[str]:
    """The skills behind the notes the agent searched (kg `covers` edges), strongest first."""
    if not note_ids:
        return []
    try:
        from prototype.api import db

        with db.cursor() as cur:
            cur.execute("SELECT e.src, e.dst FROM kg_edges e JOIN kg_nodes n ON n.id = e.dst AND n.kind = 'skill' "
                        "WHERE e.type = 'covers' AND e.src = ANY(%s) ORDER BY e.w DESC NULLS LAST, e.dst",
                        (list(note_ids),))
            return list(dict.fromkeys(r["dst"] for r in cur.fetchall()))
    except Exception:  # noqa: BLE001
        log.warning("board live covers lookup failed", exc_info=True)
        return []


def early_pick(text: str, grounded: dict) -> tuple[str, str] | None:
    """Before the agent answers: a ready lesson ground() resolved, then one the student's words name, then ground()'s
    top card with the code-built explain lesson (made at once; the model scene is warmed for next time)."""
    skills = list(grounded.get("skills") or [])
    for skill in skills:
        if has_lesson(skill):
            return skill, "ground"
    for skill in keyword_skills(text):
        if has_lesson(skill):
            return skill, "named"
    base = base_skill_ids()
    return next(((k, "ground") for k in skills if k in base), None)


def late_pick(out: Any, grounded: dict) -> tuple[str, str] | None:
    """After the agent: the lesson or cards it showed, the skills behind the notes it searched, then ground()'s near."""
    ranked: list[tuple[str, str]] = []
    for s in getattr(out, "shows", None) or []:
        if s.get("kind") == "lesson":
            ranked.append((s["data"].get("card"), "agent_show"))
        elif s.get("kind") in ("cards", "map"):
            ranked += [(i, "agent_show") for i in s["data"].get("ids") or []]
    notes = []
    for c in getattr(out, "calls", None) or []:
        if c["name"] == "search_notes":
            notes += [n["id"] for n in (c.get("result") or {}).get("notes") or [] if n.get("id")]
    ranked += [(k, "agent_search") for k in _covers(list(dict.fromkeys(notes + list(getattr(out, "cites", [])))))]
    ranked += [(k, "ground_near") for k in grounded.get("near") or []]
    ready = next(((k, src) for k, src in ranked if has_lesson(k)), None)
    if ready:
        return ready
    base = base_skill_ids()  # nothing ready: the strongest known card gets the explain lesson (ground_near is too weak)
    return next(((k, src) for k, src in ranked if k in base and src != "ground_near"), None)


def _name(skill: str) -> str:
    try:
        from prototype.api.plux import kgdata

        return kgdata.graph().names.get(skill, skill)
    except Exception:  # noqa: BLE001
        return skill


def _link(a: str, b: str, hops: int = 3) -> dict:
    """A real link between two skills: a `requires` path of up to 3 steps either way, or a note covering both."""
    out: dict = {"linked": False, "path": [], "notes": []}
    try:
        from prototype.api import db

        with db.cursor() as cur:
            cur.execute("SELECT src FROM kg_edges WHERE type = 'covers' AND dst = %s "
                        "INTERSECT SELECT src FROM kg_edges WHERE type = 'covers' AND dst = %s", (a, b))
            out["notes"] = sorted(r["src"] for r in cur.fetchall())[:5]
            prev, frontier = {a: None}, {a}
            for _ in range(hops):
                if not frontier or b in prev:
                    break
                cur.execute("SELECT src, dst FROM kg_edges WHERE type = 'requires' "
                            "AND (src = ANY(%s) OR dst = ANY(%s))", (list(frontier), list(frontier)))
                nxt = set()
                for r in cur.fetchall():
                    for here, there in ((r["src"], r["dst"]), (r["dst"], r["src"])):
                        if here in frontier and there not in prev:
                            prev[there] = here
                            nxt.add(there)
                frontier = nxt
            if b in prev:
                path, node = [], b
                while node is not None:
                    path.append(node)
                    node = prev[node]
                out["path"] = path[::-1]
    except Exception:  # noqa: BLE001
        log.warning("board live link check failed", exc_info=True)
    out["linked"] = bool(out["path"] or out["notes"])
    return out


def next_cards(skill: str, k: int = 2) -> list[str]:
    """The next cards to write ahead: only cards a student can open on the Board (the linked set, KEYWORDS) whose model
    lesson isn't written yet, the ones this card leads to or shares a prerequisite with first. Cards no link reaches
    (MIPS, Hive...) used to be written here and never seen."""
    from prototype.api.plux import kgdata

    reach = [c for c in KEYWORDS if c != skill and SCENES.get(scene_key(c)) is None]
    near = {*kgdata.dependents(skill), *(d for p in kgdata.prereqs(skill) for d in kgdata.dependents(p))}
    fam = _family(skill)
    return sorted(reach, key=lambda c: (c not in near, _family(c) != fam))[:k]


def _family(skill: str) -> str:
    """Founder, design and maths cards carry a prefix; the rest are computing."""
    head = skill.split("_", 1)[0]
    return head if head in ("fnd", "des", "x") else "cs"


def _may_generate() -> bool:
    """A real model, the warm not switched off, and the day's cap (LLM_DAILY_CAP) not reached."""
    from prototype.api.config import get_door_settings

    if os.environ.get("BOARD_LIVE_WARM", "1").strip().lower() in ("0", "false", "off", "no"):
        return False
    ds = get_door_settings()
    if (ds.llm_fake and not WARM_IN_FAKE) or not (ds.models or ds.llm_fake):
        return False
    try:
        from prototype.api.llm import get_llm

        llm = get_llm()
        return llm is not None and llm.door.cap_error() is None
    except Exception:  # noqa: BLE001
        return False


def hybrid_card(skill: str) -> Any:
    """The card to open as a hybrid lesson (code beat 0 now, the model's scene written beside it) when a model may be
    asked and no scene is cached yet; else None."""
    from .gen import prompt

    return prompt.cards().get(skill) if _may_generate() and SCENES.get(scene_key(skill)) is None else None


def warm(skill: str, own: bool = True) -> list[str]:
    """DECISIONS 9 + orchestrator (5 Dec): lessons are made ahead. After a card is picked, its model scene (if not yet
    cached) and the next 2 cards' are written in the background by lane D's generator on the `scene` call type, door
    cache on, and served from the cache next time. Never on the turn's path. `own=False`: the card's own scene is
    already being written by its hybrid lesson. Returns the skills scheduled."""
    from .gen import prompt

    if not _may_generate():
        return []
    want = ([skill] if own and SCENES.get(scene_key(skill)) is None else []) + next_cards(skill)
    cards = [prompt.cards()[k] for k in want if k in prompt.cards()]
    if not cards:
        return []
    PREGEN.schedule(cards, ahead=len(cards))
    return [c.skill_id for c in cards]


# -- the agent ------------------------------------------------------------------------------------------------------

def summarise(name: str, args: dict, result: Any) -> str:
    """One plain line per tool call, for the "how this was made" trail. Never the raw result."""
    res = result if isinstance(result, dict) else {}
    if res.get("error"):
        return f"refused: {res['error']}"
    if name == "search_notes":
        notes = res.get("notes") or []
        titles = "; ".join(str(n.get("title") or n.get("id")) for n in notes[:3])
        return f"{len(notes)} notes" + (f": {titles}" if titles else "")
    if name == "open_lesson":
        return f"opened {_name(args.get('card') or '')}"
    if name in ("show_cards",):
        return f"showed {len(res.get('shown') or [])} cards"
    if name == "explain_path":
        return (f"needs {', '.join(res.get('needs') or []) or 'nothing'}; "
                f"leads to {', '.join(res.get('leads_to') or []) or 'nothing'}")
    if name == "attach_figure":
        return "attached a figure" if res.get("attached") else "no figure"
    keys = ", ".join(list(res)[:4])
    return f"done ({keys})" if keys else "done"


class _Tap:
    """Wraps the agent's model so each tool call reaches the Board as it happens: the tool's result is the last message
    when the agent asks the model for its next round."""

    def __init__(self, inner: Any, on_tool: Callable[[str, dict, Any], None],
                 board_tool: Callable[[str, dict], dict] | None = None) -> None:
        self.inner, self.on_tool, self.board_tool, self.seen, self.board_n = inner, on_tool, board_tool, 0, 0
        self.on_messages: Callable[[list[dict]], None] | None = None  # the gate reads what the model is shown

    def next(self, offered: list[str], messages: list[dict] | None = None) -> dict:
        """A live Board command (DECISIONS 3) is answered here and the round goes on, so the agent loop never sees
        it; every other step goes back to the agent."""
        messages = messages if messages is not None else []
        while True:
            self.flush(messages)
            if self.on_messages is not None:
                self.on_messages(messages)
            step = self.inner.next(offered, messages)
            if "tool" not in step or step["tool"] not in LIVE_TOOLS or self.board_tool is None \
                    or self.board_n >= MAX_LIVE_COMMANDS:
                return step
            self.board_n += 1
            result = self.board_tool(step["tool"], step.get("args") or {})
            cid = step.get("id") or f"board_{self.board_n}"
            messages.append({"role": "assistant", "content": None, "tool_calls": [{"id": cid, "type": "function",
                             "function": {"name": step["tool"], "arguments": json.dumps(step.get("args") or {})}}]})
            messages.append({"role": "tool", "tool_call_id": cid, "content": json.dumps(result, ensure_ascii=False)})

    def flush(self, messages: list[dict]) -> None:
        calls: dict[str, tuple[str, dict]] = {}
        n = 0
        for m in messages:
            for tc in m.get("tool_calls") or []:
                fn = tc.get("function") or {}
                try:
                    args = json.loads(fn.get("arguments") or "{}")
                except ValueError:
                    args = {}
                calls[tc.get("id")] = (fn.get("name"), args)
            if m.get("role") == "tool":
                n += 1
                if n > self.seen:
                    self.seen = n
                    name, args = calls.get(m.get("tool_call_id"), ("tool", {}))
                    try:
                        result = json.loads(m.get("content") or "null")
                    except ValueError:
                        result = None
                    self.on_tool(name, args, result)


def _model_for(ctx: dict, text: str, gate: _Gate) -> Any:
    """The agent's model as run_turn would pick it (plux.agent._default_model), with the `turn` round streamed."""
    from prototype.api.plux import calls, lanes

    from .live_model import StreamingTurnModel

    if MODEL_FACTORY is not None:
        return MODEL_FACTORY(text)
    lane = lanes.choose(ctx, text, "main")
    call = calls.for_lane("agent" if lanes.agent_tools() and lane != "side" else lane)
    # Latency (04g, first sentence < 2 s): each Board tool round costs a whole model round before any text, so they
    # are offered only while the Board has no lesson; with one, the first round is the reply.
    return StreamingTurnModel(call.type, gate.piece, gate.round,
                              extra_tools=lambda: [] if gate.turn.picked else TOOL_DEFS)


class _Gate:
    """Holds streamed text back until a whole sentence has passed the agent's own checks (plux/agent.py: phone, leak,
    claims), then sends it as text_delta. At the end, `settle` makes what was sent match the agent's reply exactly:
    the missing sentences follow, or one `text_reset` replaces it when the agent ended on something else. In voice
    mode the reply is cut at its 3rd sentence end (DECISIONS 6): the rest is never written or spoken."""

    def __init__(self, turn: Turn, student_text: str, cap: int | None = None) -> None:
        self.turn, self.student_text, self.cap = turn, student_text, cap
        self.buf, self.sent, self.results, self.backed_off = "", [], [], False
        self.shown = ""  # the context the model was given this round: a number read off it is backed
        self.lock = threading.Lock()

    def see(self, messages: list[dict]) -> None:
        from prototype.api.plux.agent import shown_text

        self.shown = shown_text(messages)

    def round(self) -> None:
        with self.lock:
            self.buf = ""  # text before a tool call is not the reply

    def tool_result(self, result: Any) -> None:
        self.results.append(result)

    def piece(self, text: str) -> None:
        from prototype.api.plux.agent import SENTENCE

        with self.lock:
            self.buf += text
            parts = SENTENCE.split(self.buf.lstrip())
            if len(parts) < 2:
                return
            self.buf = parts[-1]
            for s in (p.strip() for p in parts[:-1] if p.strip()):
                self._send(s)

    def _send(self, s: str) -> None:
        from prototype.api.plux import claims
        from prototype.api.plux.agent import LEAK
        from support_data.safety import model_phone

        if model_phone(s) or LEAK.search(s) or (self.cap is not None and len(self.sent) >= self.cap):
            return
        s = claims.keep(s, {"tool_results": [*self.results, self._board_data()], "student_text": self.student_text,
                            "shown": self.shown})
        if not s:
            return  # on the Board an unbacked sentence is dropped, never replaced by a canned back-off line
        self.turn.emit("text_delta", text=s if not self.sent else " " + s)
        self.sent.append(s)

    def _board_data(self) -> dict:
        """What the open lesson drew, so a number Plux reads off the Board counts as backed."""
        board = self.turn.conv.board if getattr(self.turn, "conv", None) else None
        lesson = LESSONS.get(board["session_id"]) if board else None
        return {"board": [b.payload for b in lesson.scene.beats]} if lesson else {}

    def settle(self, sentences: list[str]) -> list[str]:
        from prototype.api.plux import claims

        sentences = [s for s in sentences if s not in claims.BACK_OFFS] or sentences
        sentences = sentences[:self.cap] if self.cap is not None else sentences
        with self.lock:
            n = len(self.sent)
            if sentences[:n] == self.sent:
                for s in sentences[n:]:
                    self.turn.emit("text_delta", text=s if not self.sent else " " + s)
                    self.sent.append(s)
            else:
                self.turn.emit("text_reset", text=" ".join(sentences))
                self.sent = list(sentences)
            return list(self.sent)


# -- a turn ---------------------------------------------------------------------------------------------------------

class TurnReq(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{32}$")
    voice: bool = False
    mode: Literal["type", "ptt", "call"] = "type"
    aside: bool = False  # a side question or chat: Plux answers in chat only and never opens or switches a lesson
    skill_id: str | None = Field(default=None, max_length=120, pattern=r"^[A-Za-z0-9_:.\-]+$")  # a card opened by name


class Turn:
    def __init__(self, chan: Channel, req: TurnReq, clock: lev.Clock | None = None) -> None:
        self.chan, self.req = chan, req
        self.clock = clock or lev.Clock()
        self.id = uuid4().hex[:12]
        self.superseded = False
        self._pending, self._idle = 0, threading.Event()
        self._idle.set()
        self._lock = threading.Lock()
        self.picked = False
        self._pick_lock = threading.Lock()
        self.held: tuple[str, Lesson] | None = None  # an outline lesson waiting for the reply
        self.released = False
        self.gate = _Gate(self, req.text, lev.MAX_SPOKEN_SENTENCES if req.voice else None)

    def audio_pending(self, d: int) -> None:
        with self._lock:
            self._pending += d
            (self._idle.clear if self._pending > 0 else self._idle.set)()

    def emit(self, kind: str, **data: Any) -> None:
        if self.superseded and kind != "turn_end":
            return
        if kind == "text_delta":
            self.clock.mark("first_text_ms")
        elif kind == "beat":
            self.clock.mark("first_beat_ms")
        self.chan.emit(self.id, kind, **data)

    def run(self) -> None:
        try:
            self._run()
        except Exception:  # noqa: BLE001 - the socket stays up; the Board shows captions or stock
            log.warning("board live turn failed", exc_info=True)
            self.emit("error", code="turn_failed", message="That turn didn't finish. Ask again.")
        finally:
            try:
                self._release("")  # a held lesson never stays stuck: the outline plays on
            except Exception:  # noqa: BLE001
                log.warning("board release failed", exc_info=True)
            self._idle.wait(AUDIO_WAIT_S)
            self.emit("turn_end", latency=self.clock.latency())

    def _run(self) -> None:
        req, sid = self.req, self.chan.student_id
        conv_id = req.conversation_id or uuid4().hex
        conv: Conversation | None = CONVERSATIONS.get(conv_id)
        if conv is None or conv.student_id != sid:
            conv_id, conv = (conv_id if conv is None else uuid4().hex), Conversation(sid)
        CONVERSATIONS.put(conv_id, conv)
        self.conv_id, self.conv = conv_id, conv
        self.emit("turn_start", conversation_id=conv_id)

        history = [{"role": t["role"], "text": t.get("heard") or t["text"]} for t in conv.turns[-HISTORY_TURNS:]]
        # 6 Dec: the Board talks on the student's own thread (plux/chat_store), the one the sidebar uses, so the agent's
        # context reads the conversation, its summary and recalled chat from the database and they survive a reload.
        # The in-memory turns stay for picking what to ground and as the history when no thread can be read.
        from prototype.api.plux import chat_store

        self.thread = chat_store.thread_for(sid, None)
        board = conv.board
        relation = bool(board and RELATION.search(req.text))
        earlier = [t["text"] for t in history if t["role"] == "student"][-1:]
        gtext = req.text if relation else " ".join([*earlier, req.text])

        # A lesson opens only when nothing is on the Board or the student asks to learn something; chatting about the
        # lesson on screen (or a by-the-way) never swaps it out.
        teach = not req.aside and (not board or bool(LEARN.search(req.text)))
        page: dict = {"screen": "board", "ask": TEACH_ASK if teach else ASIDE_ASK}
        if teach:  # an outline lesson is written from this reply (teach_scene): three short parts, in order
            page["ask"] += (" Answer in three short parts, one or two plain sentences each, no code or lists: what it "
                            "is; one small example; what it is for.")
        if board:
            page.update(topic=board["skill"], board=f"The Board is showing a lesson on {board['name']}.")
        if req.voice:
            page["ask"] += " " + VOICE_ASK

        pool = ThreadPoolExecutor(max_workers=3)
        grounded: dict = {"skills": [], "near": []}
        try:
            ground_f = pool.submit(GROUND, sid, gtext)
            pick_f = None
            if not teach:
                agent_f = pool.submit(self._agent, req.text, page, history)
            elif relation:
                page["ask"] = self._relation(ground_f, board, req.text) + (" " + VOICE_ASK if req.voice else "")
                agent_f = pool.submit(self._agent, req.text, page, history)
            else:
                agent_f = pool.submit(self._agent, req.text, page, history)
                if req.skill_id:  # the student opened this card: teach it, don't guess from the words
                    self._lesson(req.skill_id, "card")
                named = next((k for k in keyword_skills(req.text) if has_lesson(k)), None)
                if named and not self.picked:  # the student's words name a lesson outright: no need to wait for ground()
                    self._lesson(named, "named")
                pick_f = pool.submit(self._ground_pick, ground_f, gtext)  # never holds the reply back
            out = agent_f.result()
            reply = " ".join(out.sentences) if out is not None else "I couldn't answer that just now. Ask me again."
            reply = " ".join(self.gate.settle([s for s in (out.sentences if out is not None else [reply])
                                               if s.strip()]))
            if not reply.strip():  # the model only called a tool (it opened a lesson): never leave the student in silence
                opened = self.picked or any(c.get("name") == "open_lesson" for c in (getattr(out, "calls", None) or []))
                reply = ("Here it is on the Board. Start with the question there." if opened
                         else "I couldn't answer that just now. Ask me again.")
                self.emit("text_delta", text=reply)
            seqs = []
            for line in lev.say_lines(reply):
                try:  # a line with code or markup isn't spoken; the reply still shows whole in the chat
                    seqs.append(self.chan.say(self, self.id, conv_id, line, voice=req.voice))
                except ValueError:
                    log.info("board: unspoken line skipped")
            if pick_f is not None:
                try:
                    grounded = pick_f.result(timeout=GROUND_WAIT_S)
                except Exception:  # noqa: BLE001 - ground() is late: the agent's picks still apply
                    grounded = {"skills": [], "near": []}
        finally:
            pool.shutdown(wait=False)
        if teach and not relation and not self.picked:
            late = late_pick(out, grounded)
            if late:
                self._lesson(*late)
            if not self.picked:
                self.emit("tool", name="pick_lesson", args={}, result_summary="no card found for this; chat only")
        conv.turns += [{"role": "student", "text": req.text[:1500]},
                       {"role": "professor", "text": reply[:1500], "turn_id": self.id, "seqs": seqs}]
        if self.thread and out is not None and out.lane == "main" and not (out.guard or out.fallback_used
                                                                           or out.roleplay or out.mode == "roleplay"):
            chat_store.record(sid, self.thread["id"], self.id, req.text, reply, cites=out.cites, sources=out.sources,
                              page={"screen": "board", **({"topic": board["skill"]} if board else {})}, ms=out.ms)
        # a fallback line ("I'll have that in a moment") is never written on the Board: the outline plays instead
        self._release(reply if out is not None and not out.fallback_used else "")
        self._change_card(out, sid)

    def _release(self, reply: str) -> None:
        """The held outline lesson goes on with Plux's own words on the Board (teach_scene); the model's whole lesson
        if it is ready by now; else the outline as it was."""
        with self._pick_lock:
            self.released = True
            held, self.held = self.held, None
        if held is None:
            return
        session_id, lesson = held
        if lesson.handoff is not None and join_model(lesson):
            pass
        else:
            filled = teach_scene(lesson.scene, reply)
            if filled is not None:
                lesson.scene = filled
                lesson.source = "explain+plux"
        lesson.hold_at = None
        send_beats(self.chan, self, self.id, session_id, lesson, voice=self.req.voice)

    def _change_card(self, out: Any, sid: str) -> None:
        """A plan change the agent proposed becomes the Professor's Change card (plux.changes.cards, as /api/turn
        does): the student taps Accept or Not now on the Board; nothing applies without the tap unless the engine's
        own tier says so."""
        if out is None or not getattr(out, "writes", None) or out.fallback_used or self.req.aside:
            return
        try:
            from prototype.api.plux import changes as plux_changes

            made = plux_changes.cards(sid, self.thread["id"] if self.thread else None, self.req.text, out.writes,
                                      limit=1)
        except Exception:  # noqa: BLE001 - the reply still stands
            log.warning("board change card failed", exc_info=True)
            return
        if made:
            c = made[0]
            self.emit("change", text=c.get("text") or "", proposal=c.get("proposal"), actions=c.get("actions") or [])
            self.emit("tool", name="propose_change", args={}, result_summary="a change card for the student to decide")

    def _agent(self, text: str, page: dict, history: list[dict]) -> Any:
        from prototype.api.modeldoor.door import call_meta
        from prototype.api.plux.agent import TurnIn, run_turn

        # Demo (6 Dec): a question asked mid-lesson is still an aside (it never swaps the lesson), but it runs on the
        # main lane with the notes searched first; only small talk stays on the side lane ("I have no notes on that").
        small_talk = bool(self.req.aside) and not QUESTION.search(text)
        ctx = {"page": page, "btw": small_talk, "end": False, "off_record": False, "history": history}
        thread = getattr(self, "thread", None)
        if small_talk:
            # an aside runs on the side lane, which doesn't build the agent's context: it gets this Board talk's last
            # turns (asides included) as "Student: / You:" lines, else the thread's
            from prototype.api.plux import chat_store

            lines = [f"{'Student' if t['role'] == 'student' else 'You'}: {t['text']}" for t in history[-6:]]
            ctx["history"] = lines or chat_store.recent_lines(thread)
        elif thread:  # main: agent_context reads the thread's turns; a passed history would win over them
            ctx["thread_id"], ctx["history"] = thread["id"], []

        def on_tool(name: str, args: dict, result: Any) -> None:
            self.gate.tool_result(result)
            self.emit("tool", name=name, args=args, result_summary=summarise(name, args, result))

        tap = _Tap(_model_for(ctx, text, self.gate), on_tool, self._board_tool)
        tap.on_messages = self.gate.see
        try:
            with call_meta(off_record=False):
                # The main lane's own notes pre-search answers questions; the forced deeper pass (TurnIn.deep) falls
                # back to "I'll have that in a moment" when the notes have no vectors, so the Board doesn't force it.
                out = run_turn(TurnIn(student_id=self.chan.student_id, text=text, context=ctx, lane="main"), model=tap)
        except Exception:  # noqa: BLE001
            log.warning("board live agent failed", exc_info=True)
            self.emit("error", code="agent_failed", message="Plux couldn't answer; the Board still works.")
            return None
        for c in out.calls[tap.seen - tap.board_n:]:  # a round the loop ended on (a closed role play, a failure)
            self.emit("tool", name=c["name"], args=c["args"],
                      result_summary=summarise(c["name"], c["args"], c["result"]))
        return out

    def _board_tool(self, name: str, args: dict) -> dict:
        """A live Board command from the model, linted against this conversation's Board; sent as `board_command`."""
        targets: frozenset[str] = frozenset()
        board = self.conv.board
        if board:
            lesson: Lesson | None = LESSONS.get(board["session_id"])
            if lesson is not None:
                targets = lesson.scene.beats[min(lesson.cursor, len(lesson.scene.beats) - 1)].targets
        command, result = run_live_tool(self.conv.live_board, name, args, targets)
        if command is not None:
            self.clock.mark("first_beat_ms")
            self.emit("board_command", command=command)
        return result

    def _relation(self, ground_f, board: dict, text: str) -> str:
        """How does the lesson on the Board relate to another topic? Code finds topic B and checks the graph first, so
        the chat and the Board agree. No new lesson is drawn (a two-part scene is model-written: P1)."""
        try:
            grounded = ground_f.result(timeout=GROUND_WAIT_S)
        except Exception:  # noqa: BLE001
            grounded = {"skills": [], "near": []}
        others = [s for s in [*(grounded.get("skills") or []), *keyword_skills(text)] if s != board["skill"]]
        if not others:
            self.emit("tool", name="link_check", args={"a": board["skill"]}, result_summary="no second topic found")
            return f"The student asks how {board['name']} relates to something else. Ask which topic, in one sentence."
        b = others[0]
        link = _link(board["skill"], b)
        how = (" -> ".join(_name(x) for x in link["path"]) if link["path"] else
               f"{len(link['notes'])} notes cover both") if link["linked"] else "no link"
        self.emit("tool", name="link_check", args={"a": board["skill"], "b": b}, result_summary=how)
        if link["linked"]:
            return (f"The student asks how {board['name']} relates to {_name(b)}. The course graph links them: {how}. "
                    "Explain that link briefly.")
        return (f"The student asks how {board['name']} relates to {_name(b)}. The course graph has no link between "
                "them. Say so plainly in one or two sentences.")

    def _ground_pick(self, ground_f, gtext: str) -> dict:
        """ground() beside the agent; its pick lands on the Board whenever it is ready, before or after the reply."""
        try:
            grounded = ground_f.result(timeout=GROUND_WAIT_S)
        except Exception:  # noqa: BLE001
            grounded = {"skills": [], "near": []}
        self.emit("tool", name="ground", args={"text": gtext[:120]},
                  result_summary=f"{len(grounded.get('skills') or [])} skills in {grounded.get('ms', 0)} ms")
        picked = None if self.picked else early_pick(gtext, grounded)
        if picked:
            self._lesson(*picked)
        return grounded

    def _lesson(self, skill: str, why: str) -> None:
        with self._pick_lock:  # the keyword, ground() and the agent's pick can race: the first one draws
            if self.picked:
                return
            self.picked = True
        skill = resolve_skill(skill)
        board = self.conv.board
        if board and board["skill"] == skill:
            live: Lesson | None = LESSONS.get(board["session_id"])
            if live is not None and not live.done:
                self.emit("tool", name="pick_lesson", args={"skill": skill}, result_summary="already on the Board")
                return
        got = lesson_for(skill)
        if got is None:
            self.picked = False
            return
        scene, source = got
        card = hybrid_card(skill)
        if card is not None:
            scene, source = opening(card)[0], "model"
        session_id = uuid4().hex
        lesson = Lesson(scene, self.chan.student_id, source, self.conv_id)
        if card is not None:
            lesson.handoff = Handoff()
            threading.Thread(target=stream, args=(card, lesson.handoff),
                             kwargs={"cache": SCENES, "session_id": session_id},
                             daemon=True, name="board-live-hybrid").start()
        LESSONS.put(session_id, lesson)
        with self._pick_lock:  # an outline (no question, nothing taught) waits after beat 0 for Plux's reply
            if source in ("explain", "model") and not _has_check(scene) and not self.released:
                lesson.hold_at = 1
                self.held = (session_id, lesson)
        self.conv.board = {"skill": skill, "name": _name(skill), "session_id": session_id}
        self.emit("tool", name="pick_lesson", args={"skill": skill}, result_summary=f"{source} lesson, picked by {why}")
        self.emit("scene_start", session_id=session_id, skill_id=skill, title=scene.title, source=source,
                  beats=len(scene.beats))
        send_beats(self.chan, self, self.id, session_id, lesson, voice=self.req.voice)
        ahead = warm(skill, own=card is None)
        if ahead:
            self.emit("tool", name="make_ahead", args={"skill": skill}, result_summary=f"writing {', '.join(ahead)}")


def _has_check(scene: CompiledScene) -> bool:
    """Does any beat ask the student something (a graded question)? Outline lessons don't."""
    return any(c.get("command") in ("board_ask", "board_step", "board_variant")
               for b in scene.beats for c in b.payload.get("commands", []))


def _clip(text: str, n: int) -> str:
    text = re.sub(r"\s+", " ", re.sub(r"[<>\n*_`#]", " ", text)).strip()
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def _raw_first_beat(scene: CompiledScene) -> dict:
    """Beat 0 as its draft wrote it (compiled payloads carry extra fields the draft schema refuses): the hybrid's
    explain opener or the code-built explain lesson, whichever drew it."""
    from .gen import prompt
    from .gen.hybrid import explain_opener
    from .live_tools import explain_draft

    card = prompt.cards().get(scene.skill_id)
    for draft in ([explain_opener(card)] if card else []) + [explain_draft(scene.skill_id)]:
        if draft["beats"][0]["commands"][1].get("data", {}).get("component") == \
                (scene.beats[0].payload["commands"][1].get("data") or {}).get("component"):
            return draft["beats"][0]
    raise ValueError("beat 0 has no draft")


GOALS = (("what", "What is it?", "key"), ("eg", "Can you show an example?", "note"), ("use", "What is it for?", "note"))


def _say_clip(text: str, words: int = 22) -> str:
    """A spoken line within the G2 rule: at most two sentences and 24 words, no markup."""
    text = re.sub(r"\s+", " ", re.sub(r"[<>\n*_`#$\\{}]", " ", text)).strip()
    parts = re.split(r"(?<=[.!?])\s+", text)
    out = " ".join(parts[:2])
    w = out.split()
    if len(w) > words:
        out = " ".join(w[:words]).rstrip(",;:") + "."
    return out


def teach_scene(scene: CompiledScene, reply: str) -> CompiledScene | None:
    """Demo (6 Dec): an outline lesson made whole from Plux's reply (grounded in the class notes). Plux asks and answers
    three goals himself, each in the bubble (the question, then its answer) and written on the Board: what it is, an
    example, what it is for. No say-back prompt; practice follows on the Board. Compiled through the same lints; None
    when the reply is empty or anything fails (the outline plays on)."""
    from .gen.compile import compile_draft

    sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+", lev.shown(reply) if reply else "") if x.strip()]
    canned = ("I'll have that in a moment", "I couldn't answer that", "Here it is on the Board", "I can’t reach")
    if not sentences or not scene.beats or any(sentences[0].startswith(c) for c in canned):
        return None
    n = len(sentences)
    cuts = [0, max(1, round(n / 3)), max(1, round(2 * n / 3)), n] if n >= 3 else [0, 1, min(2, n), n]
    parts = [" ".join(sentences[cuts[i]:cuts[i + 1]]) for i in range(3)]
    parts = [p or parts[0] for p in parts]
    blocks = [{"type": "label", "id": "head", "text": _clip(scene.title, 40), "variant": "title"}]
    beats = [_raw_first_beat(scene)]
    names = ("build", "rule", "say_back")
    for k, ((bid, question, tone), part) in enumerate(zip(GOALS, parts, strict=True)):
        blocks = blocks + [{"type": "callout", "id": bid, "title": question[:24], "text": _clip(part, 120), "tone": tone}]
        cmds = [{"command": "board_clear", "region": "all"}] if k == 0 else []
        cmds += [{"command": "board_draw", "id": f"teach{k}", "slot": "main",
                  "data": {"component": "compose", "template": "stack", "blocks": list(blocks)}},
                 {"command": "board_say", "text": question},
                 {"command": "board_say", "text": _say_clip(part)}]
        if k:
            cmds.insert(0, {"command": "board_clear", "region": "all"})
        beats.append({"name": names[k], "commands": cmds})
    draft = {"v": 1, "skill_id": scene.skill_id, "title": _clip(scene.title, 60), "beats": beats}
    try:
        return compile_draft(draft, mode="explain")
    except Exception:  # noqa: BLE001 - the outline plays on
        log.warning("teach scene for %s did not compile", scene.skill_id, exc_info=True)
        return None


def send_beats(chan: Channel, turn: Turn | None, turn_id: str, session_id: str, lesson: Lesson, voice: bool) -> None:
    """From the cursor: each beat, and its board_say lines as say events; stop after a beat that asks (it waits for the
    answer) or at the end. Every say line obeys the rule; a long board_say splits and its focus follows the split."""
    emit = turn.emit if turn else (lambda kind, **d: chan.emit(turn_id, kind, **d))
    while not lesson.done:
        if lesson.hold_at is not None and lesson.cursor >= lesson.hold_at:
            return  # Turn._release sends the rest once the reply is in
        if lesson.cursor == 1 and lesson.handoff is not None:  # the hold after beat 0
            join_model(lesson)
        index = lesson.cursor
        beat = lesson.scene.beats[index]
        commands, says = [], []
        for cmd in beat.payload["commands"]:
            cmd = dict(cmd)
            if cmd.get("command") == "board_say":
                parts = lev.board_say_lines(cmd["text"], cmd.get("focus") or [])
                says.append((cmd, parts))
            commands.append(cmd)
        lines = []
        for cmd, parts in says:  # seqs are assigned now, so the beat names them before the say events arrive
            seqs = []
            for text, focus in parts:
                seqs.append(next_seq())
                lines.append((seqs[-1], text, focus))
            cmd["say_seq"] = seqs
        emit("beat", session_id=session_id, index=index, beats=len(lesson.scene.beats),  # a swapped-in model lesson may change it
             beat={"name": beat.payload["name"], "commands": commands})
        for seq, text, focus in lines:
            _say_with_seq(chan, turn, turn_id, lesson.conversation_id, seq, text, focus, voice)
        if beat.check is not None:
            return
        lesson.cursor += 1
    if not lesson.wrapped:  # every lesson ends on a spoken line, never a silent cut to the end card
        lesson.wrapped = True
        _say_with_seq(chan, turn, turn_id, lesson.conversation_id, next_seq(), wrap_line(lesson), [], voice)


def _rule_of(scene: CompiledScene) -> str | None:
    for beat in scene.beats:
        for cmd in beat.payload["commands"]:
            if cmd.get("command") == "board_write" and cmd.get("style") == "rule" and cmd.get("content"):
                return str(cmd["content"]).strip().rstrip(".")
    return None


def wrap_line(lesson: Lesson) -> str:
    """The lesson's last spoken line: the rule it taught and how the student did, in at most 2 sentences."""
    rule = _rule_of(lesson.scene)
    head = f"So, the rule: {rule}." if rule and len(rule.split()) <= 12 else f"That's {lesson.scene.title.rstrip('.')} done."
    got, total = sum(a["correct"] for a in lesson.answers), len(lesson.answers)
    if not total:
        tail = "Say it back to me in one line when you're ready."
    elif got == total:
        tail = f"You got all {total} right."
    else:
        tail = f"You got {got} of {total}; the next round starts where you slipped."
    line = f"{head} {tail}"
    try:
        lev.check_line(line)
        return line
    except ValueError:  # a rule or title with code or markup in it: the plain close
        return f"That's this lesson done. {tail}"


_YES = ("Yes, {label}.", "Right, it's {label}.", "That's it: {label}.")
_NO = ("Not quite. It's {label}.", "Close, but it's {label}. Look at the Board.", "It's {label}. Let's see why.")


def join_model(lesson: Lesson) -> bool:
    """The hold after beat 0 of a hybrid lesson: the model's scene replaces the code lesson only if it is whole by now
    (its beat 0 is the code's own). Else the code lesson plays to its end; the student never waits on the model."""
    scene = lesson.handoff.take() if lesson.handoff is not None else None
    lesson.handoff = None
    if scene is not None:
        lesson.scene = scene
    return scene is not None


def _say_with_seq(chan: Channel, turn: Turn | None, turn_id: str, conv_id: str | None, seq: int, text: str,
                  focus: list[dict], voice: bool) -> None:
    lev.check_line(text)
    line = Line(seq, turn_id, chan.student_id, conv_id, text)
    LINES.put(seq, line)
    data: dict = {"seq": seq, "text": text, "focus": focus}
    if chan.refs and (ref := _store_ref(turn_id, line, chan.student_id)):
        data["ref"] = ref
    if turn is not None and turn.superseded:
        return
    (turn.emit if turn else (lambda kind, **d: chan.emit(turn_id, kind, **d)))("say", **data)
    if voice and chan.audio is not None:
        chan.audio.put(turn, line)


# -- answers --------------------------------------------------------------------------------------------------------

def answer(chan: Channel, session_id: str, beat: int, response: Any, voice: bool) -> None:
    """Grade on the server, say one feedback line, then send the next beats. Events carry a fresh turn_id (a...)."""
    turn_id = "a" + uuid4().hex[:11]
    lesson: Lesson | None = LESSONS.get(session_id)
    if lesson is None or lesson.student_id != chan.student_id:
        chan.emit(turn_id, "error", code="no_session", message="This lesson has expired. Ask again to draw it fresh.")
        return
    if beat != lesson.cursor or lesson.done or lesson.scene.beats[beat].check is None:
        chan.emit(turn_id, "error", code="stale_beat", message="That question has already moved on.")
        return
    check = lesson.scene.beats[beat].check
    text = response if isinstance(response, str) else json.dumps(response) if response is not None else ""
    correct = check.grade(str(text)[:64])
    ex = check.exercise
    right = ex.value if isinstance(ex.value, str) else str(ex.value)
    if ex.choices:  # the option id the student should have picked, so the Board can mark it
        right = next((f"option-{i}" for i, c in enumerate(ex.choices) if c == ex.value), right)
    label = ex.value if isinstance(ex.value, str) else (str(ex.value) if ex.value.denominator == 1
                                                        else f"{float(ex.value):.3g}")
    name = lesson.scene.beats[beat].payload["name"]
    lesson.answers.append({"beat": name, "correct": correct})
    joined = beat == 0 and lesson.handoff is not None and join_model(lesson)
    lesson.cursor += 1  # a right first answer still gets the lesson: no silent test-out to the end card
    feedback = (_YES if correct else _NO)[beat % 3].format(label=label)
    seq = next_seq()
    chan.emit(turn_id, "graded", session_id=session_id, beat=beat, correct=correct, answer=right,
              answer_label=label, feedback_say_seq=seq, done=lesson.done)
    _say_with_seq(chan, None, turn_id, lesson.conversation_id, seq, feedback, [], voice)
    send_beats(chan, None, turn_id, session_id, lesson, voice)


# -- routes ---------------------------------------------------------------------------------------------------------

def _known(student_id: str) -> bool:
    try:
        from prototype.api.engine import world

        return student_id in world().student_ids
    except Exception:  # noqa: BLE001
        return False


class SseTurn(TurnReq):
    student_id: str = Field(min_length=1, max_length=64)


class SseAnswer(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    session_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    beat: int = Field(ge=0, le=16)
    response: Any = None


class SseSay(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=1200)


OPEN: dict[str, Channel] = {}  # the student's open Board socket (the latest), for practice lines read aloud


def speakable(text: str) -> str:
    """Bank text as words to say: TeX and markdown dropped to plain words."""
    t = re.sub(r"\\(frac|dfrac)\{([^{}]*)\}\{([^{}]*)\}", r"\2 over \3", text)
    t = re.sub(r"\\(times|cdot)", " times ", t)
    t = re.sub(r"\\[a-zA-Z]+", " ", t)
    t = re.sub(r"[$\\{}^_*`#<>|~\[\]]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


class SseInterrupt(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    seq: int = Field(ge=1)
    spoken_upto_ms: int = Field(ge=0, le=600_000)


def _sse(item: dict, n: int) -> str:
    return f"id: {n}\nevent: {item['type']}\ndata: {json.dumps(item, ensure_ascii=False, default=str)}\n\n"


def mount_live(app: FastAPI, *, proposer: Proposer | None = None) -> None:
    del proposer  # model lessons are made ahead by lane D's generator (warm); the turn never proposes one

    def warm_up() -> None:  # the first turn shouldn't pay for loading the lessons and ground()'s indexes
        try:
            from prototype.api import db

            # mount_live runs at import, before the lifespan's migration and seed load; wait for them (db.READY)
            if not db.READY.wait(timeout=900):
                log.warning("board live warm-up skipped: the database was not ready in 15 minutes")
                return
            stock_scenes()
            if os.environ.get("BOARD_LIVE_WARM_UP", "1") not in ("0", "off", "false"):
                from prototype.api.config import DEMO_STUDENTS

                GROUND(DEMO_STUDENTS[0], "warm up")
        except Exception:  # noqa: BLE001
            log.warning("board live warm-up failed", exc_info=True)

    threading.Thread(target=warm_up, daemon=True, name="board-live-warm-up").start()
    router = APIRouter(prefix="/api/board", tags=["board-live"])

    @router.get("/students")
    def students() -> list[dict]:
        return _students()

    @router.websocket("/live")
    async def live(ws: WebSocket, student_id: str = "") -> None:
        await ws.accept()
        if not await asyncio.to_thread(_known, student_id):
            await ws.send_json({"type": "error", "turn_id": None, "code": "unknown_student",
                                "message": "Pick a student from /api/board/students."})
            await ws.close(code=4404)
            return
        loop = asyncio.get_running_loop()
        out: asyncio.Queue = asyncio.Queue()

        def send(item: Any) -> None:
            loop.call_soon_threadsafe(out.put_nowait, item)

        chan = await asyncio.to_thread(Channel, student_id, send, True)
        OPEN[student_id] = chan

        async def sender() -> None:
            while True:
                item = await out.get()
                if item is None:
                    return
                if isinstance(item, bytes | bytearray):
                    await ws.send_bytes(bytes(item))
                else:
                    await ws.send_json(item)

        task = asyncio.create_task(sender())
        chan.emit(None, "speech", up=chan.speech)
        try:
            while True:
                try:
                    msg = await ws.receive_json()
                except (ValueError, KeyError):
                    chan.emit(None, "error", code="bad_message", message="Messages are JSON.")
                    continue
                kind = msg.get("type") if isinstance(msg, dict) else None
                if kind == "ping":
                    chan.emit(None, "pong")
                elif kind == "turn":
                    clock = lev.Clock()
                    try:
                        keys = ("text", "conversation_id", "voice", "mode", "aside", "skill_id")
                        req = TurnReq.model_validate({k: msg[k] for k in keys if msg.get(k) is not None})
                    except Exception:  # noqa: BLE001
                        chan.emit(None, "error", code="bad_turn", message="A turn needs text.")
                        continue
                    if chan.current is not None:  # a new turn talks over the last one
                        chan.current.superseded = True
                        if chan.audio:
                            chan.audio.cancel()
                    turn = chan.current = Turn(chan, req, clock)
                    threading.Thread(target=turn.run, daemon=True, name="board-live-turn").start()
                elif kind == "answer":
                    try:
                        beat = int(msg.get("beat"))
                        session_id = str(msg.get("session_id") or "")
                    except (TypeError, ValueError):
                        chan.emit(None, "error", code="bad_answer", message="An answer needs a session and a beat.")
                        continue
                    voice = bool(chan.current.req.voice) if chan.current else False
                    await asyncio.to_thread(answer, chan, session_id, beat, msg.get("response"), voice)
                elif kind == "interrupt":
                    try:
                        seq = int(msg.get("seq")) if msg.get("seq") is not None else None
                        upto = int(msg.get("spoken_upto_ms") or 0)
                    except (TypeError, ValueError):
                        seq, upto = None, 0
                    got = await asyncio.to_thread(chan.interrupt, seq, upto)
                    chan.emit(chan.current.id if chan.current else None, "interrupted",
                              seq=seq, stored=got["stored"], dropped=got["dropped"])
                else:
                    chan.emit(None, "error", code="unknown_type", message="turn, answer, interrupt or ping.")
        except WebSocketDisconnect:
            pass
        finally:
            if OPEN.get(student_id) is chan:
                OPEN.pop(student_id, None)
            chan.close()
            if chan.current:
                chan.current.superseded = True
            send(None)
            task.cancel()

    @router.post("/live/turn")
    def live_turn(body: SseTurn) -> StreamingResponse:
        if not _known(body.student_id):
            raise HTTPException(404, "unknown student")
        q: queue.Queue = queue.Queue()

        def send(item: Any) -> None:
            if isinstance(item, dict):  # no binary frames over SSE: say events carry a ref for /speech/tts
                q.put(item)

        chan = Channel(body.student_id, send, audio=False)
        chan.emit(None, "speech", up=speech_up())
        turn = Turn(chan, TurnReq(**body.model_dump(exclude={"student_id"})))
        threading.Thread(target=turn.run, daemon=True).start()

        def events():
            n = 0
            while True:
                item = q.get()
                n += 1
                yield _sse(item, n)
                if item["type"] == "turn_end" and item["turn_id"] == turn.id:
                    return

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"cache-control": "no-cache", "x-accel-buffering": "no"})

    @router.post("/live/answer")
    def live_answer(body: SseAnswer) -> dict:
        if not _known(body.student_id):
            raise HTTPException(404, "unknown student")
        got: list[dict] = []
        chan = Channel(body.student_id, lambda item: got.append(item) if isinstance(item, dict) else None, audio=False)
        answer(chan, body.session_id, body.beat, body.response, voice=False)
        return {"events": got}

    @router.post("/live/say")
    def live_say(body: SseSay) -> dict:
        """Board practice: Plux reads a question or its feedback aloud over the student's open socket (server voice)."""
        chan = OPEN.get(body.student_id)
        if chan is None:
            return {"spoken": 0}
        spoken = 0
        for line in lev.say_lines(speakable(body.text)):
            try:
                chan.say(None, "practice", None, line, voice=True)
                spoken += 1
            except ValueError:
                continue
        return {"spoken": spoken}

    @router.post("/live/interrupt")
    def live_interrupt(body: SseInterrupt) -> dict:
        return store_interrupt(body.student_id, body.seq, body.spoken_upto_ms)

    app.include_router(router)
