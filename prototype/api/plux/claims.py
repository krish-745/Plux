"""The claim validator (04c §6, R-259): deterministic, no model call. Every sentence Plux says passes through it.

- Prerequisite claims ("A builds on / needs / requires / leans on / depends on B") must match a direct `requires`
  edge. A sentence that only mentions a skill is not a claim and passes.
- Numbers must appear in the turn's tool results or the student's own message, when the turn has tool results.
On a failure the sentence is dropped and the student sees BACK_OFF instead."""
from __future__ import annotations

import json
import re

from .kgdata import graph, norm

BACK_OFF = "I can't back that from the graph yet. Want the path?"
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


def numbers_ok(sentence: str, context: dict) -> bool:
    if "tool_results" not in context:
        return True
    pool = json.dumps(context["tool_results"], ensure_ascii=False) + " " + (context.get("student_text") or "")
    have = set(NUM.findall(pool))
    have |= {str(len(v)) for r in context["tool_results"] if isinstance(r, dict) for v in r.values()
             if isinstance(v, list)}
    return all(n in have for n in NUM.findall(sentence))


def check(sentence: str, context: dict | None = None) -> bool:
    """True keeps the sentence. The evals' PLUX_CLAIM port."""
    context = context or {}
    return prerequisite_ok(sentence) and numbers_ok(sentence, context)
