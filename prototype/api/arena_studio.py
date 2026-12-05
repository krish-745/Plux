"""The Studio rooms' checks, run by code on the server at hand-in (Arena frontend riffs/arena/v1/studio).

The browser keeps its own live read while the student works (pins, the margin, the bar's cells); what it hands in is
re-checked here and the report card shows these results, so the record never depends on a number the browser made up.
Four workspaces, each a pure function of what was handed in: `pad`, `canvas`, `pitch`, `sheet`. All checks are
Practised (E8): they are written to the run record at evidence weight zero and never move a level on their own.
"""

from __future__ import annotations

import math
import re

WORD = re.compile(r"\S+")
GRID = 8


def words(text: str) -> int:
    return len(WORD.findall(text))


def paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def _check(id: str, label: str, passed: bool, note: str = "", tried: bool = True, **extra) -> dict:
    return {"id": id, "label": label, "pass": bool(passed), "note": note, "tried": tried, **extra}


# ------------------------------------------------------------------------------------------------ Pad (M23)

PAD_MIN, PAD_MAX = 120, 150
_FOR = ["in favour", "help", "helps", "benefit", "advantage", "good for", "lets", "allows", "faster", "easier", "because"]
_AGAINST = ["against", "however", "but", "cost", "costs", "burden", "risk", "risky", "slower", "harder", "complex", "overhead", "downside"]
_DECIDE = ["therefore", "so i", "so we", "overall", "i would", "i’d", "i'd", "decide", "conclude", "should", "on balance", "my call", "in the end"]


def _has(text: str, listed: list[str]) -> bool:
    low = " " + re.sub(r"[.,;:!?()]", " ", text.lower()) + " "
    return any(f" {w} " in low for w in listed)


def pad_roles(text: str) -> list[str]:
    ps = paragraphs(text)
    out = []
    for i, p in enumerate(ps):
        if i == 0:
            out.append("opening")
            continue
        last = i == len(ps) - 1 and len(ps) >= 3
        if last and _has(p, _DECIDE):
            out.append("decision")
            continue
        f, a = _has(p, _FOR), _has(p, _AGAINST)
        out.append("both" if f and a else "for" if f else "against" if a else "close" if last else "point")
    return out


def pad(text: str) -> list[dict]:
    n, ps, rs = words(text), paragraphs(text), pad_roles(text)
    tried = n > 0
    for_at = next((i for i, r in enumerate(rs) if r in ("for", "both")), -1)
    against_at = next((i for i, r in enumerate(rs) if r in ("against", "both")), -1)
    decide_at = max((i for i, r in enumerate(rs) if r == "decision"), default=-1)
    return [
        _check("limit", f"{PAD_MIN} to {PAD_MAX} words", PAD_MIN <= n <= PAD_MAX, f"{n} words", tried, where="count"),
        _check("shape", "An opening, a body and a close", len(ps) >= 3, f"{len(ps)} {'paragraph' if len(ps) == 1 else 'paragraphs'}", tried, where=0),
        _check("for", "A case for", for_at > 0, f"Paragraph {for_at + 1}" if for_at > 0 else "Not found in the body", tried, where=max(for_at, 1)),
        _check("against", "A case against", against_at > 0, f"Paragraph {against_at + 1}" if against_at > 0 else "Not found in the body", tried, where=max(against_at, 1)),
        _check("decide", "A decision at the end", decide_at >= 2, "Last paragraph" if decide_at >= 2 else "Looked for in the last paragraph", tried, where=max(len(ps) - 1, 0)),
    ]


