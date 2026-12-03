"""Adobe explanations (B-2a.9, old T058): when a change is blocked, the reply names the rule and the best valid option,
in words code writes (E1), with no number that isn't in the result.

Built on today's `blocked` shape: {"error": "blocked", "detail": {"rule_text" or "blocked_by", "nearest"}} from the
engine's dry run and the base's limit checks. Rule codes ("CREDIT_CAP_S5", "PREREQ_CSX06") go through the engine's own
`infeasible_words`. B-2c.3 will give `blocked_by` a structured shape; this module is the one place to follow it
(flagged with the T150 receipt).
"""
from __future__ import annotations

import json
import re
from typing import Any

RULE_CODE = re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")
NO_NEAREST = "There's no nearby option that fits, so nothing changed."


def _semesters(ns: list[int]) -> str:
    ns = sorted(set(ns))
    if len(ns) == 1:
        return f"semester {ns[0]}"
    if ns == list(range(ns[0], ns[-1] + 1)):
        return f"semesters {ns[0]} to {ns[-1]}"
    return "semesters " + ", ".join(str(n) for n in ns[:-1]) + f" and {ns[-1]}"


def _codes_to_words(codes: list[str]) -> str:
    from prototype.api.engine import infeasible_words
    plain, rest, caps = [], [], {"TOTAL_CREDIT_CAP": [], "CREDIT_CAP": []}
    for c in codes:
        if m := re.fullmatch(r"(TOTAL_CREDIT_CAP|CREDIT_CAP)_S(\d+)", c):  # one phrase for a run of semesters
            caps[m.group(1)].append(int(m.group(2)))
        else:
            rest.append(c)
    if caps["TOTAL_CREDIT_CAP"]:
        plain.append(f"the total credit limit for {_semesters(caps['TOTAL_CREDIT_CAP'])}")
    if caps["CREDIT_CAP"]:
        plain.append(f"the credit limit for {_semesters(caps['CREDIT_CAP'])}")
    said = infeasible_words(RuntimeError(f"rules alone are infeasible: {rest!r}")) if rest else ""
    if plain and said:
        return said.replace("it can't fit ", "it can't fit " + ", ".join(plain) + ", ", 1)
    if plain:
        return "No valid plan exists with that: it can't fit " + ", ".join(plain) + ". Nothing was changed."
    return said


def rule_sentence(rule: Any) -> str:
    """The rule in plain words, as one sentence."""
    text = rule if isinstance(rule, str) else json.dumps(rule, ensure_ascii=False) if rule else ""
    codes = RULE_CODE.findall(text)
    if codes:
        said = _codes_to_words(list(dict.fromkeys(codes)))
        if said:
            return said
    text = text.strip().rstrip(".")
    return f"I can't make that change: {text}." if text else "I can't make that change: it breaks a planning rule."


def nearest_sentence(nearest: Any, unit: str = "") -> str:
    if nearest in (None, [], ""):
        return NO_NEAREST
    if isinstance(nearest, (list, tuple)):
        nearest = ", ".join(str(x) for x in nearest)
    if isinstance(nearest, float) and nearest.is_integer():
        nearest = int(nearest)
    return f"The nearest that works is {nearest}{unit}."


def blocked(results: list[dict]) -> list[dict]:
    """Every blocked change in this turn's tool results: {rule, nearest, unit}."""
    out = []
    for r in results:
        if not isinstance(r, dict):
            continue
        if r.get("error") == "blocked" and isinstance(r.get("detail"), dict):
            d = r["detail"]
            rule = d.get("rule_text") or d.get("blocked_by")
            if rule:
                out.append({"rule": rule, "nearest": d.get("nearest"), "unit": ""})
        for field, b in (r.get("blocked") or {}).items():  # update_profile's per-field blocks
            out.append({"rule": b.get("rule_text"), "nearest": b.get("nearest"),
                        "unit": " hours a week" if field == "hours_per_week" else ""})
    return out


def sentences(results: list[dict]) -> list[str]:
    """Code's sentences for the blocked changes: the rule, then the best valid option."""
    said: list[str] = []
    for b in blocked(results):
        for s in (rule_sentence(b["rule"]), nearest_sentence(b["nearest"], b["unit"])):
            if s not in said:
                said.append(s)
    return said
