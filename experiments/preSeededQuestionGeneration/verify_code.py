#!/usr/bin/env python3
"""Track B code-only verifier and shared check adapters (stdlib only).

Reuses `app.qgen.checks` when available on PYTHONPATH (e.g. `PYTHONPATH=.` from repo root),
with identical stdlib fallbacks when executed standalone. Adds:
- Thin True/False adapter (`type="mcq_single"`, `tf=True`, exactly 2 options True/False)
- Mandatory `check_expr` verification for numeric items
- Sandboxed `python3` and `node` (with zero-dependency fake DOM stub) snippet execution with timeouts
- Track B reference, licence gate, and attribution verification
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import operator
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlparse
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Callable, Sequence

HERE = Path(__file__).resolve().parent
CONFIG_DIR = HERE / "config"

try:
    from app.qgen import checks as _aq_checks  # type: ignore

    norm = _aq_checks.norm
    item_hash = _aq_checks.item_hash
    safe_eval = _aq_checks.safe_eval
    UnsafeExpr = _aq_checks.UnsafeExpr
    close = _aq_checks.close
    quote_score = _aq_checks.quote_score
    check_shape_base = _aq_checks.check_shape
    check_key_base = _aq_checks.check_key
    check_options = _aq_checks.check_options
    check_leak = _aq_checks.check_leak
    check_numeric_base = _aq_checks.check_numeric
    near_duplicate = _aq_checks.near_duplicate
    shuffle_options = _aq_checks.shuffle_options
    permute = _aq_checks.permute
    LETTERS = _aq_checks.LETTERS
    USING_APP_QGEN = True
except Exception:
    import random

    USING_APP_QGEN = False
    LETTERS = "ABCDEFGH"
    _BANDS = ("easy", "medium", "hard")
    _TYPES = ("mcq_single", "mcq_multi", "numeric", "code_trace")
    _BLOOM = ("remember", "understand", "apply", "analyse", "evaluate", "create")

    def norm(s: str | None) -> str:
        s = (s or "").lower()
        s = re.sub(r"[`*_#>~]|\$", "", s)
        s = re.sub(r"[^\w\s.%+\-/=^()']", " ", s)
        return re.sub(r"\s+", " ", s).strip(" .")

    def item_hash(item: dict) -> str:
        core = {k: item.get(k) for k in ("type", "stem", "options", "key")}
        return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]

    _BIN = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}
    _FN: dict[str, Callable[..., float]] = {
        n: getattr(math, n)
        for n in (
            "sqrt", "log", "log10", "log2", "exp", "sin", "cos", "tan",
            "asin", "acos", "atan", "atan2", "radians", "degrees",
            "floor", "ceil", "comb", "perm", "hypot",
        )
    }
    _FN.update({"abs": abs, "round": round, "min": min, "max": max, "factorial": math.factorial, "ln": math.log})
    _NAMES = {"pi": math.pi, "e": math.e}

    class UnsafeExpr(ValueError):
        pass

    def safe_eval(expr: str) -> float:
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

    def quote_score(quote: str, text: str) -> float:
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
            r = SequenceMatcher(None, q, t[i : i + n]).ratio()
            if r > best:
                best = r
                if best >= 0.99:
                    break
        return best

    def check_shape_base(item: Any) -> list[str]:
        if not isinstance(item, dict):
            return ["schema"]
        need = {
            "type": str, "stem": str, "options": list, "key": dict,
            "solution_steps": list, "source_spans": list, "bloom": str, "target_band": str,
        }
        if any(not isinstance(item.get(k), t) for k, t in need.items()):
            return ["schema"]
        if item["type"] not in _TYPES or item["bloom"] not in _BLOOM or item["target_band"] not in _BANDS:
            return ["schema"]
        if not item["stem"].strip() or not item["solution_steps"]:
            return ["schema"]
        for o in item["options"]:
            if not isinstance(o, dict) or not isinstance(o.get("text"), str) or not isinstance(o.get("is_key"), bool):
                return ["schema"]
        return []

    def check_key_base(item: dict) -> list[str]:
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
            if not isinstance(key.get("value"), (int, float)) or isinstance(key.get("value"), bool):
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
        raw = [" ".join(o["text"].lower().split()) for o in item["options"]]
        out: list[str] = []
        if len(set(raw)) != len(raw):
            out.append("duplicate_options")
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

    _HINT = re.compile(r"\b(hint|the (correct )?answer is|answer\s*:|ans\s*:|correct option is)\b", re.I)

    def check_leak(item: dict) -> list[str]:
        if _HINT.search(item["stem"]):
            return ["answer_in_stem"]
        stem = norm(item["stem"])
        ktexts = [o["text"] for o in item["options"] if o["is_key"]] if item["options"] else (
            [item["key"]["text"]] if item["key"].get("text") else []
        )
        for k in ktexts:
            nk = norm(k)
            if (
                len(nk.split()) >= 4
                and not re.fullmatch(r"[\d\s.,%+\-/^()]+\w{0,4}", nk)
                and re.search(rf"(?<!\w){re.escape(nk)}(?!\w)", stem)
            ):
                return ["answer_in_stem"]
        return []

    def check_numeric_base(item: dict) -> tuple[list[str], list[str]]:
        if item["type"] != "numeric":
            return [], []
        expr, key = item.get("check_expr"), item["key"]
        if not expr:
            return [], ["no_check_expr"]
        try:
            got = safe_eval(expr)
        except (UnsafeExpr, SyntaxError, ValueError, ZeroDivisionError, OverflowError, TypeError) as e:
            return ["check_expr_invalid"], [str(e)[:80]]
        if not isinstance(key.get("value"), (int, float)) or isinstance(key.get("value"), bool):
            return ["no_key"], []
        if not close(got, float(key["value"]), key.get("tolerance"), 1e-6):
            return ["wrong_key"], [f"check_expr={got:g} key={key['value']}"]
        return [], []

    def _shingles(s: str, k: int = 4) -> set[str]:
        w = norm(s).split()
        return {" ".join(w[i : i + k]) for i in range(max(1, len(w) - k + 1))}

    def _jaccard(a: set[str], b: set[str]) -> float:
        return len(a & b) / len(a | b) if a and b else 0.0

    def near_duplicate(item: dict, others: Sequence[str], *_args: Any, **_kwargs: Any) -> float:
        if not others:
            return 0.0
        text = " ".join([item["stem"], *(o["text"] for o in item.get("options") or [])])
        mine = _shingles(text)
        return max(_jaccard(mine, _shingles(o)) for o in others) / 0.6

    def shuffle_options(item: dict, seed: int) -> dict:
        out = json.loads(json.dumps(item))
        rng = random.Random(f"{seed}:{item_hash(item)}")
        rng.shuffle(out["options"])
        return out

    def permute(n: int, seed: str) -> list[int]:
        idx = list(range(n))
        random.Random(seed).shuffle(idx)
        return idx


# ---------------- thin adapters ----------------

VALID_LEVELS = (3, 5, 7, 10)
LEVEL_TO_BAND = {3: "easy", 5: "medium", 7: "medium", 10: "hard"}
MSQ_LEVELS = (7, 10)

PII_PATTERNS = [
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)"),
    re.compile(r"\b\d{2}[A-Z]{2,4}\d{3,5}\b"),
    re.compile(r"/Users/"),
    re.compile(r"noreply\.github\.com", re.I),
]

# Pilot mutant #1: solution_steps must never hardcode option letters because code shuffles options.
OPTION_LETTER_REF = re.compile(
    r"\boption\s+[A-H]\b|\([A-H]\s+is\s+(?:correct|wrong|false|true)\b|\b[A-H]\s+is\s+(?:correct|wrong|incorrect)\b",
    re.I,
)


def check_solution_option_letters(item: dict) -> list[str]:
    if not item.get("options"):
        return []
    steps = " ".join(str(s) for s in item.get("solution_steps") or [])
    if OPTION_LETTER_REF.search(steps):
        return ["hardcoded_option_letter"]
    return []


def is_true_false(item: dict) -> bool:
    if item.get("tf") is True:
        return True
    opts = item.get("options") or []
    if item.get("type") == "mcq_single" and len(opts) == 2:
        labels = {o.get("text", "").strip().lower() for o in opts if isinstance(o, dict)}
        return labels == {"true", "false"}
    return False


def check_key_adapted(item: dict) -> list[str]:
    """Wraps app.qgen.checks.check_key with True/False 2-option support and level-gated MSQ."""
    if is_true_false(item):
        out: list[str] = []
        opts = item.get("options") or []
        if item.get("type") != "mcq_single":
            out.append("tf_wrong_type")
        if len(opts) != 2:
            out.append("tf_option_count")
        labels = {o.get("text", "").strip().lower() for o in opts if isinstance(o, dict)}
        if labels != {"true", "false"}:
            out.append("tf_option_labels")
        nkeys = sum(1 for o in opts if o.get("is_key"))
        if nkeys != 1:
            out.append("two_keys" if nkeys > 1 else "no_key")
        if any(not (o.get("misconception") or "").strip() for o in opts if not o.get("is_key")):
            out.append("unnamed_misconception")
        return out

    reasons = list(check_key_base(item))
    if item.get("type") == "mcq_multi":
        level = item.get("level")
        if level is not None and level not in MSQ_LEVELS:
            reasons.append("msq_level_disallowed")
    return reasons


def check_numeric_mandatory(item: dict) -> tuple[list[str], list[str]]:
    """Numeric items MUST include check_expr so code recomputes key.value."""
    if item.get("type") != "numeric":
        return [], []
    if not (item.get("check_expr") or "").strip():
        return ["missing_check_expr"], ["numeric item requires check_expr"]
    return check_numeric_base(item)


def check_level_band(item: dict) -> list[str]:
    level = item.get("level")
    if level is None:
        return []
    if level not in VALID_LEVELS:
        return ["invalid_level"]
    if item.get("target_band") != LEVEL_TO_BAND[level]:
        return ["level_band_mismatch"]
    return []


def check_anonymity_text(item: dict, extra_terms: Sequence[str] = ()) -> list[str]:
    parts = [
        str(item.get("stem") or ""),
        str(item.get("code") or ""),
        *(str(o.get("text") or "") for o in item.get("options") or []),
        *(str(s) for s in item.get("solution_steps") or []),
    ]
    blob = " ".join(parts)
    if any(p.search(blob) for p in PII_PATTERNS):
        return ["anonymity"]
    for t in extra_terms:
        if t and re.search(re.escape(t), blob, re.I):
            return ["anonymity"]
    return []


# ---------------- sandboxed code runners (Track B) ----------------

FAKE_DOM_PREAMBLE = r"""
// Minimal zero-dependency DOM + EventTarget stub for Node.js verification.
class Event {
  constructor(type, init = {}) {
    this.type = String(type);
    this.bubbles = Boolean(init.bubbles);
    this.cancelable = Boolean(init.cancelable);
    this.defaultPrevented = false;
    this._stopProp = false;
    this._stopImm = false;
    this.target = null;
    this.currentTarget = null;
    this.eventPhase = 0; // 0 NONE, 1 CAPTURING, 2 AT_TARGET, 3 BUBBLING
  }
  preventDefault() { if (this.cancelable) this.defaultPrevented = true; }
  stopPropagation() { this._stopProp = true; }
  stopImmediatePropagation() { this._stopProp = true; this._stopImm = true; }
}
globalThis.Event = Event;

