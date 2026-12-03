"""Strict JSON schemas for every role (OpenAI strict mode: every key required, no extra keys, null for "none")."""

from __future__ import annotations

from typing import Any

from app.qgen.config import BANDS, TYPES

BLOOM = ("remember", "understand", "apply", "analyse", "evaluate", "create")

# Checklist criteria (plan §2.4). Ids are stable; the order shown to a judge is permuted per vote.
CRITERIA: dict[str, str] = {
    "grounded": "Every fact the item needs to be answered is in the quoted source spans.",
    "skill_fit": "It tests the named leaf skill and learning outcome, not a neighbouring skill.",
    "clear_stem": "The stem is clear and asks exactly one thing.",
    "distractors": "Each wrong option is wrong, for a reason a real student could hold (its misconception is named). "
                   "Answer na for items without options.",
    "no_cue": "No cue gives the key away: grammar, length, absolutes, words repeated from the stem.",
    "band_fit": "It matches the target difficulty band and Bloom level, per the band definitions.",
    "solution": "The solution steps are correct and reach the key.",
}
# The judge sees the key only for these (anchoring control, plan §2.4).
NEEDS_KEY = ("distractors", "no_cue", "solution")


def _s(t: str | list[str], **kw: Any) -> dict[str, Any]:
    return {"type": t, **kw}


def _obj(props: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


OPTION = _obj({"text": _s("string"), "is_key": _s("boolean"), "misconception": _s("string")})
KEY = _obj({"value": _s(["number", "null"]), "tolerance": _s(["number", "null"]), "unit": _s(["string", "null"]),
            "text": _s(["string", "null"])})
SPAN = _obj({"chunk_id": _s("string"), "quote": _s("string")})
ITEM = _obj({
    "type": _s("string", enum=list(TYPES)),
    "skill": _s("string"),
    "stem": _s("string"),
    "options": _s("array", items=OPTION),
    "key": KEY,
    "solution_steps": _s("array", items=_s("string")),
    "source_spans": _s("array", items=SPAN),
    "bloom": _s("string", enum=list(BLOOM)),
    "target_band": _s("string", enum=list(BANDS)),
    "check_expr": _s(["string", "null"]),
})
GENERATE = _obj({"items": _s("array", items=ITEM)})
REPAIR = _obj({"item": ITEM})
SOLVE = _obj({
    "work": _s("string"),
    "answerable": _s("boolean"),
    "choice": _s("array", items=_s("string")),
    "value": _s(["number", "null"]),
    "unit": _s(["string", "null"]),
    "text": _s(["string", "null"]),
})
JUDGE = _obj({"criteria": _s("array", items=_obj({
    "id": _s("string", enum=list(CRITERIA)),
    "evidence": _s("string"),
    "verdict": _s("string", enum=["yes", "no", "na"]),
}))})
