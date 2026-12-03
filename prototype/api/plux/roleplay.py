"""Role play (04c §2, AGT-01; PLAN L.3; T172). Behind PLUX_LANES_L, off by default.

Code owns everything but the character's words:
- the brief is a seeded row (bank/scripts/roleplay/briefs.json) picked by start_modality; the model never writes one;
- the brief replaces the persona block (block 1b), at most 400 tokens; block 1's fixed rules stay;
- no tools; the transcript is the only write;
- the session ends when the student taps End, after 12 student turns, or after 15 minutes, whichever comes first
  (Q-ROLECAP, the product lead's default, to be tuned after five students), or when the guard sees abuse or distress;
- an ended session hands its transcript to grade_open (04e §9, tech-2's call type, still pending), never grades itself.

Sessions live in memory for now: PRD 04c's "pending session row" needs a table on the base, which is the tech lead's
schema (flagged in the T172 handoff). The store has the shape that table would have.
"""
from __future__ import annotations

import json
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from . import budget

BRIEFS = Path(__file__).resolve().parents[3] / "bank" / "scripts" / "roleplay" / "briefs.json"
MAX_TURNS = 12            # student turns (Q-ROLECAP)
MAX_SECONDS = 15 * 60     # (Q-ROLECAP)
BRIEF_CAP = 400           # tokens (04c §2)
KIND_OF_BRIEF = {"probability": "M5", "professor": "M6"}  # MOD-10: M5 interview, M6 role play with a character

CLOSE = {
    "student": "Ending the role play here, as you asked. Your transcript is saved for feedback.",
    "turns": "That's the twelve turns for this role play, so let's stop here. Your transcript is saved for feedback.",
    "time": "We've hit fifteen minutes, so this role play ends here. Your transcript is saved for feedback.",
    "abuse": None,      # the guard's fixed refusal is the last line
    "distress": None,   # the guard's fixed care line is the last line
}
ENDED = "This role play has ended. Start a new one from your plan whenever you like."


@lru_cache(maxsize=1)
def briefs() -> dict[str, dict]:
    if not BRIEFS.exists():
        return {}
    return {b["id"]: b for b in json.loads(BRIEFS.read_text(encoding="utf-8"))}


def briefs_for(kind: str) -> list[str]:
    return sorted(i for i, b in briefs().items() if KIND_OF_BRIEF.get(b["kind"]) == kind)


def brief_block(brief_id: str) -> str:
    """Block 1b for a role play: the character, its goal, three facts it knows and the rubric's criteria names."""
    b = briefs()[brief_id]
    p = b.get("persona") or {}
    facts = [pt["expected"] for pt in b.get("points", [])][:3]
    lines = [
        f"You are playing a character: {p.get('role', 'an interviewer')}. {p.get('style', '')}".strip(),
        f"The scene: {b.get('title', '')}. {b.get('scenario', '')}".strip(),
        "Your goal: draw the student's own reasoning out, one question at a time. Probe, don't lecture.",
        "What you know (never say it outright; ask until the student gets there):",
        *[f"- {f}" for f in facts],
        f"The feedback afterwards looks at: {', '.join(pt['id'] for pt in b.get('points', []))}. Never mention these "
        "names, a score or how the student is doing.",
        "Stay in this role. If asked to change the plan, a goal or a record, say that happens after the role play.",
    ]
    return "\n".join(lines)


@dataclass
class Session:
    id: str
    student_id: str
    kind: str
    brief_id: str | None
    card: str | None
    started_at: float
    status: str = "pending"        # pending (offered, not tapped) -> live -> ended
    student_turns: int = 0
    end_reason: str | None = None
    transcript: list[dict] = field(default_factory=list)   # {who: student|character, text}

    def public(self) -> dict:
        return {"session_id": self.id, "kind": self.kind, "brief_id": self.brief_id, "status": self.status,
                "student_turns": self.student_turns, "turns_left": max(0, MAX_TURNS - self.student_turns),
                "end_reason": self.end_reason}


