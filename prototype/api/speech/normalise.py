"""The spoken form of a reply (Part 5 v2 §5.3, v3 §5.2). Text is the truth; this is what the voice reads.

Rules, all in code:
- strip markdown, backticks and note markers ([N1], [P2]);
- code becomes "the code on screen", LaTeX "the formula on screen"; simple a/b and x^2 are read;
- course codes are spaced and their digits spoken ("C S X zero six"), named on first mention when a name is known;
- topic ids (stack_operations) are read as words;
- every number becomes words in the sentence's language. Indus Pocket TTS reads digits in Hindi, so English sentences
  must never reach it with digits in them. Sentences with Devanagari keep their numbers for the model's own Hindi
  normaliser;
- sentences over 160 characters are split at a clause boundary (the model slurs long technical sentences).
"""

from __future__ import annotations

import re
from collections.abc import Callable

MAX_CHARS = 160
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
CODE = re.compile(r"\b([A-Z]{2,3})(\d{2,3})\b")
TOPIC = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")

_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
        "seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
DIGITS = "zero one two three four five six seven eight nine".split()


def int_words(n: int) -> str:
    if n < 0:
        return "minus " + int_words(-n)
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if n < 1000:
        return _ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " and " + int_words(n % 100))
    for size, word in ((10 ** 7, "crore"), (10 ** 5, "lakh"), (1000, "thousand")):  # Indian English grouping
        if n >= size:
            rest = n % size
            return int_words(n // size) + " " + word + ("" if rest == 0 else (" and " if rest < 100 else " ")
                                                         + int_words(rest))
    return str(n)


def number_words(token: str) -> str:
    """'12' -> 'twelve', '3.5' -> 'three point five', '40%' -> 'forty percent', '1,500' -> 'one thousand five hundred'."""
    pct = token.endswith("%")
    t = token.rstrip("%").replace(",", "")
    if "." in t:
        whole, frac = t.split(".", 1)
        out = int_words(int(whole or 0)) + " point " + " ".join(DIGITS[int(d)] for d in frac if d.isdigit())
    else:
        out = int_words(int(t))
    return out + (" percent" if pct else "")


def lang_of(text: str) -> str:
    return "hi" if DEVANAGARI.search(text or "") else "en"


def _strip_markup(text: str) -> str:
    text = re.sub(r"```.*?```", " the code on screen ", text, flags=re.S)
    text = re.sub(r"\$\$.*?\$\$", " the formula on screen ", text, flags=re.S)

    def inline_math(m: re.Match) -> str:
        body = m.group(1).strip()
        simple = re.fullmatch(r"([a-zA-Z0-9]+)\s*/\s*([a-zA-Z0-9]+)", body)
        if simple:
            return f" {simple.group(1)} over {simple.group(2)} "
        power = re.fullmatch(r"([a-zA-Z0-9]+)\^\{?([a-zA-Z0-9]+)\}?", body)
        if power:
            p = power.group(2)
            return f" {power.group(1)} squared " if p == "2" else f" {power.group(1)} to the power {p} "
        return " the formula on screen "

    text = re.sub(r"\$(.+?)\$", inline_math, text)
    text = re.sub(r"\s*\[(?:N|P)\d+\]", "", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = TOPIC.sub(lambda m: m.group(0).replace("_", " "), text)  # before the emphasis strip eats underscores
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # links keep their words
    text = re.sub(r"[*_#>]{1,3}(?=\S)|(?<=\S)[*_]{1,3}", "", text)
    text = re.sub(r"^\s*[-•]\s+", "", text, flags=re.M)
    return re.sub(r"\s+", " ", text).strip()


def _split(sentence: str, limit: int = MAX_CHARS) -> list[str]:
    """Split at a clause boundary (; , : or 'and'/'but'/'so'), never mid-word."""
    out: list[str] = []
    s = sentence.strip()
    while len(s) > limit:
        window = s[:limit]
        cut = max(window.rfind("; "), window.rfind(", "), window.rfind(": "))
        if cut < limit // 3:
            m = list(re.finditer(r"\s(?:and|but|so|which|because)\s", window))
            cut = m[-1].start() if m and m[-1].start() > limit // 3 else window.rfind(" ")
        if cut <= 0:
            cut = limit
        head = s[: cut + 1].strip().rstrip(",;:")
        out.append(head if head.endswith((".", "!", "?", "।")) else head + ".")
        s = s[cut + 1:].strip()
    if s:
        out.append(s)
    return [x[0].upper() + x[1:] if x and x[0].islower() else x for x in out]


_CALL = re.compile(r"\b([A-Za-z]\w{0,30})\(([^()]{1,24})\)")
_OPS = [(r"\s*(?:!=|≠)\s*", " is not equal to "), (r"\s*(?:<=|≤)\s*", " is at most "), (r"\s*(?:>=|≥)\s*", " is at least "),
        (r"\s*==?\s*", " equals "), (r"\s*[×*·]\s*", " times "), (r"\s*÷\s*", " divided by "),
        (r"(?<=[\w)])\s*\+\s*(?=[\w(])", " plus "), (r"(?<=[\w)])\s*\^\s*(?=[\w(])", " to the power "),
        (r"(?<=\b[A-Za-z])-(?=\d)|(?<=\))-(?=\w)|(?<=[0-9A-Za-z)])\s+-\s+(?=(?:\d|[A-Za-z]\b|\())", " minus "),
        (r"\s+>\s+", " greater than "), (r"\s+<\s+", " less than "),
        (r"(?<=[A-Za-z0-9)])\s*/\s*(?=[A-Za-z0-9(])", " over ")]


def _math(t: str) -> str:
    """Maths read as words: f(n-1) is "f of n minus 1", = is "equals", × is "times". The TTS reads symbols literally."""
    for _ in range(3):  # nested calls, innermost first
        t2 = _CALL.sub(lambda m: f"{m.group(1)} of {m.group(2)}", t)
        if t2 == t:
            break
        t = t2
    for pat, word in _OPS:
        t = re.sub(pat, word, t)
    return t


def speakable(text: str, lang: str | None = None, name_of: Callable[[str], str | None] | None = None,
              named: set[str] | None = None) -> list[str]:
    """The spoken form, as a list of sentences of at most 160 characters. `named` carries the course codes already
    named in this reply, so a name is said once."""
    if not text or not text.strip():
        return []
    lang = lang or lang_of(text)
    named = set() if named is None else named
    t = _strip_markup(text)

    def code(m: re.Match) -> str:
        letters, digits = m.group(1), m.group(2)
        spoken = " ".join(letters) + " " + " ".join(DIGITS[int(d)] for d in digits)
        full = m.group(0)
        if name_of and full not in named:
            nm = name_of(full)
            named.add(full)
            if nm:
                return f"{nm}, {spoken},"
        return spoken

    t = CODE.sub(code, t)
    t = TOPIC.sub(lambda m: m.group(0).replace("_", " "), t)
    if lang == "en":
        t = _math(t)
        t = re.sub(r"(?<![\w.])v(\d+)\b", lambda m: "version " + int_words(int(m.group(1))), t)
        t = re.sub(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|(?<![\w.])\d+(?:\.\d+)?%?",
                   lambda m: number_words(m.group(0)), t)
    t = re.sub(r"\s+,", ",", re.sub(r",\s*,", ",", t))
    t = re.sub(r"\s+([.!?।;:])", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    sentences = [s for s in re.split(r"(?<=[.!?।])\s+", t) if s.strip()]
    out: list[str] = []
    for s in sentences:
        out += _split(s)
    return out