class ClassList {
  constructor(el) { this._el = el; }
  _arr() { return (this._el.className || "").trim().split(/\s+/).filter(Boolean); }
  _save(a) { this._el.className = a.join(" "); }
  add(...cs) { const s = new Set(this._arr()); cs.forEach(c => s.add(c)); this._save([...s]); }
  remove(...cs) { const s = new Set(this._arr()); cs.forEach(c => s.delete(c)); this._save([...s]); }
  contains(c) { return this._arr().includes(c); }
  toggle(c) { if (this.contains(c)) { this.remove(c); return false; } this.add(c); return true; }
  get length() { return this._arr().length; }
}

class Node {
  constructor(nodeType, nodeName) {
    this.nodeType = nodeType;
    this.nodeName = nodeName;
    this.parentNode = null;
    this.childNodes = [];
    this._listeners = [];
  }
  get children() { return this.childNodes.filter(n => n.nodeType === 1); }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes[this.childNodes.length - 1] || null; }
  get firstElementChild() { return this.children[0] || null; }
  get lastElementChild() { const c = this.children; return c[c.length - 1] || null; }
  get nextSibling() {
    if (!this.parentNode) return null;
    const i = this.parentNode.childNodes.indexOf(this);
    return this.parentNode.childNodes[i + 1] || null;
  }
  get textContent() {
    if (this.nodeType === 3) return this.data;
    return this.childNodes.map(c => c.textContent).join("");
  }
  set textContent(v) {
    if (this.nodeType === 3) { this.data = String(v); return; }
    this.childNodes.forEach(c => { c.parentNode = null; });
    this.childNodes = [];
    if (v !== "" && v !== null && v !== undefined) {
      this.appendChild(new TextNode(String(v)));
    }
  }
  appendChild(child) {
    if (child.nodeType === 11) { // DocumentFragment
      const items = [...child.childNodes];
      for (const item of items) this.appendChild(item);
      return child;
    }
    if (child.parentNode) child.parentNode.removeChild(child);
    child.parentNode = this;
    this.childNodes.push(child);
    return child;
  }
  append(...nodes) {
    for (const n of nodes) {
      this.appendChild(typeof n === "string" ? new TextNode(n) : n);
    }
  }
  insertBefore(newNode, refNode) {
    if (!refNode) return this.appendChild(newNode);
    if (newNode.nodeType === 11) {
      const items = [...newNode.childNodes];
      for (const item of items) this.insertBefore(item, refNode);
      return newNode;
    }
    const idx = this.childNodes.indexOf(refNode);
    if (idx === -1) throw new Error("Reference node not found");
    if (newNode.parentNode) newNode.parentNode.removeChild(newNode);
    newNode.parentNode = this;
    this.childNodes.splice(idx, 0, newNode);
    return newNode;
  }
  removeChild(child) {
    const idx = this.childNodes.indexOf(child);
    if (idx === -1) throw new Error("Child not found");
    this.childNodes.splice(idx, 1);
    child.parentNode = null;
    return child;
  }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  cloneNode(deep = false) {
    let copy;
    if (this.nodeType === 3) copy = new TextNode(this.data);
    else if (this.nodeType === 11) copy = new DocumentFragment();
    else {
      copy = new Element(this.tagName.toLowerCase());
      copy.id = this.id;
      copy.className = this.className;
      copy.attributes = { ...this.attributes };
    }
    if (deep) {
      for (const c of this.childNodes) copy.appendChild(c.cloneNode(true));
    }
    return copy;
  }
  addEventListener(type, fn, opts = false) {
    const capture = typeof opts === "boolean" ? opts : Boolean(opts && opts.capture);
    const once = typeof opts === "object" && Boolean(opts && opts.once);
    const exists = this._listeners.some(l => l.type === type && l.fn === fn && l.capture === capture);
    if (!exists) this._listeners.push({ type, fn, capture, once });
  }
  removeEventListener(type, fn, opts = false) {
    const capture = typeof opts === "boolean" ? opts : Boolean(opts && opts.capture);
    this._listeners = this._listeners.filter(l => !(l.type === type && l.fn === fn && l.capture === capture));
  }
  _invoke(event, phase, wantCapture) {
    event.currentTarget = this;
    event.eventPhase = phase;
    const snap = [...this._listeners];
    for (const l of snap) {
      if (event._stopImm) break;
      if (l.type !== event.type) continue;
      if (phase !== 2 && l.capture !== wantCapture) continue;
      if (l.once) this.removeEventListener(l.type, l.fn, l.capture);
      l.fn.call(this, event);
    }
  }
  dispatchEvent(event) {
    event.target = this;
    const path = [];
    for (let p = this.parentNode; p; p = p.parentNode) path.unshift(p);
    // Capture phase
    for (const anc of path) {
      if (event._stopProp) break;
      anc._invoke(event, 1, true);
    }
    // Target phase
    if (!event._stopProp) this._invoke(event, 2, false);
    // Bubble phase
    if (event.bubbles) {
      for (let i = path.length - 1; i >= 0; i--) {
        if (event._stopProp) break;
        path[i]._invoke(event, 3, false);
      }
    }
    event.currentTarget = null;
    event.eventPhase = 0;
    return !event.defaultPrevented;
  }
}