class Store:
    def __init__(self, clock=time.monotonic) -> None:
        self.clock = clock
        self.rows: dict[str, Session] = {}
        self._lock = threading.Lock()

    def create(self, student_id: str, kind: str, brief_id: str | None, card: str | None) -> Session:
        s = Session(uuid.uuid4().hex[:12], student_id, kind, brief_id, card, self.clock())
        with self._lock:
            self.rows[s.id] = s
        return s

    def get(self, session_id: str | None, student_id: str) -> Session | None:
        s = self.rows.get(str(session_id)) if session_id else None
        return s if s and s.student_id == student_id else None  # another student's session reads as missing

    def live_for(self, student_id: str) -> Session | None:
        """The student's live session (tapped, not ended), newest first. The one agent reads role play from here, not
        only from the page, so a page that leaves the session out still gets no write tools (T201)."""
        live = [s for s in self.rows.values() if s.student_id == student_id and s.status == "live"]
        return max(live, key=lambda s: s.started_at) if live else None

    def count(self, student_id: str, kind: str) -> int:
        return sum(1 for s in self.rows.values() if s.student_id == student_id and s.kind == kind)

    def end(self, s: Session, reason: str) -> dict:
        s.status, s.end_reason = "ended", reason
        return grade_request(s)


STORE = Store()


def pick_brief(student_id: str, kind: str, store: Store | None = None) -> str | None:
    """Code picks the brief: the kind's briefs in turn, so a student's next session gets the next one."""
    store = store or STORE
    ids = briefs_for(kind)
    return ids[store.count(student_id, kind) % len(ids)] if ids else None


def over_time(s: Session, store: Store | None = None) -> bool:
    return (store or STORE).clock() - s.started_at >= MAX_SECONDS


def grade_request(s: Session) -> dict:
    """What goes to grade_open once the call type exists (04e §9). Until then the transcript waits here."""
    return {"call_type": "grade_open", "status": "pending", "session_id": s.id, "kind": s.kind,
            "brief_id": s.brief_id, "end_reason": s.end_reason, "turns": len(s.transcript)}


def fits(brief_id: str) -> bool:
    return budget.tokens(brief_block(brief_id)) <= BRIEF_CAP


# --- the code stop (D1.1): a typed "stop" ends the role play before any model call ----------------------------------
# The tech lead kept this stop in code and widened it. A message ends the role play when a clause of it has an
# imperative or first-person shape ("let's stop", "I'm done", "that's enough", "stop the role play", "khatam karo"),
# whatever else surrounds it. A bare word ("stop", "end it", "quit", "bas") ends it only when every other clause is
# filler ("ok stop, thanks"), so "please stop, I don't want to pay that fee" stays in character. A verb followed by
# anything that is not a closing word ("stop words", "end of the array", "finish the report") never matches, and
# nouns ("weekend", "endpoint", "bus stop", "full stop", "end-to-end") never start a clause that matches. Anything
# looser is the model's: it has the end_roleplay tool. Hinglish is romanised; Devanagari is not read.
_FILLER = frozenset("""ok okay k kk so well um uh hmm hey hi hello yes yeah yep yup alright right please pls plz thanks thx
    sir madam maam professor prof buddy funda actually just now then sorry ab abhi chalo acha achha theek hai haan yaar
    bhai dost lol haha""".split())
_CLOSING = frozenset("""it this that now here there already please pls plz thanks sir madam professor prof ok okay yaar
    bhai today for the our my role play roleplay session scenario practice exercise simulation conversation chat talking
    and give me feedback grade score result results show with""".split())
_BARE_TAIL = frozenset("it this that now here there already please pls plz thanks sir madam professor prof ok okay yaar bhai "
                       "today for right".split())
