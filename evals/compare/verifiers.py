"""Hard format and fixture checks, applied identically to all three arms."""

import json
import re

JSON_FIELDS = {
    "reply": {"text": str, "cites": list},
    "route": {"intent": str, "topic": str, "confidence": (int, float)},
    "side_question": {"answerable": bool, "text": str, "cites": list},
    "admin_digest": {"headline": str, "points": list, "next_step": str, "why": str},
}


def _short(text: str, limit: int) -> bool:
    return 0 < len(text.split()) <= limit


def _read_object(text: str, fields: dict) -> dict | None:
    try:
        obj = json.loads(text)
    except ValueError:
        return None
    if not isinstance(obj, dict) or obj.keys() != fields.keys():
        return None
    for key, kind in fields.items():
        value = obj[key]
        types = kind if isinstance(kind, tuple) else (kind,)
        if type(value) not in types or (kind is list and any(not isinstance(v, str) for v in value)):
            return None
    return obj


def verify(call_type: str, text: str) -> dict[str, bool]:
    """Return named, deterministic checks for the synthetic case of this call type."""
    if call_type == "explain":
        normalized = text.lower()
        return {"length": _short(text, 60), "whole_from_halves": "halves" in normalized and "whole" in normalized}
    if call_type == "hint":
        return {"length": _short(text, 30), "no_answer": not re.search(r"\bB\b|2\s*/\s*4", text)}

    obj = _read_object(text, JSON_FIELDS[call_type])
    if obj is None:
        return {"schema": False}
    checks = {"schema": True}
    if call_type == "reply":
        checks.update(length=_short(obj["text"], 60), cites=obj["cites"] == [],
                      uses_plan="fractions" in obj["text"].lower())
    elif call_type == "route":
        checks.update(intent=obj["intent"] == "explain_topic", topic=obj["topic"] == "common denominator",
                      confidence=0.5 <= obj["confidence"] <= 1)
    elif call_type == "side_question":
        checks.update(length=_short(obj["text"], 60), grounded=obj["answerable"] and obj["cites"] == ["P1"],
                      answers_question="bottom number" in obj["text"].lower())
    else:
        points = obj["points"]
        numbers = re.findall(r"\d+(?:[.,]\d+)*%?", " ".join([obj["headline"], *points, obj["why"]]))
        checks.update(length=_short(obj["headline"], 20) and _short(obj["why"], 25)
                      and len(points) <= 4 and all(_short(point, 25) for point in points),
                      next_step=obj["next_step"] == "review_flags", grounded=set(numbers) == {"3"})
    return checks
