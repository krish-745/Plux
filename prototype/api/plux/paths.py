"""Pick a path (ARCHITECTURE §4.1): six code rules in order, first match wins. No model call, ever.

Since G-1 (DECISIONS §6, 2 Dec) the paths are the agent's use cases, not routes: a tap (A) stays a code action, and
every other typed message goes to the one agent. The label picks what extra context that turn gets (B: the engine's
answer, C: `ground()` passages, E: the aside thread and its resume beat), and it names the eval track. Decided with
tech-3 on 3 Dec as "label, don't route"; flagged to the tech lead with the T150 receipt.

    A  tap or button, or a typed yes/no while a change card is open   (code action, 0 model calls)
    B  fixed question: what's next, why is this here, my plan, what changed
    C  learn: explain or teach a topic the graph knows
    D  change or unclear: anything else (the agent works out the meaning)
    E  aside or small talk: /btw, the aside button, a practice question on screen, hi or thanks
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from .kgdata import graph, norm

YES_NO = re.compile(r"^\s*(yes|yeah|yep|yup|ok(ay)?|sure|do it|go ahead|haan|ha|han|theek hai|no|nope|nah|"
                    r"not now|cancel|nahi|mat karo)\s*[.!]*\s*$", re.I)
FIXED = re.compile(
    r"\bwhat('?s| is| should i (do|study)| do i (do|study)| now)\b.{0,12}\bnext\b|\bwhat now\b|\bab kya kar|"
    r"\bwhy is (this|it|that)\b.{0,20}\b(here|in my plan|on my plan|next)\b|\bwhy (am i|do i have to) (doing|do|study)"
    r"|\b(show|open|see)\b.{0,10}\bmy plan\b|\bwhat('?s| is)\b.{0,10}\bmy plan\b|\bmy plan (for )?(this|today|the) "
    r"\b|\b(plan|schedule) (kya hai|batao)|\bka plan\b|\bwhat('?s| has| have)?\b.{0,6}\bchanged?\b|"
    r"\bwhy did (my )?(plan|it) change|\bwhy is this (topic|card|skill)\b|\b(did|have) you change\b.{0,10}\bplan|"
    r"\bplan alag|\bmy schedule\b|\b(this|my) week\b|\bwhat can i do\b", re.I)
CHANGE_ASK = re.compile(r"\b(change|move|swap|drop|add|remove|skip|replace|switch|make)\b.{0,20}\b(my )?(plan|goal|"
                        r"week|card|course|topic|hours)\b|\bi (want|wanna|need) to (change|switch|move|drop)\b", re.I)
SMALL_TALK = re.compile(r"^\s*(hi|hii+|hello|hey|heya|yo|namaste|good (morning|evening|night)|thanks?( you)?|"
                        r"thank u|thx|ty|shukriya|dhanyavaad|cool,? thanks|ok,? thanks|bye)\b[\s!.,]*"
                        r"(plux|prof(essor)?|so much|a lot)?[\s!.]*$", re.I)
TEACH = re.compile(r"\b(explain|teach|what (is|are)|what'?s|how (does|do|is)|define|meaning of|tell me about|"
                   r"help me understand|samjha|samjhao|kya hota hai|kya hai)\b", re.I)
SHORT_OK = 4  # a one-word topic name shorter than this is too common to count (04c §6 stop-list idea)
HEAD_OK = 5   # a one-word topic may also match the first word of a longer name ("cache" -> "cache lines")
# Words that are skill names somewhere in the graph but mean something else in study talk.
NOT_TOPICS = {"options", "option", "question", "questions", "answer", "answers", "plan", "plans", "week", "card",
              "cards", "topic", "topics", "test", "tests", "marks", "score", "goal", "goals", "notes", "rice", "this"}
# Everyday words that start some long skill name ("doing things that don't scale"); never a head match.
COMMON = {"doing", "using", "making", "getting", "being", "having", "going", "thing", "things", "about", "there",
          "their", "where", "which", "would", "could", "should", "these", "those", "other", "first", "basic", "basics",
          "introduction", "simple", "really", "always", "friend", "today", "tomorrow", "again", "start", "learn",
          "study", "understand", "explain", "teach", "means", "happen", "happens", "people", "student", "students"}
ASKED_US = re.compile(r"\b(did|have|has) (you|it|plux) (change|move|swap|drop)", re.I)


@dataclass(frozen=True)
class Path:
    path: str          # A, B, C, D or E
    rule: int          # 1 to 6, the rule that matched
    why: str
    topic: str | None = None   # path C: the skill the graph knows


def known_topic(text: str) -> str | None:
    """A skill id for the longest graph name or alias in the message, else for a word that starts a longer name.
    One-word names under SHORT_OK letters, and NOT_TOPICS, don't count. Reads the seed graph (`kgdata`), no database
    and no embedding."""
    g, words = graph(), norm(text).split()
    for n in range(min(len(words), 6), 0, -1):
        for i in range(len(words) - n + 1):
            phrase = " ".join(words[i:i + n])
            if n == 1 and (len(phrase) < SHORT_OK or phrase in NOT_TOPICS):
                continue
            ids = g.lexicon.get(phrase)
            if ids:
                return sorted(ids)[0]
    heads = _heads()
    for w in words:
        if len(w) >= HEAD_OK and w not in NOT_TOPICS and w not in COMMON and w in heads:
            return heads[w]
    return None


@lru_cache(maxsize=1)
def _heads() -> dict[str, str]:
    """First word of every multi-word name -> one skill id (the first by id), so 'cache' finds 'cache lines'."""
    out: dict[str, str] = {}
    for name, ids in graph().lexicon.items():
        parts = name.split()
        if len(parts) > 1:
            cur = out.get(parts[0])
            best = sorted(ids)[0]
            if cur is None or best < cur:
                out[parts[0]] = best
    return out


def pick(text: str, context: dict | None = None) -> Path:
    ctx = context or {}
    page = ctx.get("page") or {}
    t = (text or "").strip()
    if ctx.get("tap"):
        return Path("A", 1, "came from a button or tap")
    if YES_NO.match(t) and (page.get("proposal_id") or page.get("change_card") or ctx.get("open_card")):
        return Path("A", 2, "typed yes or no while a change card is open")
    if FIXED.search(t) and (not CHANGE_ASK.search(t) or ASKED_US.search(t)):
        return Path("B", 3, "a fixed question")
    if (ctx.get("btw") or ctx.get("lane") == "side" or t.lower().startswith("/btw") or page.get("practice_question")
            or SMALL_TALK.match(t)):
        return Path("E", 4, "an aside, a practice question on screen, or small talk")
    if TEACH.search(t) and not CHANGE_ASK.search(t):
        topic = known_topic(t)
        if topic:
            return Path("C", 5, "explain a topic the graph knows", topic)
    return Path("D", 6, "anything else: the agent works out the meaning")
