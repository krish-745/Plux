"""OCR benchmark on the gold pages. Local OCR runs on all pages; Chandra only on pages marked public."""
import json
import re
import time
from collections import Counter
from pathlib import Path

from rapidfuzz.distance import Levenshtein


_CAPTION = re.compile(r"(?m)^[ \t]*>.*$")                                  # `> **Figure:** ...` blocks (synthetic, not on the page)
_TABLE_RULE = re.compile(r"(?m)^[ \t]*\|?(?:[ \t]*:?-{3,}:?[ \t]*\|)+[ \t]*:?-*:?[ \t]*$")  # |---|:--:| divider rows
_HEADING = re.compile(r"(?m)^[ \t]*#{1,6}[ \t]+")                          # `### Title` -> `Title`
_RULE = re.compile(r"(?m)^[ \t]*([-*_])(?:[ \t]*\1){2,}[ \t]*$")            # `---` horizontal rules
_SPACE_PUNCT = re.compile(r"\s+([.,;:!?)\]])")                              # `$f(n)$ .` -> `$f(n)$.`
_BULLET = re.compile(r"(?m)^[ \t]*[-+*][ \t]+")                             # `- item` -> `item`
_LEADER = re.compile(r"(?:\\?_){3,}|\.{3,}|…")                              # dot leaders and ___ blanks
_ESCAPE = re.compile(r"\\([_$&%#{}])")                                      # `\_`, `\$` -> `_`, `$`
_WRAPPER = re.compile(r"\\(?:text|textbf|textit|mathrm|mathbf|boxed|operatorname)\{")
_HTML = re.compile(r"<sup>(.*?)</sup>|<sub>(.*?)</sub>|</?[A-Za-z][A-Za-z0-9]*(?:\s[^<>]*)?/?>")  # real tags only, not `x<5 ... y>2`
_FENCE = re.compile(r"(?m)^[ \t]*```.*$")                                  # code fences, with or without a language
_ENV = re.compile(r"\\(?:begin|end)\{[a-z*]+\}|\\\\|(?<=\s)&(?=\s*[=+\-])|^&")  # \begin{aligned}, \\, alignment &
_LATEX_SYMBOLS = {r"\times": "×", r"\cdot": "·", r"\rightarrow": "→", r"\to": "→", r"\Rightarrow": "⇒",
                  r"\leftarrow": "←", r"\alpha": "α", r"\beta": "β", r"\gamma": "γ", r"\theta": "θ",
                  r"\lambda": "λ", r"\mu": "μ", r"\pi": "π", r"\sigma": "σ", r"\leq": "≤", r"\geq": "≥",
                  r"\neq": "≠", r"\bullet": "·", r"\cdots": "...", r"\ldots": "...", r"\quad": " ", r"\,": " ", r"\;": " "}
_LATEX_SYMBOL = re.compile("(?:" + "|".join(re.escape(k) for k in sorted(_LATEX_SYMBOLS, key=len, reverse=True))
                           + r")(?<=[^A-Za-z])|(?:" + "|".join(re.escape(k) for k in _LATEX_SYMBOLS if k[-1].isalpha())
                           + r")(?![A-Za-z])")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "−": "-", "–": "-", "•": "·"})
_OPERATOR = re.compile(r"\s*([×=+])\s*")                                    # `28 × 28` == `28×28`


def _unwrap(t: str) -> str:
    """`\\boxed{\\bar{P} = x}` -> `\\bar{P} = x`, with nested braces."""
    while (m := _WRAPPER.search(t)):
        depth, i = 1, m.end()
        while i < len(t) and depth:
            depth += {"{": 1, "}": -1}.get(t[i], 0)
            i += 1
        t = t[:m.start()] + t[m.end():i - 1 if not depth else i] + t[i:]
    return t


def _html(m: re.Match) -> str:
    return f"^{m.group(1)}" if m.group(1) is not None else (f"_{m.group(2)}" if m.group(2) is not None else "")


def norm(t: str) -> str:
    """Normalise markup so scores measure reading, not Markdown or LaTeX style: drop figure captions,
    table divider rows, horizontal rules, heading marks, list bullets, dot leaders and blanks, `$` delimiters, `|` and `*`;
    unescape `\\_`/`\\$`; map common LaTeX symbols and HTML sub/sup to plain text; ignore spacing
    around `×`, `=`, `+` and before punctuation; straighten quotes."""
    t = _CAPTION.sub("", t)
    t = _TABLE_RULE.sub("", t)
    t = _FENCE.sub("", t)
    t = _HEADING.sub("", t)
    t = _RULE.sub("", t)
    t = _BULLET.sub("", t)
    t = _LEADER.sub(" ", t)
    t = _HTML.sub(_html, t)
    t = _unwrap(t)
    t = _ENV.sub(" ", t)
    t = _LATEX_SYMBOL.sub(lambda m: _LATEX_SYMBOLS[m.group(0)], t)
    t = _ESCAPE.sub(r"\1", t)
    t = t.translate(_QUOTES).replace("$", "")
    t = t.replace("|", " ").replace("*", " ")
    t = _OPERATOR.sub(r"\1", t)
    t = re.sub(r"\s+", " ", t)
    return _SPACE_PUNCT.sub(r"\1", t).strip().lower()


def word_f1(ref: str, hyp: str) -> float:
    a, b = Counter(norm(ref).split()), Counter(norm(hyp).split())
    if not a or not b:
        return 0.0
    ov = sum((a & b).values())
    p, r = ov / sum(b.values()), ov / sum(a.values())
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def cer(ref: str, hyp: str) -> float:
    r, h = norm(ref), norm(hyp)
    return Levenshtein.distance(r, h) / max(len(r), 1)


def run_local(gold_dir: Path, gold: list[dict]) -> dict:
    from rapidocr_onnxruntime import RapidOCR
    eng = RapidOCR()
    out = {}
    for g in gold:
        t = time.time()
        try:
            res, _ = eng(str(gold_dir / "pages" / g["png"]))
        except Exception as e:  # unreadable image: record and keep going
            out[g["id"]] = {"text": "", "secs": 0.0, "error": type(e).__name__}
            continue
        lines = [x[1] for x in (res or [])]
        out[g["id"]] = {"text": "\n".join(lines), "secs": round(time.time() - t, 2)}
    return out


def score(gold: list[dict], hyp: dict) -> list[dict]:
    rows = []
    for g in gold:
        if g["needs_human_reference"] or g["id"] not in hyp:
            continue
        h = hyp[g["id"]]["text"]
        rows.append({"id": g["id"], "stratum": g["stratum"],
                     "word_f1": round(word_f1(g["reference"], h), 3),
                     "cer": round(cer(g["reference"], h), 3),
                     "secs": hyp[g["id"]]["secs"]})
    return rows
