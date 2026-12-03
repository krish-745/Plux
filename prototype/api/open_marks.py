"""Open answers are marked by code, never by the model (04i §6, tech lead, 30 Nov).

Mock interviews, role plays, answer writing, vivas and say-back are scored with a fixed recipe that is written and
checked when the item is made (04f). The same answer always gets the same score: no model call decides anything here.
The model may play the interviewer and give feedback *after* the score is set; it never changes it.

A recipe (a plain dict, stored with the item):

    {
      "points":      [{"id": "p1", "any": ["base case", "stopping condition"], "weight": 1}],
      "structure":   [{"id": "s1", "check": "example"}, {"id": "s2", "pattern": "O\\(n log n\\)"}],
      "wrong_ideas": [{"id": "w1", "any": ["recursion is always faster"]}],
      "model_answers": ["<2-3 reference answers>"],
      "sub_questions": [{"id": "q1", "answer": "42"}],
      "closeness_floor": 0.55, "closeness_cap": 0.4
    }

- Required points: one of the accepted phrasings appears (word boundaries, case and spacing ignored) and is not
  negated ("not", "never", "no", "isn't", "doesn't", "without" within NEG_WINDOW words before it).
- Structure checks: built-in kinds (formula, example, conclusion) or a regex.
- Wrong-idea phrases flag a misconception and take PENALTY_WRONG each off the score.
- Closeness of meaning: cosine to the closest model answer with a FIXED embedding model (the caller passes `embed`).
  Below closeness_floor the score is capped at closeness_cap, whatever the keywords say.
- Keyword stuffing: an answer that is mostly recipe phrases (DENSITY_MAX) or has no sentence is capped the same way.
- Timed sub-questions with fixed answers are marked exactly (after normalising case, spaces and trailing zeros).
- A fixed formula (WEIGHTS) turns the parts into a score in [0, 1].

The numbers below are the starting values, [untuned]: 04i says tune them once on ~20-30 team-marked answers per kind,
then freeze them (bump RECIPE_VERSION when they change). Open answers count only partly toward mastery
(EVIDENCE_WEIGHT) and can never make a skill Proven on their own (CAN_PROVE_ALONE).
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from typing import Any

RECIPE_VERSION = "om-1"
WEIGHTS = {"points": 0.6, "structure": 0.2, "sub_questions": 0.2}  # [untuned]
PENALTY_WRONG = 0.15        # per wrong idea found [untuned]
CLOSENESS_FLOOR = 0.55      # default when the recipe gives none [untuned]
CLOSENESS_CAP = 0.4         # the most a far-off or stuffed answer can score [untuned]
DENSITY_MAX = 0.6           # share of the answer's words that are recipe phrases, past which it is stuffing [untuned]
NEG_WINDOW = 3
NEGATIONS = {"not", "never", "no", "isn't", "isnt", "doesn't", "doesnt", "don't", "dont", "without", "cannot", "can't"}
EVIDENCE_WEIGHT = 0.5       # how much an open answer counts next to an exactly marked one (04i §6) [untuned]
CAN_PROVE_ALONE = False     # a skill can't reach Proven on open answers alone (04i §6)

Embed = Callable[[list[str]], list[list[float]]]

_WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def words(text: str) -> list[str]:
    return _WORD.findall((text or "").lower())


def _find(ws: list[str], phrase: str) -> list[int]:
    """Start indexes where the phrase's words appear in a row."""
    p = words(phrase)
    if not p:
        return []
    return [i for i in range(len(ws) - len(p) + 1) if ws[i:i + len(p)] == p]


def _negated(ws: list[str], i: int) -> bool:
    return any(w in NEGATIONS for w in ws[max(0, i - NEG_WINDOW):i])


def has_phrase(ws: list[str], alternatives: list[str], *, allow_negated: bool = False) -> bool:
    for alt in alternatives:
        for i in _find(ws, alt):
            if allow_negated or not _negated(ws, i):
                return True
    return False


STRUCTURE_KINDS = {
    "formula": re.compile(r"[=<>≤≥]|\b(formula|equation)\b", re.I),
    "example": re.compile(r"\b(for example|for instance|e\.g\.|such as|say we|suppose|consider)\b", re.I),
    "conclusion": re.compile(r"\b(so|therefore|thus|hence|in short|overall|which means)\b", re.I),
}