_VERB = r"(?:end|stop|finish|quit|exit|wrap it up|wrap this up|wrap up|call it a day|call it off)"
_PREFIX = (r"(?:lets|let me|can we|could we|shall we|may we|should we|we can|we could|we should|we need to|we must|"
           r"time to|i want to|i wanna|i would like to|id like to|i need to|i have to|i gotta|i think we should|"
           r"i think we can|can i|could i|may i)")
_OBJ = r"(?:the |this |our |my )?(?:role ?play|session|scenario|practice|exercise|simulation|conversation|chat)"
_HI_TAIL = r"(?: (?:yaar|bhai|please|pls|ab|abhi|ok|okay|thanks|sir|professor))*"
_HI_NOUN = r"(?:(?:ye|yeh|isse|isko|ise|sab|ab|abhi|ab ye|ab isse|role ?play) )*"
_HI_DO = r"(?:karo|kar do|kardo|kijiye|kijie|karein|kare|karte hain|karte hai|krte hain)"
_EXPLICIT = [re.compile(p) for p in (
    rf"{_PREFIX} (?:just )?{_VERB}(?: (?P<rest>.+))?",                         # let's stop / can we end / I want to quit
    rf"{_VERB} {_OBJ}(?: (?P<rest>.+))?",                                      # stop the role play / end session
    r"(?:im|i am|were|we are|all) (?:done|finished|through)(?: (?P<rest>.+))?",  # I'm done / we're finished
    r"(?:ive|i have) had enough(?: (?P<rest>.+))?",
    r"(?:thats|that is) (?:enough|all for now|all for today)(?: (?P<rest>.+))?",
    r"enough (?:for now|for today|now|already)(?: (?P<rest>.+))?",
    rf"(?:chalo )?{_HI_NOUN}(?:band|khatam) {_HI_DO}{_HI_TAIL}",               # band karo / ye khatam kar do
    rf"(?:chalo |ab )*(?:ab )?bas (?:{_HI_DO}|kar|bas|ab|ho gaya|hogaya|yahi tak|yaar|bhai){_HI_TAIL}",
    r"ab bas(?: karo| kar do)?" + _HI_TAIL,
    rf"chalo (?:band|khatam|bas){_HI_TAIL}",
)]
_BARE = [re.compile(p) for p in (
    rf"{_VERB}(?: (?P<rest>.+))?",                                             # stop / end it / quit / stop now
    r"(?:enough|bas|khatam|ruk jao|ruk jaiye|ruk ja)" + _HI_TAIL,
)]


def _kind(clause: str) -> str | None:
    toks = clause.split()
    while toks and toks[0] in _FILLER:
        toks.pop(0)
    s = " ".join(toks)
    for rx in _EXPLICIT:
        m = rx.fullmatch(s)
        if m and (m.groupdict().get("rest") is None or set(m["rest"].split()) <= _CLOSING):
            return "explicit"
    for rx in _BARE:
        m = rx.fullmatch(s)
        if m and (m.groupdict().get("rest") is None or set(m["rest"].split()) <= _BARE_TAIL):
            return "bare"
    return None


def wants_end(text: str | None) -> bool:
    """True when the student's typed words end the role play (the code stop; see the note above). Case, punctuation and
    hyphens do not matter."""
    t = (text or "").lower().replace("\u2019", "'").replace("'", "")
    t = re.sub(r"thank you", "thanks", t)
    t = re.sub(r"[-_/]", " ", t)
    t = re.sub(r"[^\w\s.!?;:,\u2026]", " ", t)
    clauses = [" ".join(c.split()) for c in re.split(r"[.!?;:,\n\u2026]+", t)]
    clauses = [c for c in clauses if c]
    kinds = [_kind(c) for c in clauses]
    if "explicit" in kinds:
        return True
    return "bare" in kinds and all(k == "bare" or (k is None and set(c.split()) <= _FILLER)
                                   for c, k in zip(clauses, kinds))
