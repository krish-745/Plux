"""Part 9: the Professor as a copilot that moves the screen (decisions PC-20, PC-21).

Each screen declares the view-only moves it allows while mounted; the dock sends that list (`available`) with every
turn. This module checks the list (client input, untrusted) and, for a plain request to move ("show me my plan
history", "give me a hint"), picks the move in code. No model call decides a move or its level: the level of each
action type is a constant in the browser (web/lib/copilot/levels.ts), and the server only says whether this turn
may auto-run anything at all (`auto_ok`).
"""

from __future__ import annotations

import re

# The moves a screen may declare, and the shape of each argument value. Anything else is dropped.
TABS = ("week", "semester", "history")
_TARGET = re.compile(r"^(today|plan|practise|mock|you)(\.[\w\-]{1,40}){1,2}$")
_PASSAGE = re.compile(r"^N[1-4]$")
ARGS = {
    "focus": {"target": _TARGET},
    "open_tab": {"tab": re.compile(rf"^({'|'.join(TABS)})$")},
    "open_source": {"passage": _PASSAGE},
    "show_hint": {},
}
# §9.3: the Mock screen exposes focus only. No move between mock questions, nothing revealed during a mock.
SCREEN_TYPES = {"mock": {"focus"}}
MAX_TYPES = 8
OFFER = "Tap the button below to open it."  # an aside never moves the screen by itself
MAX_VALUES = 24


def validate_available(raw, screen: str | None) -> list[dict]:
    """Keep known types with known argument names, and only argument values of the right shape."""
    if not isinstance(raw, list):
        return []
    allowed_types = SCREEN_TYPES.get(screen or "", set(ARGS))
    out: list[dict] = []
    seen: set[str] = set()
    for a in raw[:MAX_TYPES]:
        if not isinstance(a, dict):
            continue
        typ = a.get("type")
        if typ not in ARGS or typ not in allowed_types or typ in seen:
            continue
        args: dict[str, list[str]] = {}
        raw_args = a.get("args") if isinstance(a.get("args"), dict) else {}
        for name, pat in ARGS[typ].items():
            vals = raw_args.get(name)
            if not isinstance(vals, list):
                continue
            ok = [v for v in vals[:MAX_VALUES] if isinstance(v, str) and pat.match(v)]
            if ok:
                args[name] = list(dict.fromkeys(ok))
        if ARGS[typ] and not args:  # a move that needs a value but has none it may take
            continue
        seen.add(typ)
        out.append({"type": typ, "args": args})
    return out


def find(available: list[dict], typ: str) -> dict | None:
    return next((a for a in available or [] if a["type"] == typ), None)


def allows(available: list[dict], typ: str, name: str | None = None, value: str | None = None) -> bool:
    a = find(available, typ)
    if a is None:
        return False
    if name is None:
        return True
    return value in a["args"].get(name, [])


def for_model(available: list[dict]) -> dict:
    """What V carries: each move and its values, short."""
    return {a["type"]: (next(iter(a["args"].values()))[:8] if a["args"] else True) for a in available or []}


# ---------------- a plain request to move, resolved in code ----------------

NAVIGATE = re.compile(
    r"^\s*(please\s+|can you\s+|could you\s+)?("
    r"(open(ed)?( up)?|show( me)?|go( back)? to|take me to|scroll to|jump to|bring up|switch to|highlight|point to)\b"
    r"|(give me|i need|i want|get me)( a| another| one more)? hint\b|(a|another|one more) hint\b|hint please\b"
    r"|where (is|does) (this|it|that) (from|come from)\b|what'?s the source\b"
    r")", re.I)
# Speech and quick typing put a yes-word first ("Yeah, open the plan"): dropped before NAVIGATE (2026-11-30).
LEAD = re.compile(r"^\s*((yes|yeah|yep|yup|ok|okay|haan|han|sure|so|please|alright|right|well|hey|um+|uh+)\b[\s,.!]*)+",
                  re.I)
# "close it", "close the page", "go back": back to the page before the Professor's move (the browser keeps it).
# The whole utterance only, so "close my eyes and think" is not a move.
CLOSE = re.compile(r"^(close|shut)( (it|this|that|(the |this )?(page|tab|screen|view)))?( please| now)?\s*[.!]*\s*$"
                   r"|^go back( please| now)?\s*[.!]*\s*$", re.I)
