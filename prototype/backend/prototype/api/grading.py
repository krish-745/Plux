"""Grade objective answers in code, on the server, against kg_answers (PRN-03; Q10's "the server writes evidence").

The answer key never leaves the server before the student has answered. A question whose key code cannot read
(a multi-part numeric answer, an MCQ key that matches no option) is `gradable=False`: the student still sees the
solution after trying, and no evidence is recorded for it.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from fractions import Fraction

LETTERS = "ABCDEFGH"
_NUM = re.compile(r"[-−+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?")
_FRACTION = re.compile(r"[-−+]?[0-9]+/[0-9]+")


@dataclass(frozen=True)
class Key:
    format: str
    gradable: bool
    correct: frozenset[int] | float | None  # option indexes for mcq/msq, a number for numeric
    decimals: int = 0
    rational: Fraction | None = None


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().strip(".").lower())


def parse_key(fmt: str, answer: str, options: list[str] | None) -> Key:
    a = (answer or "").strip()
    opts = options or []
    if fmt == "mcq":
        if len(opts) < 2:  # an MCQ stored without its options can't be answered on screen (48 such in the seed)
            return Key(fmt, False, None)
        if re.fullmatch(r"[A-H]", a) and LETTERS.index(a) < len(opts):
            return Key(fmt, True, frozenset({LETTERS.index(a)}))
        hits = [i for i, o in enumerate(opts) if _norm(o) == _norm(a)]
        return Key(fmt, len(hits) == 1, frozenset(hits) if len(hits) == 1 else None)
    if fmt == "msq":
        letters = re.findall(r"\b([A-H])\b", a.strip("{}[]").replace(",", " "))
        ok = bool(letters) and all(LETTERS.index(x) < len(opts) for x in letters)
        return Key(fmt, ok, frozenset(LETTERS.index(x) for x in letters) if ok else None)
    if fmt == "numeric":
        if _FRACTION.fullmatch(a):
            value = parse_fraction(a)
            if value is not None:
                return Key(fmt, True, float(value), rational=value)
            return Key(fmt, False, None)
        nums = _NUM.findall(a)
        # exactly one number and no scientific notation written as "× 10": anything else is multi-part or symbolic
        if len(nums) != 1 or "×" in a or "10⁻" in a or ";" in a:
            return Key(fmt, False, None)
        raw = nums[0].replace("−", "-").replace(",", ".")
        decimals = len(raw.split(".")[1]) if "." in raw else 0
        return Key(fmt, True, float(raw), decimals)
    return Key(fmt, False, None)


def parse_fraction(raw: str) -> Fraction | None:
    """Read an entire finite integer ratio, with a nonzero denominator."""
    if not _FRACTION.fullmatch(raw):
        return None
    try:
        value = Fraction(raw.replace("−", "-"))
        return value if math.isfinite(float(value)) else None
    except (ValueError, OverflowError, ZeroDivisionError):
        return None


def grade(key: Key, response) -> bool | None:
    """True or False for a gradable key, None when the key can't be read by code."""
    if not key.gradable or response is None:
        return None
    if key.format == "mcq":
        try:
            return frozenset({int(response)}) == key.correct
        except (TypeError, ValueError):
            return False
    if key.format == "msq":
        try:
            return frozenset(int(x) for x in response) == key.correct
        except (TypeError, ValueError):
            return False
    if key.format == "numeric":
        if key.rational is not None:
            raw = str(response).strip()
            if "/" in raw:
                return parse_fraction(raw) == key.rational
            if not is_numeric_response(raw):
                return False
            got = float(raw.replace("−", "-").replace(",", "."))
            return math.isclose(got, float(key.rational), rel_tol=0.01, abs_tol=1e-9)
        m = _NUM.search(str(response))
        if not m:
            return False
        got = float(m.group(0).replace("−", "-").replace(",", "."))
        want = float(key.correct)
        # half a unit in the key's last decimal place, or 1% of its size, whichever is larger
        tol = max(0.5 * 10 ** (-key.decimals), 0.01 * abs(want), 1e-9)
        return math.isclose(got, want, abs_tol=tol)
    return None


def is_numeric_response(response: str) -> bool:
    """Whether an entire input is one finite number in the format used by the numeric grader."""
    return _NUM.fullmatch(response) is not None and math.isfinite(float(response.replace("−", "-").replace(",", ".")))


def answer_text(key: Key, options: list[str] | None, answer: str) -> str:
    """The key as a person reads it, shown only after the student has answered."""
    opts = options or []
    if key.gradable and key.format in ("mcq", "msq") and isinstance(key.correct, frozenset):
        return "; ".join(f"{LETTERS[i]}. {opts[i]}" for i in sorted(key.correct))
    return answer