# ------------------------------------------------------------------------------------------------ Canvas (M12)

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _luma(hex_: str) -> float:
    rgb = [int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(ink: str, bg: str = "#ffffff") -> float:
    a, b = sorted((_luma(ink), _luma(bg)), reverse=True)
    return round((a + 0.05) / (b + 0.05) * 100) / 100


def canvas(spec: dict) -> list[dict]:
    ink = spec.get("bodyInk", "")
    r = contrast(ink) if isinstance(ink, str) and _HEX.match(ink) else 0.0
    h, gap = int(spec.get("buttonH", 0)), int(spec.get("gap", 0))
    link, err = spec.get("secondary") == "link", bool(spec.get("error"))
    return [
        _check("contrast", "Body text reads at 4.5 : 1", r >= 4.5, f"{r:g} : 1"),
        _check("target", "The button is 24 px tall or more", h >= 24, f"{h} px"),
        _check("grid", f"Spacing sits on the {GRID} px grid", gap % GRID == 0, f"{gap} px"),
        _check("primary", "One primary action", link, "Learn more is a link" if link else "Two buttons look equally important"),
        _check("error", "The email field has an error state", err, "Says what to fix" if err else "A wrong email fails silently"),
    ]


# ------------------------------------------------------------------------------------------------ Talk: the seed pitch (M19)

PITCH_SECS = 180
WPM = 150
CUSTOMERS = {
    "backend": ["club", "clubs", "secretary", "secretaries", "organiser", "organisers"],
    "founder": ["canteen", "canteens", "owner", "owners", "vendor", "vendors"],
    "quant": ["student", "students", "aspirant", "aspirants", "coaching"],
}
_NUMBER = re.compile(r"(₹\s?[\d,.]+\s?(?:lakh|crore|k)?|\b[\d,.]+\s?(?:%|crore|lakh|million|colleges|clubs|campuses|canteens|students|aspirants|users|players|orders|takers)\b)", re.I)
_ASK = re.compile(r"\b(raising|raise|looking for|asking for|we want|our ask)\b[^.]*", re.I)
_MONEY = re.compile(r"₹\s?[\d,.]+\s?(?:lakh|crore|k)?", re.I)


def _mmss(s: int) -> str:
    return f"{s // 60}:{s % 60:02d}"


def pitch(goal: str, said: str, answers: list[str]) -> list[dict]:
    low = said.lower()
    hits = [(m.start(), w) for w in CUSTOMERS.get(goal, CUSTOMERS["backend"]) if (m := re.search(rf"\b{re.escape(w)}\b", low))]
    cust = min(hits)[1] if hits else None
    nums = [m.group(0).strip() for m in _NUMBER.finditer(said)]
    market = next((n for n in nums if re.search(r"crore|lakh|million|colleges|campuses|aspirants|takers", n, re.I)), nums[0] if nums else None)
    ask = _ASK.search(said)
    money = _MONEY.search(ask.group(0)).group(0) if ask and _MONEY.search(ask.group(0)) else None
    n = words(said)
    secs = round(n / WPM * 60)
    real = sum(1 for a in answers if words(a) >= 8)
    return [
        _check("time", "Under three minutes, said aloud", secs <= PITCH_SECS and n >= 40,
               f"{n} words is too short to pitch" if n < 40 else f"{_mmss(secs)} at {WPM} words a minute"),
        _check("cust", "Names who pays", cust is not None, f"“{cust}”" if cust else "No customer named"),
        _check("market", "A number for the market", market is not None, f"“{market}”" if market else "No number for the market"),
        _check("ask", "Makes an ask", money is not None, f"“{money}”" if money else "An ask with no amount" if ask else "No ask"),
        _check("answers", "Answers every question", len(answers) >= 4 and real == 4, f"{real} of 4 answered in a sentence or more", bool(answers)),
    ]


# ------------------------------------------------------------------------------------------------ Sheet (M16)

SHEET_ROWS = 15
_FIXED_ADDR = {"A1", "B1", "C1", "A2", "A3", "A4", "A5", "A7", "B7", "C7", "A8", "C8", "A9", "C9", "A10", "C10", "A11", "C11", "A12", "C12", "A14"}
OUT_ROWS = {"margin": 8, "life": 9, "ltv": 10, "payback": 11, "ratio": 12}
OUT_LABEL = {"margin": "Margin a month", "life": "Months a customer stays", "ltv": "Lifetime value",
             "payback": "Months to earn it back", "ratio": "Lifetime value ÷ cost"}
_NUMERIC = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?", re.I)
_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?%?)|([A-Z]+\d+)|([+\-*/()]))")


class _Err(Exception):
    def __init__(self, code: str):
        self.code = code


def _lex(src: str):
    s = src.replace("×", "*").replace("x", "*").replace("÷", "/").replace("−", "-").replace(",", "").replace("₹", "").upper()
    out, i = [], 0
    while i < len(s):
        if s[i] == " ":
            i += 1
            continue
        m = _TOKEN.match(s, i)
        if not m:
            return None
        num, ref, op = m.groups()
        out.append(("num", float(num[:-1]) / 100 if num.endswith("%") else float(num)) if num else ("ref", ref) if ref else ("op", op))
        i = m.end()
    return out


