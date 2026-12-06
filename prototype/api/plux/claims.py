"""The claim validator (04c §6, R-259): deterministic, no model call. Every sentence Plux says passes through it.

- Prerequisite claims ("A builds on / needs / requires / leans on / depends on B") must match a direct `requires`
  edge. A sentence that only mentions a skill is not a claim and passes.
- A number about the student's record (one next to a word like CGPA, credits, hours, semester, topics, questions or
  %) must appear in what the model was shown: the turn's tool results, the context it was given (`shown`: card, plan,
  memories, the conversation) or the student's own message. Numbers compare as numbers (6 = 6.0; 70% = 0.7). A
  number with no record word near it (a worked example: "insert 8, 3 and 1") is teaching, not a claim, and passes.
  (6 Dec: before this, only tool results counted, so a CGPA read off the student card was dropped.)
- Only a sentence about the student states their figures: one that says you/your, or names a figure only a student
  has (CGPA, SGPA, CPI, backlogs). A question, or a sentence that sets up a case ("If you had 40 hours", "Suppose
  ..."), is teaching too. So a worked example's "a table takes 4 hours; 40 hours are free" passes (6 Dec: an LP lesson
  lost its 40-hour line to BACK_OFF).
On a failure the sentence is dropped and the student sees the matching back-off line (back_offs): BACK_OFF for a number,
BACK_OFF_LINK for a prerequisite (6 Dec, audit: a wrong "A needs B" said "that number isn't on your record"). The agent
puts that line at the end of the reply, once, and never inside a lesson."""
from __future__ import annotations

import json
import re

from .kgdata import graph, norm

BACK_OFF = "I don’t have that number on your record, so I left it out."
BACK_OFF_LINK = "I couldn’t confirm which topic comes first there, so I left it out."
BACK_OFFS = (BACK_OFF, BACK_OFF_LINK)
VERBS = r"builds on|build on|needs|need|requires|require|leans on|lean on|depends on|depend on|comes after"
CLAIM = re.compile(rf"\s+({VERBS})\s+", re.I)
NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.]\d)")


def _resolve(side: str) -> set[str]:
    """Skill ids a side of a claim names: the whole side, else its longest lexicon phrase."""
    g, words = graph(), norm(side).split()
    words = words[1:] if words[:1] == ["the"] else words
    if not words:
        return set()
    if " ".join(words) in g.lexicon:
        return g.lexicon[" ".join(words)]
    for n in range(len(words) - 1, 0, -1):
        for i in range(len(words) - n + 1):
            hit = g.lexicon.get(" ".join(words[i:i + n]))
            if hit and n >= 2:
                return hit
    return set()


def prerequisite_ok(sentence: str) -> bool:
    g = graph()
    verdicts = []
    for m in CLAIM.finditer(sentence):
        left, right = _resolve(sentence[:m.start()]), _resolve(sentence[m.end():])
        if left and right:
            verdicts.append(any((a, b) in g.requires for a in left for b in right))
    return not verdicts or any(verdicts)


# words that make a nearby number a claim about the student's record or plan
RECORD = re.compile(r"^(?:c?gpa|sgpa|cpi|grades?|marks?|scores?|credits?|hours?|hrs?|minutes?|mins?|semesters?|sems?|"
                    r"weeks?|days?|months?|topics?|cards?|courses?|questions?|checks?|items?|skills?|sessions?|"
                    r"attempts?|streaks?|ranks?|deadlines?|exams?|electives?|backlogs?|percent|%)$", re.I)
TOKEN = re.compile(r"\d+(?:\.\d+)?|%|[A-Za-z]+")
NEAR = 3  # words either side


def _nums(text: str) -> set[float]:
    out = set()
    for n in NUM.findall(text):
        v = float(n)
        out.add(v)
        if 0 < v <= 1:
            out.add(round(v * 100, 1))  # a 0.7 in the data may be said as 70%
    return out


# a sentence about the student: second person, or a figure only a student has
ABOUT_THEM = re.compile(r"\b(?:you|your|yours|yourself|you['’](?:ve|re|d|ll)|c?gpa|sgpa|cpi|backlogs?)\b", re.I)
# a sentence that sets up a case rather than reporting one
SETS_UP = re.compile(r"^\W*(?:if|suppose|say|imagine|assume|let'?s say|consider|for example|e\.g\.|example)\b", re.I)


def record_numbers(sentence: str) -> list[float]:
    """The numbers in a sentence about the student that sit within NEAR words of a record word."""
    s = sentence.strip()
    if not ABOUT_THEM.search(s) or s.endswith("?") or SETS_UP.match(s):
        return []
    toks = TOKEN.findall(sentence)
    out = []
    for i, t in enumerate(toks):
        if t[0].isdigit() and any(RECORD.match(x) for x in toks[max(0, i - NEAR):i + NEAR + 1]):
            out.append(float(t))
    return out


def numbers_ok(sentence: str, context: dict) -> bool:
    if "tool_results" not in context:
        return True
    claimed = record_numbers(sentence)
    if not claimed:
        return True
    pool = " ".join([json.dumps(context["tool_results"], ensure_ascii=False, default=str),
                     context.get("student_text") or "", context.get("shown") or ""])
    have = _nums(pool)
    have |= {float(len(v)) for r in context["tool_results"] if isinstance(r, dict) for v in r.values()
             if isinstance(v, list)}
    return all(n in have for n in claimed)


def check(sentence: str, context: dict | None = None) -> bool:
    """True keeps the sentence. The evals' PLUX_CLAIM port."""
    context = context or {}
    return prerequisite_ok(sentence) and numbers_ok(sentence, context)


def back_offs(chunk: str, context: dict | None = None) -> list[str]:
    """The back-off lines a failed chunk earns: one for a prerequisite claim that failed, one for an unbacked number."""
    context = context or {}
    lines = [ln for ln in chunk.split("\n") if ln.strip() and not check(ln, context)] or [chunk]
    out = []
    if not all(prerequisite_ok(ln) for ln in lines):
        out.append(BACK_OFF_LINK)
    if not all(numbers_ok(ln, context) for ln in lines):
        out.append(BACK_OFF)
    return out


def keep(chunk: str, context: dict | None = None) -> str:
    """What survives the check: the whole chunk, or, for a list or several lines with no full stop between them, the
    lines that pass (6 Dec: one unbacked total wiped a whole day's list). Empty when nothing passes."""
    if check(chunk, context):
        return chunk
    if "\n" not in chunk:
        return ""
    lines = [ln for ln in chunk.split("\n") if not ln.strip() or check(ln, context)]
    out = "\n".join(lines).strip()
    return re.sub(r"\n{3,}", "\n\n", out) if re.search(r"\w", out) else ""
