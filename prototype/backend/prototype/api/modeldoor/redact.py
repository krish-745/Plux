"""What never reaches the model provider: contact details, roll numbers, a stated name, and secrets (audit 1 Dec, §5
"Data sent to the provider"; engineering skill: redact PII before any provider call).

Applied once, at the entry of every door call (text, JSON, messages, tools, streams, embeddings), before the cache key
and the call log, so the lab shows exactly what was sent. Narrow on purpose: the student card's CGPA, hours and
semester, course aliases (CSX06), item and note ids, dates and numbers in facts all pass untouched, because a changed
fact would make the sentence check reject a good reply. tests/test_redact.py runs it over every id and name in the
graph to prove that.
"""

from __future__ import annotations

import re
from typing import Any

# (pattern, label). Order matters: email before phone, so the digits in an address aren't taken for a phone.
PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "email"),
    # Indian mobile (optional +91 / 0), or an international number written with a leading +. Dates, CGPAs, hours and
    # ids never start this way.
    (re.compile(r"(?<![\w+])(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?![\w])"), "phone"),
    (re.compile(r"(?<![\w])\+\d{1,3}[\s-]?\d{2,4}[\s-]?\d{3,4}[\s-]?\d{3,4}(?![\w])"), "phone"),
    # Roll numbers: 21CS10001, 2021CSB1234, CS21B045. Whole words only, so ids joined by "_" (q_csx06_ese2025_..)
    # and course aliases (CSX06: letters, X, two digits) never match.
    # (a date written 12Dec2026 has the same shape: month names are skipped)
    (re.compile(r"\b(?:\d{2}|\d{4})(?!(?i:jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)\d)[A-Za-z]{2,4}\d{3,6}\b"),
     "roll number"),
    (re.compile(r"\b[A-Za-z]{2,4}\d{2}[A-Za-z]{1,3}\d{3,5}\b"), "roll number"),
    # keys and tokens pasted by mistake
    (re.compile(r"\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}\b"), "key"),
    (re.compile(r"\b(?:Bearer|bearer)\s+[A-Za-z0-9._~+/-]{16,}=*"), "key"),
]
# "my name is Asha Rao" -> "my name is [name removed]": the phrase stays, so the reply can still say "noted".
NAME = re.compile(r"\b((?:my name is|i am called|i'm called|call me)\s+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})")


def text(s: str) -> tuple[str, dict[str, int]]:
    """(redacted text, {label: count}). Never raises; empty and non-strings pass through."""
    if not isinstance(s, str) or not s:
        return s, {}
    hits: dict[str, int] = {}
    out = s
    for pat, label in PATTERNS:
        out, n = pat.subn(f"[{label} removed]", out)
        if n:
            hits[label] = hits.get(label, 0) + n
    out, n = NAME.subn(lambda m: m.group(1) + "[name removed]", out)
    if n:
        hits["name"] = hits.get("name", 0) + n
    return out, hits


def _merge(a: dict[str, int], b: dict[str, int]) -> dict[str, int]:
    for k, v in b.items():
        a[k] = a.get(k, 0) + v
    return a


def messages(msgs: list[dict] | None) -> tuple[list[dict] | None, dict[str, int]]:
    """Every message's content: a string, or a list of parts whose text parts are redacted. Tool-call arguments the
    model wrote earlier are left as they are (they came from the provider)."""
    if not msgs:
        return msgs, {}
    hits: dict[str, int] = {}
    out = []
    for m in msgs:
        c = m.get("content")
        if isinstance(c, str):
            c2, h = text(c)
            _merge(hits, h)
            m = {**m, "content": c2}
        elif isinstance(c, list):
            parts = []
            for p in c:
                if isinstance(p, dict) and isinstance(p.get("text"), str):
                    t2, h = text(p["text"])
                    _merge(hits, h)
                    p = {**p, "text": t2}
                parts.append(p)
            m = {**m, "content": parts}
        out.append(m)
    return out, hits


def strings(items: list[Any]) -> tuple[list[Any], dict[str, int]]:
    hits: dict[str, int] = {}
    out = []
    for s in items:
        s2, h = text(s)
        _merge(hits, h)
        out.append(s2)
    return out, hits