class TextNode extends Node {
  constructor(data) { super(3, "#text"); this.data = String(data); }
}

class DocumentFragment extends Node {
  constructor() { super(11, "#document-fragment"); }
}

function _matchesSimple(el, sel) {
  sel = sel.trim();
  if (sel === "*") return true;
  if (sel.startsWith("#")) return el.id === sel.slice(1);
  if (sel.startsWith(".")) return el.classList.contains(sel.slice(1));
  const m = sel.match(/^([a-z0-9-]+)?(?:#([a-z0-9_-]+))?(?:\.([a-z0-9_-]+))?$/i);
  if (!m) return false;
  if (m[1] && el.tagName.toLowerCase() !== m[1].toLowerCase()) return false;
  if (m[2] && el.id !== m[2]) return false;
  if (m[3] && !el.classList.contains(m[3])) return false;
  return true;
}

class Element extends Node {
  constructor(tag) {
    super(1, tag.toUpperCase());
    this.tagName = tag.toUpperCase();
    this.id = "";
    this.className = "";
    this.attributes = {};
    this.classList = new ClassList(this);
  }
  setAttribute(k, v) {
    this.attributes[k] = String(v);
    if (k === "id") this.id = String(v);
    if (k === "class") this.className = String(v);
  }
  getAttribute(k) {
    if (k === "id") return this.id || null;
    if (k === "class") return this.className || null;
    return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null;
  }
  matches(sel) { return _matchesSimple(this, sel); }
  closest(sel) {
    for (let cur = this; cur && cur.nodeType === 1; cur = cur.parentNode) {
      if (cur.matches(sel)) return cur;
    }
    return null;
  }
  querySelectorAll(sel) {
    const out = [];
    const walk = (n) => {
      for (const c of n.children) {
        if (_matchesSimple(c, sel)) out.push(c);
        walk(c);
      }
    };
    walk(this);
    return out;
  }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  getElementsByTagName(tag) {
    const t = tag.toUpperCase();
    const out = [];
    const walk = (n) => {
      for (const c of n.children) {
        if (t === "*" || c.tagName === t) out.push(c);
        walk(c);
      }
    };
    walk(this);
    return out;
  }
  click() { this.dispatchEvent(new Event("click", { bubbles: true, cancelable: true })); }
}

class Document extends Node {
  constructor() {
    super(9, "#document");
    this.body = new Element("body");
    this.appendChild(this.body);
  }
  createElement(tag) { return new Element(tag); }
  createTextNode(text) { return new TextNode(text); }
  createDocumentFragment() { return new DocumentFragment(); }
  getElementById(id) { return this.body.querySelector("#" + id); }
  querySelector(sel) { return this.body.querySelector(sel); }
  querySelectorAll(sel) { return this.body.querySelectorAll(sel); }
  getElementsByTagName(tag) { return this.body.getElementsByTagName(tag); }
}

globalThis.document = new Document();
"""


def run_code_snippet(code: str, lang: str, timeout: float = 5.0) -> tuple[bool, str]:
    """Execute Python or Node (with optional DOM stub) in a temp dir with timeout."""
    with tempfile.TemporaryDirectory(prefix="qgen_verify_") as tmp:
        tmp_path = Path(tmp)
        if lang == "python":
            script = tmp_path / "snippet.py"
            script.write_text(code, encoding="utf-8")
            cmd = [sys.executable, str(script)]
        elif lang in ("js", "js_dom"):
            script = tmp_path / "snippet.js"
            full_code = (FAKE_DOM_PREAMBLE + "\n" + code) if lang == "js_dom" else code
            script.write_text(full_code, encoding="utf-8")
            cmd = ["node", str(script)]
        else:
            return False, f"unsupported code_lang: {lang}"
        try:
            proc = subprocess.run(
                cmd,
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False, "timeout"
        except FileNotFoundError as e:
            return False, f"runner_missing: {e}"
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip().splitlines()
            return False, f"exit {proc.returncode}: {err[-1] if err else ''}"
        return True, proc.stdout.strip()


def check_code_execution(item: dict, timeout: float = 5.0) -> tuple[list[str], list[str]]:
    """Run code snippet if expected_output or key_source == 'code_stdout' is present."""
    code = item.get("code")
    lang = item.get("code_lang")
    expected = item.get("expected_output")
    if not code or not lang:
        if item.get("key_source") == "code_stdout":
            return ["missing_code_snippet"], []
        return [], []
    if expected is None and item.get("key_source") != "code_stdout":
        return [], []

    ok, out = run_code_snippet(code, lang, timeout=timeout)
    if not ok:
        return ["code_exec_error"], [out]

    # Compare against expected_output if provided, else against key
    if expected is not None:
        if out.strip() != str(expected).strip():
            return ["code_output_mismatch"], [f"got={out!r} expected={expected!r}"]
    if item.get("type") == "numeric":
        try:
            got_num = float(out.strip().splitlines()[-1])
        except ValueError:
            return ["code_output_mismatch"], [f"non-numeric stdout: {out!r}"]
        val = item["key"].get("value")
        tol = item["key"].get("tolerance")
        if not isinstance(val, (int, float)) or not close(got_num, float(val), tol):
            return ["code_output_mismatch"], [f"stdout={got_num:g} key={val}"]
    elif item.get("options"):
        keys = [o["text"].strip() for o in item["options"] if o.get("is_key")]
        if expected is None and len(keys) == 1 and norm(out) != norm(keys[0]):
            return ["code_output_mismatch"], [f"stdout={out!r} key={keys[0]!r}"]
    return [], ["code_stdout"]


# ---------------- Track B reference & licence checks ----------------

def load_sources_config() -> dict:
    p = CONFIG_DIR / "sources.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "licence_gate_mode": "open_and_rewrite",
        "allowed_gate_modes": {
            "open_only": ["open"],
            "open_and_rewrite": ["open", "rewrite_of_public", "inspired_by"],
        },
    }


def check_reference(ref: Any, gate_mode: str | None = None) -> list[str]:
    if not isinstance(ref, dict):
        return ["missing_reference"]
    out: list[str] = []
    for k in ("url", "source", "licence", "licence_class", "attribution", "relation"):
        if not str(ref.get(k) or "").strip():
            out.append(f"missing_{k}")
    if out:
        return list(dict.fromkeys(out))

    cfg = load_sources_config()
    mode = gate_mode or cfg.get("licence_gate_mode", "open_and_rewrite")
    allowed_classes = cfg.get("allowed_gate_modes", {}).get(mode, ["open"])
    lc = ref["licence_class"]
    rel = ref["relation"]
    if lc not in allowed_classes:
        out.append("licence_gate_blocked")
    if lc == "rewrite_of_public" and rel == "verbatim":
        out.append("pyq_cannot_be_verbatim")
    if lc == "inspired_by" and rel != "inspired_by":
        out.append("copyrighted_must_be_inspired")
    return out


def reference_citation_status(ref: Any, item: Any = None) -> tuple[str, list[str]]:
    """Return non-blocking citation metadata for a reference.

    Citation verification is deliberately opt-in: generated records remain
    ``unverified`` until a quote and the date it was checked are recorded.
    Exam question references that point only at a domain homepage are weak
    provenance even when their required licence fields are present.
    """
    if not isinstance(ref, dict):
        return "unverified", []
    metadata = item if isinstance(item, dict) else {}
    verified_quote = ref.get("verified_quote", metadata.get("verified_quote"))
    verified_on = ref.get("verified_on", metadata.get("verified_on"))
    status = "verified" if verified_quote is True and str(verified_on or "").strip() else "unverified"
    flags: list[str] = []
    try:
        path = urlparse(str(ref.get("url") or "")).path
    except ValueError:
        path = ""
    if (ref.get("qno") is not None or metadata.get("qno") is not None) and path in ("", "/"):
        flags.append("weak")
    return status, flags


@dataclass
class VerifyResult:
    ok: bool
    reasons: list[str] = field(default_factory=list)
    code_verified: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    citation_status: str = "unverified"
    reference_flags: list[str] = field(default_factory=list)


def verify_track_b_item(
    item: dict,
    reference: dict | None = None,
    *,
    gate_mode: str | None = None,
    pool_texts: Sequence[str] = (),
    source_texts: dict[str, str] | None = None,
    extra_anonymity_terms: Sequence[str] = (),
    timeout: float = 5.0,
) -> VerifyResult:
    """Full code-only verification for Track B (no LLM judge)."""
    ref = reference if reference is not None else item.get("reference")
    reasons: list[str] = []
    verified: list[str] = []
    notes: list[str] = []
    citation_status, reference_flags = reference_citation_status(ref, item)
    if reference_flags:
        notes.extend(f"reference_{flag}" for flag in reference_flags)

    reasons += check_shape_base(item)
    if reasons:
        return VerifyResult(False, reasons, citation_status=citation_status, reference_flags=reference_flags)

    reasons += check_level_band(item)
    reasons += check_key_adapted(item)
    reasons += check_options(item)
    reasons += check_leak(item)
    reasons += check_solution_option_letters(item)
    reasons += check_anonymity_text(item, extra_anonymity_terms)
    reasons += check_reference(ref, gate_mode=gate_mode)

    # Code verification proofs
    if item["type"] == "numeric":
        nbad, nnotes = check_numeric_mandatory(item)
        reasons += nbad
        notes += nnotes
        if not nbad:
            verified.append("safe_eval")

    cbad, cnotes = check_code_execution(item, timeout=timeout)
    reasons += cbad
    if not cbad and "code_stdout" in cnotes:
        verified.append("code_stdout")
    else:
        notes += cnotes

    # Official key match (unchanged/verified PYQ)
    if isinstance(ref, dict) and ref.get("official_key") is not None and item.get("key_source") == "official_key":
        ok_ref = str(ref["official_key"]).strip()
        if item["type"] == "numeric":
            try:
                if close(float(ok_ref), float(item["key"]["value"]), item["key"].get("tolerance")):
                    verified.append("official_key")
                else:
                    reasons.append("official_key_mismatch")
            except (ValueError, TypeError):
                reasons.append("official_key_mismatch")
        elif item.get("options"):
            keys = [o["text"].strip() for o in item["options"] if o.get("is_key")]
            if any(norm(k) == norm(ok_ref) for k in keys):
                verified.append("official_key")
            else:
                reasons.append("official_key_mismatch")

    # Quoted span from open source (e.g. True/False backed by open text)
    if item.get("source_spans") and source_texts is not None:
        all_ok = True
        for s in item["source_spans"]:
            cid = str(s.get("chunk_id") or "")
            q = str(s.get("quote") or "")
            if cid not in source_texts or quote_score(q, source_texts[cid]) < 0.9:
                all_ok = False
                reasons.append("quote_not_in_source")
                break
        if all_ok:
            verified.append("open_source_quote")
    elif item.get("key_source") == "open_source_quote" and item.get("source_spans"):
        # When source_texts are not passed, still require non-empty quote and open licence
        if isinstance(ref, dict) and ref.get("licence_class") == "open":
            verified.append("open_source_quote")
        else:
            reasons.append("quote_requires_open_source")

    if not verified:
        reasons.append("unverifiable_in_track_b")

    if not reasons and pool_texts:
        sim = near_duplicate(item, pool_texts)
        if sim >= 0.92:
            reasons.append("near_duplicate")
            notes.append(f"similarity {sim:.2f}")

    reasons = list(dict.fromkeys(reasons))
    return VerifyResult(
        ok=not reasons,
        reasons=reasons,
        code_verified=verified,
        notes=notes,
        citation_status=citation_status,
        reference_flags=reference_flags,
    )


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Track B code-only verifier")
    ap.add_argument("--input", required=True, help="JSON or JSONL file of Track B candidate items")
    ap.add_argument("--gate", default=None, choices=["open_only", "open_and_rewrite"])
    ap.add_argument("--out", default=None, help="Output JSONL for verified items")
    ap.add_argument("--rejects", default=None, help="Output JSONL for rejected items")
    args = ap.parse_args(argv)

    src = Path(args.input)
    raw_text = src.read_text(encoding="utf-8").strip()
    if src.suffix == ".jsonl":
        items = [json.loads(line) for line in raw_text.splitlines() if line.strip()]
    else:
        parsed = json.loads(raw_text)
        items = parsed["items"] if isinstance(parsed, dict) and "items" in parsed else parsed

    passed, rejected, pool = [], [], []
    citation_counts = {"unverified": 0, "weak": 0}
    for it in items:
        res = verify_track_b_item(it, gate_mode=args.gate, pool_texts=pool)
        if res.citation_status == "unverified":
            citation_counts["unverified"] += 1
        if "weak" in res.reference_flags:
            citation_counts["weak"] += 1
        if res.ok:
            it_out = shuffle_options(it, seed=7) if it.get("options") else it
            passed.append({"item": it_out, "verdicts": {"code_verified": res.code_verified}, "notes": res.notes, "citation_status": res.citation_status, "reference_flags": res.reference_flags})
            pool.append(" ".join([it["stem"], *(o["text"] for o in it.get("options") or [])]))
        else:
            rejected.append({"item": it, "reasons": res.reasons, "notes": res.notes, "citation_status": res.citation_status, "reference_flags": res.reference_flags})

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text("\n".join(json.dumps(r) for r in passed) + ("\n" if passed else ""), encoding="utf-8")
    if args.rejects:
        Path(args.rejects).parent.mkdir(parents=True, exist_ok=True)
        Path(args.rejects).write_text("\n".join(json.dumps(r) for r in rejected) + ("\n" if rejected else ""), encoding="utf-8")

    print(json.dumps({"total": len(items), "passed": len(passed), "rejected": len(rejected), "citation": citation_counts}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
