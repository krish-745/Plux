"""Code checks (plan §2.3): no tokens, well under 100 ms per item. They run before any judge sees an item.

Every check returns reason codes; an empty list means the item passed. The codes name the G2 mutant they catch.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import operator
import random
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any

from app.qgen.config import BANDS, DEFAULT, TYPES, QgenConfig
from app.qgen.context import PII, ContextPack, _local_terms
from app.qgen.schema import BLOOM

LETTERS = "ABCDEFGH"


# ---------------- normalising ----------------

def norm(s: str | None) -> str:
    s = (s or "").lower()
    s = re.sub(r"[`*_#>~]|\$", "", s)
    s = re.sub(r"[^\w\s.%+\-/=^()']", " ", s)   # primes stay: a'b' and a''b'' are different answers
    return re.sub(r"\s+", " ", s).strip(" .")


def item_hash(item: dict) -> str:
    core = {k: item.get(k) for k in ("type", "stem", "options", "key")}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]


# ---------------- safe numeric evaluation (the SymPy step of the plan, without a new dependency) ----------------

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FN: dict[str, Callable[..., float]] = {
    n: getattr(math, n) for n in ("sqrt", "log", "log10", "log2", "exp", "sin", "cos", "tan", "asin", "acos", "atan",
                                  "atan2", "radians", "degrees", "floor", "ceil", "comb", "perm", "hypot")}
_FN.update({"abs": abs, "round": round, "min": min, "max": max, "factorial": math.factorial, "ln": math.log})
_NAMES = {"pi": math.pi, "e": math.e}


class UnsafeExpr(ValueError):
    pass


def safe_eval(expr: str) -> float:
    """Arithmetic and a few math functions only. No names, attributes, subscripts or comprehensions."""
    if len(expr) > 300:
        raise UnsafeExpr("expression too long")
    tree = ast.parse(expr.replace("^", "**"), mode="eval")

    def ev(n: ast.AST) -> Any:
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 64 or abs(a) > 1e6):
                raise UnsafeExpr("power too large")
            return _BIN[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UN:
            return _UN[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Name) and n.id in _NAMES:
            return _NAMES[n.id]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FN and not n.keywords:
            args = [ev(a) for a in n.args]
            if n.func.id in ("factorial", "comb", "perm") and any(abs(a) > 500 for a in args):
                raise UnsafeExpr("argument too large")
            return _FN[n.func.id](*args)
        raise UnsafeExpr(f"not allowed: {type(n).__name__}")

    out = ev(tree)
    if not isinstance(out, (int, float)) or isinstance(out, bool) or not math.isfinite(out):
        raise UnsafeExpr("not a finite number")
    return float(out)


def close(a: float, b: float, tol: float | None, rel: float = 1e-6) -> bool:
    if tol is not None and tol > 0:
        return abs(a - b) <= tol + 1e-12
    return math.isclose(a, b, rel_tol=rel, abs_tol=1e-9)


# ---------------- fuzzy quote match ----------------

def quote_score(quote: str, text: str) -> float:
    """Best similarity of `quote` to any window of `text` the same length (1.0 when it occurs verbatim)."""
    q, t = norm(quote), norm(text)
    if not q:
        return 0.0
    if q in t:
        return 1.0
    n = len(q)
    if n > len(t):
        return SequenceMatcher(None, q, t).ratio()
    best, step = 0.0, max(1, n // 8)
    for i in range(0, len(t) - n + 1, step):
        r = SequenceMatcher(None, q, t[i:i + n]).ratio()
        if r > best:
            best = r
            if best >= 0.99:
                break
    # refine around the best coarse window
    return best


# ---------------- the checks ----------------

@dataclass
class CheckResult:
    reasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.reasons


def check_shape(item: Any) -> list[str]:
    if not isinstance(item, dict):
        return ["schema"]
    need = {"type": str, "stem": str, "options": list, "key": dict, "solution_steps": list, "source_spans": list,
            "bloom": str, "target_band": str}
    bad = [k for k, t in need.items() if not isinstance(item.get(k), t)]
    if bad:
        return ["schema"]
    if item["type"] not in TYPES or item["bloom"] not in BLOOM or item["target_band"] not in BANDS:
        return ["schema"]
    if not item["stem"].strip() or not item["solution_steps"]:
        return ["schema"]
    for o in item["options"]:
        if not isinstance(o, dict) or not isinstance(o.get("text"), str) or not isinstance(o.get("is_key"), bool):
            return ["schema"]
    return []


def check_key(item: dict) -> list[str]:
    t, opts, key = item["type"], item["options"], item["key"]
    out: list[str] = []
    nkeys = sum(1 for o in opts if o["is_key"])
    if t in ("mcq_single", "mcq_multi"):
        if not 3 <= len(opts) <= 6:
            out.append("option_count")
        if t == "mcq_single" and nkeys != 1:
            out.append("two_keys" if nkeys > 1 else "no_key")
        if t == "mcq_multi" and not 1 <= nkeys < len(opts):
            out.append("no_key" if nkeys == 0 else "all_keys")
        if any(not (o.get("misconception") or "").strip() for o in opts if not o["is_key"]):
            out.append("unnamed_misconception")
    elif t == "numeric":
        if opts:
            out.append("options_on_numeric")
        if not isinstance(key.get("value"), (int, float)):
            out.append("no_key")
        if not (key.get("unit") or "").strip():
            out.append("units_dropped")
    elif t == "code_trace":
        if not opts and not (key.get("text") or "").strip():
            out.append("no_key")
        if opts and nkeys != 1:
            out.append("two_keys" if nkeys > 1 else "no_key")
    return out


def check_options(item: dict) -> list[str]:
    opts = [norm(o["text"]) for o in item["options"]]
    raw = [" ".join(o["text"].lower().split()) for o in item["options"]]   # code options keep * [ ] ( )
    out: list[str] = []
    if len(set(raw)) != len(raw):
        out.append("duplicate_options")
    # the giveaway is an option built from others ("A and B", "both 2 and 4"); one option merely containing another
    # ("height" / "slant height") is normal and not flagged
    for i, a in enumerate(opts):
        inside = [b for j, b in enumerate(opts) if i != j and b and re.search(rf"(?<!\w){re.escape(b)}(?!\w)", a)]
        if len(inside) >= 2 and re.search(r"\b(and|or|both|all)\b|&", a):
            out.append("substring_option")
            break
    if item["type"] == "mcq_single" and len(opts) >= 3:
        keys = [len(o["text"].strip()) for o in item["options"] if o["is_key"]]
        others = [len(o["text"].strip()) for o in item["options"] if not o["is_key"]]
        if keys and others and keys[0] > max(others) and keys[0] >= 1.25 * (sum(others) / len(others)):
            out.append("longest_is_key")
    return out


def check_spans(item: dict, pack: ContextPack, cfg: QgenConfig = DEFAULT) -> list[str]:
    spans = item["source_spans"]
    if not spans:
        return ["no_source"]
    for s in spans:
        ch = pack.chunk(str(s.get("chunk_id", "")))
        if ch is None:
            return ["unknown_chunk"]
        if quote_score(str(s.get("quote", "")), ch.text) < cfg.quote_match:
            return ["quote_not_in_source"]
    return []


def check_numeric(item: dict, cfg: QgenConfig = DEFAULT) -> tuple[list[str], list[str]]:
    if item["type"] != "numeric":
        return [], []
    expr, key = item.get("check_expr"), item["key"]
    if not expr:
        return [], ["no_check_expr"]
    try:
        got = safe_eval(expr)
    except (UnsafeExpr, SyntaxError, ValueError, ZeroDivisionError, OverflowError, TypeError) as e:
        return ["check_expr_invalid"], [str(e)[:80]]
    if not isinstance(key.get("value"), (int, float)):
        return ["no_key"], []
    if not close(got, float(key["value"]), key.get("tolerance"), cfg.numeric_rel_tol):
        return ["wrong_key"], [f"check_expr={got:g} key={key['value']}"]
    return [], []


def key_texts(item: dict) -> list[str]:
    if item["options"]:
        return [o["text"] for o in item["options"] if o["is_key"]]
    k = item["key"]
    return [k["text"]] if k.get("text") else []


HINT = re.compile(r"\b(hint|the (correct )?answer is|answer\s*:|ans\s*:|correct option is)\b", re.I)


def check_leak(item: dict) -> list[str]:
    if HINT.search(item["stem"]):
        return ["answer_in_stem"]
    stem = norm(item["stem"])
    for k in key_texts(item):
        nk = norm(k)
        # Short keys ("Front view", "Phase B", "30 mm") are often named or given in the stem as data, so only a
        # copied phrase of 4+ words counts. Measured on 1,173 earlier derived MCQs: shorter rules were all false hits.
        if len(nk.split()) >= 4 and not re.fullmatch(r"[\d\s.,%+\-/^()]+\w{0,4}", nk) \
                and re.search(rf"(?<!\w){re.escape(nk)}(?!\w)", stem):
            return ["answer_in_stem"]
    return []


def check_anonymity(item: dict, terms: list[str] | None = None) -> list[str]:
    text = " ".join([item["stem"], *(o["text"] for o in item["options"]), *item["solution_steps"]])
    if any(p.search(text) for p, _ in PII):
        return ["pii"]
    for t in terms if terms is not None else _local_terms():
        if t and re.search(re.escape(t), text, re.I):
            return ["anonymity"]
    return []


def check_licence(item: dict, pack: ContextPack, cfg: QgenConfig = DEFAULT) -> list[str]:
    for s in item["source_spans"]:
        ch = pack.chunk(str(s.get("chunk_id", "")))
        if ch and ch.lane == "external" and ch.licence_status not in cfg.licence_ok:
            return ["licence"]
    return []


# ---------------- near-duplicates ----------------

def shingles(s: str, k: int = 4) -> set[str]:
    w = norm(s).split()
    return {" ".join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def item_text(item: dict) -> str:
    return " ".join([item["stem"], *(o["text"] for o in item.get("options") or [])])


def near_duplicate(item: dict, others: Sequence[str], cfg: QgenConfig = DEFAULT,
                   embed: Callable[[list[str]], list[list[float]] | None] | None = None) -> float:
    """Highest similarity to any text in `others`: embedding cosine when `embed` works, else 4-gram Jaccard
    (whose scale is lower, so the bar is scaled down to 0.6 of the cosine bar)."""
    if not others:
        return 0.0
    text = item_text(item)
    if embed is not None:
        vecs = embed([text, *others])
        if vecs and len(vecs) == len(others) + 1:
            return max(cosine(vecs[0], v) for v in vecs[1:])
    mine = shingles(text)
    return max(jaccard(mine, shingles(o)) for o in others) / 0.6


# ---------------- everything, in order ----------------

def run_all(item: Any, pack: ContextPack, cfg: QgenConfig = DEFAULT, pool_texts: Sequence[str] = (),
            pyq_texts: Sequence[str] = (), embed: Callable | None = None,
            terms: list[str] | None = None) -> CheckResult:
    r = CheckResult(check_shape(item))
    if not r.ok:
        return r
    r.reasons += check_key(item)
    r.reasons += check_options(item)
    r.reasons += check_spans(item, pack, cfg)
    bad, notes = check_numeric(item, cfg)
    r.reasons += bad
    r.notes += notes
    r.reasons += check_leak(item)
    r.reasons += check_anonymity(item, terms)
    r.reasons += check_licence(item, pack, cfg)
    if not r.reasons:
        sim = near_duplicate(item, [*pool_texts, *pyq_texts], cfg, embed)
        if sim >= cfg.near_duplicate:
            r.reasons.append("near_duplicate")
            r.notes.append(f"similarity {sim:.2f}")
    r.reasons = list(dict.fromkeys(r.reasons))
    return r


# ---------------- what judges see ----------------

def shuffle_options(item: dict, seed: int) -> dict:
    """Code owns the order the student sees. Seeded by the item, so a re-run gives the same order."""
    out = json.loads(json.dumps(item))
    rng = random.Random(f"{seed}:{item_hash(item)}")
    rng.shuffle(out["options"])
    return out


def permute(n: int, seed: str) -> list[int]:
    idx = list(range(n))
    random.Random(seed).shuffle(idx)
    return idx


AUTHORITY = re.compile(r"^\s*\(?\s*(from|source:|taken from|as asked in)\s+(an?|the)?\s*[^.:\n]{0,60}"
                       r"(exam|paper|test|quiz|textbook|book|professor|expert)s?\b[^.:\n]{0,30}[.:)\]]*\s*", re.I)


def plain(text: str) -> str:
    """One plain format before judging: no markdown flourishes, emoji, or authority lead-ins (plan §2.4)."""
    t = AUTHORITY.sub("", text or "")
    t = re.sub(r"[*_`#]+", "", t)
    t = re.sub(r"[\U0001F300-\U0001FAFF☀-➿]", "", t)
    return re.sub(r"[ \t]+", " ", t).strip()


def render(item: dict, order: list[int] | None = None, *, with_key: bool = False, with_solution: bool = False,
           with_spans: bool = True) -> tuple[str, list[int]]:
    """The item as a judge or solver sees it, options lettered in `order`. Never the generator's rationale."""
    opts = item.get("options") or []
    order = order if order is not None else list(range(len(opts)))
    lines = [f"Type: {item['type']}", f"Stem: {plain(item['stem'])}"]
    for li, oi in enumerate(order):
        lines.append(f"{LETTERS[li]}. {plain(opts[oi]['text'])}")
    if item["type"] == "numeric":
        lines.append("Answer with a number and its unit.")
    if with_spans:
        lines.append("Quoted source spans:")
        lines += [f"- [{s['chunk_id']}] \"{s['quote']}\"" for s in item["source_spans"]]
    if with_key:
        if opts:
            keys = [LETTERS[li] for li, oi in enumerate(order) if opts[oi]["is_key"]]
            lines.append("Key: " + ", ".join(keys))
            for li, oi in enumerate(order):
                if not opts[oi]["is_key"]:
                    lines.append(f"Named misconception for {LETTERS[li]}: {plain(opts[oi].get('misconception', ''))}")
        else:
            k = item["key"]
            lines.append(f"Key: {k.get('value') if k.get('value') is not None else k.get('text')}"
                         f"{' ' + k['unit'] if k.get('unit') else ''}"
                         f"{' (tolerance ' + str(k['tolerance']) + ')' if k.get('tolerance') else ''}")
    if with_solution:
        lines.append("Solution steps:")
        lines += [f"{i + 1}. {plain(s)}" for i, s in enumerate(item["solution_steps"])]
    lines.append(f"Target band: {item['target_band']}; Bloom: {item['bloom']}")
    return "\n".join(lines), order