def _structure_ok(answer: str, check: dict) -> bool:
    if check.get("pattern"):
        return re.search(check["pattern"], answer, re.I) is not None
    rx = STRUCTURE_KINDS.get(check.get("check", ""))
    if rx is None:
        raise ValueError(f"unknown structure check {check!r}")
    return rx.search(answer) is not None


def _norm_exact(s: Any) -> str:
    t = " ".join(str(s).strip().lower().split())
    if re.fullmatch(r"-?\d+\.\d+", t):
        t = t.rstrip("0").rstrip(".")
    return t


def cosine(a: list[float], b: list[float]) -> float:
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return 0.0 if not na or not nb else sum(x * y for x, y in zip(a, b)) / (na * nb)


def validate(recipe: dict) -> list[str]:
    """Problems with a recipe, checked when the item is made (an empty list means it can be used)."""
    out = []
    if not recipe.get("points") and not recipe.get("sub_questions"):
        out.append("needs required points or sub-questions")
    for p in recipe.get("points", []):
        if not p.get("id") or not [a for a in p.get("any", []) if words(a)]:
            out.append(f"point {p.get('id')!r} has no accepted phrasing")
    for c in recipe.get("structure", []):
        if not c.get("pattern") and c.get("check") not in STRUCTURE_KINDS:
            out.append(f"structure check {c.get('id')!r} is neither a known kind nor a pattern")
    if recipe.get("points") and not 2 <= len(recipe.get("model_answers", [])) <= 3:
        out.append("needs 2-3 model answers for the closeness check")
    return out


def mark(answer: str, recipe: dict, *, embed: Embed | None = None, sub_answers: dict[str, Any] | None = None) -> dict:
    """Score one open answer with its recipe. Deterministic for a fixed `embed`. Returns the score and every part, so
    the feedback (and an admin) can see why."""
    ws = words(answer)
    pts = recipe.get("points", [])
    total_w = sum(float(p.get("weight", 1)) for p in pts) or 0.0
    hit = [p["id"] for p in pts if has_phrase(ws, p.get("any", []))]
    negated = [p["id"] for p in pts if p["id"] not in hit and has_phrase(ws, p.get("any", []), allow_negated=True)]
    points = (sum(float(p.get("weight", 1)) for p in pts if p["id"] in hit) / total_w) if total_w else None

    checks = recipe.get("structure", [])
    passed = [c["id"] for c in checks if _structure_ok(answer, c)]
    structure = (len(passed) / len(checks)) if checks else None

    subs = recipe.get("sub_questions", [])
    given = sub_answers or {}
    right = [q["id"] for q in subs if q["id"] in given and _norm_exact(given[q["id"]]) == _norm_exact(q["answer"])]
    sub_q = (len(right) / len(subs)) if subs else None

    parts = {"points": points, "structure": structure, "sub_questions": sub_q}
    used = {k: WEIGHTS[k] for k, v in parts.items() if v is not None}
    base = sum(WEIGHTS[k] * parts[k] for k in used) / sum(used.values()) if used else 0.0

    wrong = [w["id"] for w in recipe.get("wrong_ideas", []) if has_phrase(ws, w.get("any", []))]
    score = max(0.0, base - PENALTY_WRONG * len(wrong))

    caps: list[str] = []
    cap = float(recipe.get("closeness_cap", CLOSENESS_CAP))
    closeness = None
    models = recipe.get("model_answers", [])
    if pts and models and embed is not None and ws:
        vecs = embed([answer] + list(models))
        closeness = max(cosine(vecs[0], v) for v in vecs[1:])
        if closeness < float(recipe.get("closeness_floor", CLOSENESS_FLOOR)):
            caps.append("far_from_model_answers")
    if pts and ws:
        phrase_words = set()
        for p in pts:
            for alt in p.get("any", []):
                phrase_words.update(words(alt))
        density = sum(1 for w in ws if w in phrase_words) / len(ws)
        if density > DENSITY_MAX or not re.search(r"\b\w+\b[^.!?\n]*\b\w+\b[^.!?\n]*\b\w+\b", answer):
            caps.append("keyword_stuffing")
    else:
        density = None
    if caps:
        score = min(score, cap)
    return {"score": round(score, 4), "recipe_version": RECIPE_VERSION, "points_hit": hit, "points_negated": negated,
            "structure_passed": passed, "sub_questions_right": right, "wrong_ideas": wrong,
            "closeness": None if closeness is None else round(closeness, 4),
            "density": None if density is None else round(density, 4), "caps": caps, "parts": parts,
            "evidence_weight": EVIDENCE_WEIGHT, "can_prove_alone": CAN_PROVE_ALONE}