def evaluate(cells: dict[str, str]) -> dict[str, object]:
    """Every cell's value from what was typed: a number, text, or an {'err': code}. Formulas are worked out here."""
    out: dict[str, object] = {}
    busy: set[str] = set()

    def get(a: str):
        if a in out:
            return out[a]
        if a in _FIXED_ADDR:
            return "label"  # a label cell is text, so a formula that reads it is #VALUE!, as in the browser
        m = re.fullmatch(r"([A-D])(\d+)", a)
        if not m or not 1 <= int(m.group(2)) <= SHEET_ROWS:
            return {"err": "#REF!"}
        if a in busy:
            return {"err": "#CYCLE!"}
        busy.add(a)
        v = one(cells.get(a, ""))
        busy.discard(a)
        out[a] = v
        return v

    def one(raw: str):
        s = (raw or "").strip()
        if not s:
            return ""
        if not s.startswith("="):
            t = re.sub(r"[₹,%\s]", "", s).replace("−", "-")
            return float(t) if t and _NUMERIC.fullmatch(t) else s
        toks = _lex(s[1:])
        if not toks:
            return {"err": "#ERROR!"}
        pos = [0]

        def atom() -> float:
            if pos[0] >= len(toks):
                raise _Err("#ERROR!")
            kind, v = toks[pos[0]]
            pos[0] += 1
            if kind == "num":
                return v
            if kind == "ref":
                got = get(v)
                if isinstance(got, dict):
                    raise _Err(got["err"])
                if got == "":
                    return 0.0
                if not isinstance(got, float):
                    raise _Err("#VALUE!")
                return got
            if v == "-":
                return -atom()
            if v == "+":
                return atom()
            if v == "(":
                r = total()
                if pos[0] >= len(toks) or toks[pos[0]] != ("op", ")"):
                    raise _Err("#ERROR!")
                pos[0] += 1
                return r
            raise _Err("#ERROR!")

        def prod() -> float:
            v = atom()
            while pos[0] < len(toks) and toks[pos[0]][0] == "op" and toks[pos[0]][1] in "*/":
                op = toks[pos[0]][1]
                pos[0] += 1
                r = atom()
                if op == "/" and r == 0:
                    raise _Err("#DIV/0!")
                v = v * r if op == "*" else v / r
            return v

        def total() -> float:
            v = prod()
            while pos[0] < len(toks) and toks[pos[0]][0] == "op" and toks[pos[0]][1] in "+-":
                op = toks[pos[0]][1]
                pos[0] += 1
                v = v + prod() if op == "+" else v - prod()
            return v

        try:
            r = total()
            return {"err": "#ERROR!"} if pos[0] != len(toks) else r
        except _Err as e:
            return {"err": e.code}

    for row in range(1, SHEET_ROWS + 1):
        for col in "ABCD":
            get(f"{col}{row}")
    return out


def _n(v) -> float:
    return v if isinstance(v, float) else math.nan


def sheet_truth(price: float, cost: float, cac: float, churn: float) -> dict[str, float]:
    margin = price - cost
    life = 100 / churn if churn > 0 else math.inf
    ltv = margin * life
    return {"margin": margin, "life": life, "ltv": ltv, "payback": cac / margin if margin > 0 else math.inf,
            "ratio": ltv / cac if cac else math.nan}


def _close(got: float, want: float) -> bool:
    return math.isfinite(want) and abs(got - want) <= max(0.05, abs(want) * 0.01)


def _fmt(n: float) -> str:
    if not math.isfinite(n):
        return "never"
    return f"{round(n * 10) / 10:,.1f}".rstrip("0").rstrip(".")


def sheet(cells: dict[str, str]) -> list[dict]:
    vals = evaluate(cells)
    t = sheet_truth(_n(vals.get("B2")), _n(vals.get("B3")), _n(vals.get("B4")), _n(vals.get("B5")))
    outs = []
    for k, row in OUT_ROWS.items():
        at = f"B{row}"
        got, typed = vals.get(at), (cells.get(at) or "").strip()
        ok = isinstance(got, float) and _close(got, t[k])
        note = ("A formula, so it follows your inputs" if typed.startswith("=") else "") if ok else (
            "Empty" if not typed else got["err"] if isinstance(got, dict) else f"Works out to {_fmt(t[k])}")
        outs.append(_check(k, OUT_LABEL[k], ok, note, bool(typed) or ok, at=at))
    why = sum(1 for r in range(2, 6) if words(cells.get(f"C{r}") or "") >= 3)
    verdict = (cells.get("B14") or "").strip().lower()
    said = True if re.match(r"^(yes|y|worth it|true)\b", verdict) else False if re.match(r"^(no|n|not|false)\b", verdict) else None
    want = t["ratio"] >= 3 and t["payback"] <= 12
    return [*outs,
            _check("why", "Every assumption has a reason", why == 4, "" if why == 4 else f"{4 - why} without a reason (3 words or more)", why > 0, at="C2"),
            _check("verdict", "The verdict follows the numbers", said == want,
                   "Yes or No" if said is None else "" if said == want else
                   f"At {_fmt(t['ratio'])}× and {_fmt(t['payback'])} months, it’s a {'yes' if want else 'no'}", said is not None, at="B14")]