# Words that make a request a question about the plan, not a move: those go on to the other rules.
_NOT_A_MOVE = re.compile(r"\b(why|explain|drop|reject|switch (my )?goal|change (my )?goal|approve|undo|put back|"
                         r"hours?|answer|solution)\b", re.I)
_NUM = r"(\d{1,3})"


def _go(target: str, label: str, say: str) -> dict:
    return {"action": {"type": "open", "label": label, "target": target}, "say": say}


def _move(typ: str, label: str, say: str, **payload) -> dict:
    return {"action": {"type": typ, "label": label, "payload": payload}, "say": say}


def resolve(text: str, pg: dict) -> dict | None:
    """The move a request names, as {action, say}, or None when it is not a plain move this screen allows.
    Only view-only moves come out of here; anything that changes the plan is left to the other rules."""
    t = LEAD.sub("", (text or "").strip())
    screen = pg.get("screen")
    av = pg.get("available") or []
    if CLOSE.match(t) and screen != "mock":  # §9.3: nothing moves off a running mock
        return _move("close", "Go back", "Okay, back to where you were.")
    if not NAVIGATE.search(t) or _NOT_A_MOVE.search(t):
        return None
    low = t.lower()

    if screen == "mock":  # focus only; no move off or across a running mock
        if re.search(r"\b(timer|time)\b", low) and allows(av, "focus", "target", "mock.timer"):
            return _move("focus", "Show the timer", "Here's your timer.", target="mock.timer")
        if re.search(r"\bquestion\b", low) and not re.search(r"\b(next|previous|last|other)\b", low) \
                and allows(av, "focus", "target", "mock.question"):
            return _move("focus", "Show the question", "Here's the question you're on.", target="mock.question")
        return None

    if "hint" in low:
        if screen == "practise" and allows(av, "show_hint"):
            return _move("show_hint", "Show a hint", "Here's the next hint.")
        return None
    if re.search(r"where (is|does) (this|it|that)|source", low):
        if screen == "practise" and allows(av, "focus", "target", "practise.sources"):
            return _move("focus", "Show where it's from", "This is where the question comes from.",
                         target="practise.sources")
        return None

    m = re.search(rf"\b(change|version|v)\s*{_NUM}\b", low)
    if m and screen == "plan" and allows(av, "focus", "target", f"plan.change.{m.group(2)}"):
        return _move("focus", f"Show change {m.group(2)}", f"Here's change {m.group(2)}.",
                     target=f"plan.change.{m.group(2)}")
    m = re.search(rf"\bsemester\s*{_NUM}\b", low)
    if m and screen == "plan" and allows(av, "focus", "target", f"plan.semester.{m.group(1)}"):
        return _move("focus", f"Show semester {m.group(1)}", f"Here's semester {m.group(1)}.",
                     target=f"plan.semester.{m.group(1)}")

    for tab, words, label, say in (
        ("history", r"\b(history|changes|change log)\b", "See plan history", "Here's your plan history."),
        ("semester", r"\bsemesters?\b", "See your semesters", "Here are your semesters."),
        ("week", r"\b(this week|my week|week'?s plan|week plan)\b", "See this week", "Here's this week."),
    ):
        if re.search(words, low):
            if screen == "plan" and allows(av, "open_tab", "tab", tab):
                return _move("open_tab", label, say, tab=tab)
            return _go(f"plan?tab={tab}", label, say)

    if re.search(r"\b(next step|today|home)\b", low):
        if screen == "today" and allows(av, "focus", "target", "today.next"):
            return _move("focus", "Show my next step", "Here's your next step.", target="today.next")
        return _go("today", "Show my next step", "Here's your next step.")
    if re.search(r"\b(memor(y|ies)|what you (know|remember) about me)\b", low):
        if screen == "you" and allows(av, "focus", "target", "you.memory"):
            return _move("focus", "Show my memories", "Here's what I remember about you.", target="you.memory")
        return _go("you", "Open What you know", "Here's what I remember about you, on What you know.")
    if re.search(r"\b(you page|my progress|what (i|you) know)\b", low) or re.fullmatch(r".*\bopen you\b.*", low):
        return _go("you", "Open What you know", "Here's what you know so far.")
    if re.search(r"\bplan\b", low):  # "open plan", "opened up plan tab", "my plan"
        return _go("plan", "Open my plan", "Here's your plan.")
    return None
