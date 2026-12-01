"""GATE CS numeric and MCQ questions (graph cs, skills in seed_data/kg/cs).

Code writes every stem and computes every key. Each key is computed by a first
method and verified by an independent second method (algebraic identity,
simulation vs closed form, Hall's theorem vs augmenting paths, Kildall fixpoint
vs bounded MOP, mini-C interpreter on the emitted code block, etc.). An item
whose two methods disagree or whose MCQ distractors collide is retried with a
new salt and never shipped.
"""
from collections import Counter, deque
from fractions import Fraction as F
import itertools
import math
import random
import re

from bank.common import write_items

FAMILY = "gate_numeric"
SKILLS = (
    "amat",
    "bankers_algorithm",
    "b_trees",
    "bfs_unweighted_shortest_path",
    "bst_delete",
    "binary_heap",
    "c_bitwise_operators",
    "c_arithmetic_operators",
    "byte_ordering_endianness",
    "bipartite_matching",
    "available_expressions",
    "basic_blocks_cfg",
    "alu_design",
    "c_break_continue",
)
PART_NAMES = ("concepts", "length", "insight", "calculation")
# Base (concepts, length, insight) by level; calculation adds 0 or 1.
BASE_PARTS = {0: (1, 1, 2), 1: (2, 2, 3), 2: (3, 3, 4)}


def fmt_num(v):
    """Format a Fraction or int cleanly as decimal/integer string."""
    v = F(v)
    if v.denominator == 1:
        return str(v.numerator)
    if (v * 100).denominator == 1:
        return f"{float(v):.2f}".rstrip("0").rstrip(".")
    return f"{v.numerator}/{v.denominator}"


def _ord(n):
    """Ordinal string like 1st, 2nd, 3rd, 4th."""
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def _fmt_set(items):
    return "{" + ", ".join(str(x) for x in sorted(items)) + "}" if items else "{}"


def _parts(level, is_mcq, extra_calc=0):
    c, l, i = BASE_PARTS[level]
    calc = min(4, 1 + level + (1 if is_mcq else 0) + extra_calc)
    # Keep level 0 in easy (<=7), level 1 in medium (8..11), level 2 in hard (12..16).
    if level == 0:
        calc = min(calc, 3)
    elif level == 1:
        calc = max(1, min(calc, 4))
    else:
        calc = max(2, min(calc, 4))
    return dict(zip(PART_NAMES, (c, l, i, calc)))


# ---------- mini C parser / evaluator for independent verification ----------

class _BreakExc(Exception):
    pass


class _ContinueExc(Exception):
    pass


def _c_div(a, b):
    """C99/C11 integer division truncating toward zero."""
    q = abs(a) // abs(b)
    return -q if (a < 0) ^ (b < 0) else q


def _c_mod(a, b):
    """C99/C11 remainder: a - (a / b) * b."""
    return a - _c_div(a, b) * b


def _c_to_i32(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x & 0x80000000 else x


_TOKEN_RE = re.compile(
    r"\s*(0x[0-9a-fA-F]+|\d+|[A-Za-z_]\w*|<<=|>>=|<<|>>|<=|>=|==|!=|&&|\|\||\+\+|--|[+\-*/%&|^]=|[+\-*/%&|^~!<>=?:;(),{}])"
)


class _CInterp:
    """Small deterministic C subset interpreter for checking generated C snippets."""

    def __init__(self, code):
        self.tokens = _TOKEN_RE.findall(code)
        self.pos = 0
        self.env = {}
        self.types = {}
        self.output = []

    def peek(self, offset=0):
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else None

    def eat(self, expected=None):
        tok = self.peek()
        if expected is not None and tok != expected:
            raise ValueError(f"expected {expected}, got {tok}")
        self.pos += 1
        return tok

    def _mask(self, name, val):
        return (val & 0xFFFFFFFF) if self.types.get(name) == "unsigned" else _c_to_i32(val)

    def run(self):
        while self.pos < len(self.tokens):
            self.exec_stmt()
        return self.output

    def exec_stmt(self):
        tok = self.peek()
        if tok == "{":
            self.eat("{")
            while self.peek() != "}":
                self.exec_stmt()
            self.eat("}")
        elif tok in ("int", "unsigned"):
            typ = self.eat()
            if typ == "unsigned" and self.peek() == "int":
                self.eat("int")
            while True:
                name = self.eat()
                self.types[name] = typ
                val = 0
                if self.peek() == "=":
                    self.eat("=")
                    val = self.eval_assign()
                self.env[name] = self._mask(name, val)
                if self.peek() == ",":
                    self.eat(",")
                else:
                    break
            self.eat(";")
        elif tok == "if":
            self.eat("if")
            self.eat("(")
            cond = self.eval_expr()
            self.eat(")")
            if cond:
                self.exec_stmt()
                if self.peek() == "else":
                    self.eat("else")
                    self.skip_stmt()
            else:
                self.skip_stmt()
                if self.peek() == "else":
                    self.eat("else")
                    self.exec_stmt()
        elif tok == "for":
            self.eat("for")
            self.eat("(")
            if self.peek() != ";":
                if self.peek() in ("int", "unsigned"):
                    self.exec_stmt()
                else:
                    self.eval_expr()
                    self.eat(";")
            else:
                self.eat(";")
            cond_pos = self.pos
            while self.peek() != ";":
                self.pos += 1
            self.eat(";")
            step_pos = self.pos
            depth = 0
            while not (depth == 0 and self.peek() == ")"):
                if self.peek() == "(":
                    depth += 1
                elif self.peek() == ")":
                    depth -= 1
                self.pos += 1
            self.eat(")")
            body_pos = self.pos
            self.skip_stmt()
            end_pos = self.pos
            while True:
                if cond_pos < step_pos - 1:
                    self.pos = cond_pos
                    if not self.eval_expr():
                        break
                try:
                    self.pos = body_pos
                    self.exec_stmt()
                except _ContinueExc:
                    pass
                except _BreakExc:
                    break
                if step_pos < body_pos - 1:
                    self.pos = step_pos
                    self.eval_expr()
            self.pos = end_pos
        elif tok == "while":
            self.eat("while")
            self.eat("(")
            cond_pos = self.pos
            depth = 0
            while not (depth == 0 and self.peek() == ")"):
                if self.peek() == "(":
                    depth += 1
                elif self.peek() == ")":
                    depth -= 1
                self.pos += 1
            self.eat(")")
            body_pos = self.pos
            self.skip_stmt()
            end_pos = self.pos
            while True:
                self.pos = cond_pos
                if not self.eval_expr():
                    break
                try:
                    self.pos = body_pos
                    self.exec_stmt()
                except _ContinueExc:
                    continue
                except _BreakExc:
                    break
            self.pos = end_pos
        elif tok == "break":
            self.eat("break")
            self.eat(";")
            raise _BreakExc()
        elif tok == "continue":
            self.eat("continue")
            self.eat(";")
            raise _ContinueExc()
        elif tok == "printf":
            self.eat("printf")
            self.eat("(")
            # printf("...", expr) -> skip format string literal already excluded by regex; eat up to comma
            while self.peek() != ",":
                self.pos += 1
            self.eat(",")
            val = self.eval_expr()
            self.eat(")")
            self.eat(";")
            self.output.append(val)
        else:
            self.eval_expr()
            self.eat(";")

    def skip_stmt(self):
        tok = self.peek()
        if tok == "{":
            depth = 0
            while True:
                t = self.eat()
                if t == "{":
                    depth += 1
                elif t == "}":
                    depth -= 1
                    if depth == 0:
                        return
        elif tok == "if":
            self.eat("if")
            self.eat("(")
            d = 1
            while d:
                t = self.eat()
                if t == "(":
                    d += 1
                elif t == ")":
                    d -= 1
            self.skip_stmt()
            if self.peek() == "else":
                self.eat("else")
                self.skip_stmt()
        elif tok in ("for", "while"):
            self.eat()
            self.eat("(")
            d = 1
            while d:
                t = self.eat()
                if t == "(":
                    d += 1
                elif t == ")":
                    d -= 1
            self.skip_stmt()
        else:
            while self.eat() != ";":
                pass

    def eval_expr(self):
        v = self.eval_assign()
        while self.peek() == ",":
            self.eat(",")
            v = self.eval_assign()
        return v

    def eval_assign(self):
        if self.peek() and re.match(r"^[A-Za-z_]\w*$", self.peek()) and self.peek(1) in (
            "=", "+=", "-=", "*=", "/=", "%=", "<<=", ">>=", "&=", "|=", "^="
        ):
            name = self.eat()
            op = self.eat()
            rhs = self.eval_assign()
            cur = self.env[name]
            if op == "=":
                nxt = rhs
            elif op == "+=":
                nxt = cur + rhs
            elif op == "-=":
                nxt = cur - rhs
            elif op == "*=":
                nxt = cur * rhs
            elif op == "/=":
                nxt = _c_div(cur, rhs)
            elif op == "%=":
                nxt = _c_mod(cur, rhs)
            elif op == "<<=":
                nxt = cur << rhs
            elif op == ">>=":
                nxt = cur >> rhs
            elif op == "&=":
                nxt = cur & rhs
            elif op == "|=":
                nxt = cur | rhs
            else:
                nxt = cur ^ rhs
            self.env[name] = self._mask(name, nxt)
            return self.env[name]
        return self.eval_ternary()

    def skip_expr(self, stop_toks):
        paren = 0
        tern = 0
        while self.pos < len(self.tokens):
            tok = self.peek()
            if paren == 0:
                if tok == "?":
                    tern += 1
                elif tok == ":":
                    if tern == 0 and ":" in stop_toks:
                        return
                    tern = max(0, tern - 1)
                elif tern == 0 and tok in stop_toks:
                    return
            if tok == "(":
                paren += 1
            elif tok == ")":
                if paren == 0 and ")" in stop_toks:
                    return
                paren -= 1
            self.pos += 1

    def eval_ternary(self):
        cond = self.eval_lor()
        if self.peek() == "?":
            self.eat("?")
            if cond:
                val = self.eval_expr()
                self.eat(":")
                self.skip_expr({":", ",", ";", ")"})
                return val
            self.skip_expr({":"})
            self.eat(":")
            return self.eval_ternary()
        return cond

    def eval_lor(self):
        v = self.eval_land()
        while self.peek() == "||":
            self.eat("||")
            if v:
                self.skip_expr({"||", "?", ":", ",", ";", ")"})
                v = 1
            else:
                v = int(bool(self.eval_land()))
        return v

    def eval_land(self):
        v = self.eval_bor()
        while self.peek() == "&&":
            self.eat("&&")
            if not v:
                self.skip_expr({"&&", "||", "?", ":", ",", ";", ")"})
                v = 0
            else:
                v = int(bool(self.eval_bor()))
        return v

    def eval_bor(self):
        v = self.eval_bxor()
        while self.peek() == "|":
            self.eat("|")
            v = v | self.eval_bxor()
        return v

    def eval_bxor(self):
        v = self.eval_band()
        while self.peek() == "^":
            self.eat("^")
            v = v ^ self.eval_band()
        return v

    def eval_band(self):
        v = self.eval_eq()
        while self.peek() == "&":
            self.eat("&")
            v = v & self.eval_eq()
        return v

    def eval_eq(self):
        v = self.eval_rel()
        while self.peek() in ("==", "!="):
            op = self.eat()
            r = self.eval_rel()
            v = int(v == r) if op == "==" else int(v != r)
        return v

    def eval_rel(self):
        v = self.eval_shift()
        while self.peek() in ("<", "<=", ">", ">="):
            op = self.eat()
            r = self.eval_shift()
            if op == "<":
                v = int(v < r)
            elif op == "<=":
                v = int(v <= r)
            elif op == ">":
                v = int(v > r)
            else:
                v = int(v >= r)
        return v

    def eval_shift(self):
        v = self.eval_add()
        while self.peek() in ("<<", ">>"):
            op = self.eat()
            r = self.eval_add()
            v = _c_to_i32(v << r) if op == "<<" else (v >> r)
        return v

    def eval_add(self):
        v = self.eval_mul()
        while self.peek() in ("+", "-"):
            op = self.eat()
            r = self.eval_mul()
            v = v + r if op == "+" else v - r
        return v

    def eval_mul(self):
        v = self.eval_unary()
        while self.peek() in ("*", "/", "%"):
            op = self.eat()
            r = self.eval_unary()
            if op == "*":
                v = v * r
            elif op == "/":
                v = _c_div(v, r)
            else:
                v = _c_mod(v, r)
        return v

    def eval_unary(self):
        tok = self.peek()
        if tok == "++":
            self.eat("++")
            name = self.eat()
            self.env[name] = self._mask(name, self.env[name] + 1)
            return self.env[name]
        if tok == "--":
            self.eat("--")
            name = self.eat()
            self.env[name] = self._mask(name, self.env[name] - 1)
            return self.env[name]
        if tok == "-":
            self.eat("-")
            return -self.eval_unary()
        if tok == "+":
            self.eat("+")
            return self.eval_unary()
        if tok == "~":
            self.eat("~")
            return ~self.eval_unary()
        if tok == "!":
            self.eat("!")
            return int(not self.eval_unary())
        return self.eval_postfix()

    def eval_postfix(self):
        tok = self.peek()
        if tok == "(":
            self.eat("(")
            if self.peek() in ("unsigned", "int"):
                typ = self.eat()
                if typ == "unsigned" and self.peek() == "int":
                    self.eat("int")
                self.eat(")")
                v = self.eval_unary()
                return (v & 0xFFFFFFFF) if typ == "unsigned" else _c_to_i32(v)
            v = self.eval_expr()
            self.eat(")")
            return v
        if tok.startswith("0x") or tok.isdigit():
            self.eat()
            return int(tok, 16) if tok.startswith("0x") else int(tok)
        name = self.eat()
        val = self.env[name]
        if self.peek() == "++":
            self.eat("++")
            self.env[name] = self._mask(name, val + 1)
            return val
        if self.peek() == "--":
            self.eat("--")
            self.env[name] = self._mask(name, val - 1)
            return val
        return val


def run_c_snippet(stem):
    """Extract ```c ... ``` block from stem and interpret it."""
    m = re.search(r"```c\n(.*?)```", stem, re.DOTALL)
    assert m, "missing c code block"
    code = re.sub(r'"[^"]*"', '""', m.group(1))
    out = _CInterp(code).run()
    assert len(out) == 1
    return out[0]


# ---------- 1. amat ----------

def t_amat(level, variant, rng):
    if level == 0:
        t_h = rng.choice([1, 2, 3, 4])
        t_m = rng.choice([20, 40, 50, 60, 80, 100])
        h_pct = rng.choice([80, 85, 90, 92, 95])
        h = F(h_pct, 100)
        m = 1 - h
        amat = t_h + m * t_m
        check = h * t_h + m * (t_h + t_m)
        if variant == 2:
            stem = (
                f"A single-level cache has hit time {t_h} ns and miss penalty {t_m} ns. "
                f"If the average memory access time (AMAT) is {fmt_num(amat)} ns, "
                f"what is the cache hit rate in percent? Give an integer percentage."
            )
            value = F(h_pct)
            check_v = (1 - (amat - t_h) / t_m) * 100
            sol = (
                f"Using AMAT = T_hit + (1 - h) * T_miss, substitute {fmt_num(amat)} = {t_h} + (1 - h) * {t_m}.\n"
                f"Solving gives miss rate 1 - h = {fmt_num(m)}, so hit rate h = {h_pct}%."
            )
            return dict(stem=stem, value=value, check=check_v, solution=sol, mistakes=[],
                        checked_by="AMAT linear equation solved forward and backward", tol=0)
        stem = (
            f"A single-level cache has a hit rate of {h_pct}%, a hit time of {t_h} ns, "
            f"and a miss penalty of {t_m} ns. Find the average memory access time (AMAT) in ns. "
            f"Round to 2 decimal places if needed."
        )
        mcq_stem = stem.replace(" Round to 2 decimal places if needed.", "")
        mistakes = [
            (fmt_num(h * t_h + m * t_m), "Forgot to add the cache hit time on a miss."),
            (fmt_num(t_h + h * t_m), "Used the hit rate instead of the miss rate as the miss penalty weight."),
            (fmt_num(m * t_m), "Omitted the hit time term completely."),
            (fmt_num(m * (t_h + t_m)), "Dropped hit time contribution for cache hits."),
        ]
        sol = (
            f"Miss rate is 1 - {h_pct/100:.2f} = {float(m):.2f}.\n"
            f"AMAT = T_hit + m * T_miss = {t_h} + {float(m):.2f} * {t_m} = {fmt_num(amat)} ns."
        )
        tol = 0 if amat.denominator == 1 else 0.005
        return dict(stem=stem, mcq_stem=mcq_stem, value=fmt_num(amat), check=fmt_num(check),
                    solution=sol, mistakes=mistakes,
                    checked_by="AMAT formula T_h + m*T_m vs weighted outcome sum", tol=tol, is_num=True)

    if level == 1:
        t1 = rng.choice([1, 2])
        h1_pct = rng.choice([80, 85, 90])
        m1 = 1 - F(h1_pct, 100)
        t2 = rng.choice([5, 8, 10, 12])
        m2_pct = rng.choice([10, 20, 25, 30, 40])
        m2 = F(m2_pct, 100)
        tmem = rng.choice([80, 100, 120, 160, 200])
        amat = t1 + m1 * (t2 + m2 * tmem)
        check = F(h1_pct, 100) * t1 + m1 * (1 - m2) * (t1 + t2) + m1 * m2 * (t1 + t2 + tmem)
        if variant == 2:
            # Find L2 hit time t2 given AMAT
            stem = (
                f"A two-level cache has L1 hit time {t1} ns (hit rate {h1_pct}%), "
                f"L2 local miss rate {m2_pct}%, and main memory miss penalty {tmem} ns. "
                f"If the AMAT is {fmt_num(amat)} ns, find the L2 cache hit time in ns."
            )
            check_t2 = (amat - t1) / m1 - m2 * tmem
            sol = (
                f"L1 miss rate is {float(m1):.2f}, and AMAT = {t1} + {float(m1):.2f} * (T2 + {float(m2):.2f} * {tmem}).\n"
                f"Solving ({fmt_num(amat)} - {t1}) / {float(m1):.2f} - {fmt_num(m2 * tmem)} gives T2 = {t2} ns."
            )
            return dict(stem=stem, value=t2, check=check_t2, solution=sol, mistakes=[],
                        checked_by="two-level AMAT equation solved for T2", tol=0)
        stem = (
            f"A system has an L1 cache (hit time {t1} ns, hit rate {h1_pct}%) and an L2 cache "
            f"(hit time {t2} ns, local miss rate {m2_pct}%). The main memory miss penalty is {tmem} ns. "
            f"Find the AMAT in ns. Round to 2 decimal places if needed."
        )
        mcq_stem = stem.replace(" Round to 2 decimal places if needed.", "")
        mistakes = [
            (fmt_num(t1 + t2 + m1 * m2 * tmem), "Added L2 hit time unconditionally instead of scaling by L1 miss rate."),
            (fmt_num(t1 + m1 * (t2 + (1 - m2) * tmem)), "Used L2 local hit rate instead of local miss rate for memory penalty."),
            (fmt_num(t1 + F(h1_pct, 100) * (t2 + m2 * tmem)), "Used L1 hit rate instead of L1 miss rate."),
            (fmt_num(t1 + m1 * t2 + m2 * tmem), "Multiplied memory penalty by L2 local miss rate directly without L1 miss rate."),
        ]
        sol = (
            f"L1 miss rate m1 = {float(m1):.2f} and L2 local miss rate m2 = {float(m2):.2f}.\n"
            f"AMAT = {t1} + {float(m1):.2f} * ({t2} + {float(m2):.2f} * {tmem}) = {fmt_num(amat)} ns."
        )
        tol = 0 if F(amat).denominator == 1 else 0.005
        return dict(stem=stem, mcq_stem=mcq_stem, value=fmt_num(amat), check=fmt_num(check),
                    solution=sol, mistakes=mistakes,
                    checked_by="nested two-level AMAT vs expanded outcome weights", tol=tol, is_num=True)

    # Level 2 (hard)
    if variant == 1:
        # Split L1 I-cache & D-cache with unified L2
        f_i_pct = rng.choice([60, 70, 75, 80])
        f_i = F(f_i_pct, 100)
        f_d = 1 - f_i
        t1 = rng.choice([1, 2])
        hi_pct = rng.choice([90, 95])
        hd_pct = rng.choice([80, 85])
        t2 = rng.choice([8, 10])
        m2_pct = rng.choice([20, 25])
        m2 = F(m2_pct, 100)
        tmem = rng.choice([100, 120, 160])
        mi = 1 - F(hi_pct, 100)
        md = 1 - F(hd_pct, 100)
        amat_i = t1 + mi * (t2 + m2 * tmem)
        amat_d = t1 + md * (t2 + m2 * tmem)
        amat = f_i * amat_i + f_d * amat_d
        m1_eff = f_i * mi + f_d * md
        check = t1 + m1_eff * (t2 + m2 * tmem)
        stem = (
            f"In a processor's memory references, {f_i_pct}% are instruction accesses (L1 I-cache hit rate {hi_pct}%) "
            f"and {100 - f_i_pct}% are data accesses (L1 D-cache hit rate {hd_pct}%). Both L1 caches have {t1} ns hit time "
            f"and share a unified L2 cache (hit time {t2} ns, local miss rate {m2_pct}%) backed by memory with {tmem} ns miss penalty. "
            f"Find the overall AMAT in ns."
        )
        mistakes = [
            (fmt_num(t1 + ((mi + md) / 2) * (t2 + m2 * tmem)), "Took the unweighted average of I-cache and D-cache miss rates."),
            (fmt_num(t1 + (f_i * F(hi_pct, 100) + f_d * F(hd_pct, 100)) * (t2 + m2 * tmem)), "Weighted hit rates instead of miss rates."),
            (fmt_num(t1 + m1_eff * t2 + m2 * tmem), "Multiplied memory penalty by L2 local miss rate without effective L1 miss rate."),
            (fmt_num(f_i * mi * (t2 + m2 * tmem) + f_d * md * (t2 + m2 * tmem)), "Omitted L1 hit time from the AMAT."),
        ]
        sol = (
            f"Effective L1 miss rate = {float(f_i):.2f}*{float(mi):.2f} + {float(f_d):.2f}*{float(md):.2f} = {fmt_num(m1_eff)}.\n"
            f"AMAT = {t1} + {fmt_num(m1_eff)} * ({t2} + {float(m2):.2f} * {tmem}) = {fmt_num(amat)} ns."
        )
        return dict(stem=stem, value=fmt_num(amat), check=fmt_num(check), solution=sol,
                    mistakes=mistakes, checked_by="per-stream AMAT average vs effective L1 miss rate")

    # Global L2 miss rate
    t1 = rng.choice([1, 2])
    m1_pct = rng.choice([10, 15, 20, 25])
    m1 = F(m1_pct, 100)
    m2_local_pct = rng.choice([20, 25, 40])
    m2_local = F(m2_local_pct, 100)
    m2_global = m1 * m2_local
    t2 = rng.choice([6, 8, 10, 12])
    tmem = rng.choice([100, 120, 150, 200])
    amat = t1 + m1 * t2 + m2_global * tmem
    check = t1 + m1 * (t2 + (m2_global / m1) * tmem)
    if variant == 0:
        stem = (
            f"A two-level cache has L1 hit time {t1} ns, L1 miss rate {m1_pct}%, L2 hit time {t2} ns, "
            f"and an L2 global miss rate of {fmt_num(m2_global * 100)}%. Main memory miss penalty is {tmem} ns. "
            f"Find the AMAT in ns. Round to 2 decimal places if needed."
        )
        sol = (
            f"The global miss rate already equals m1 * m2_local = {fmt_num(m2_global)}.\n"
            f"AMAT = {t1} + {fmt_num(m1)} * {t2} + {fmt_num(m2_global)} * {tmem} = {fmt_num(amat)} ns."
        )
        tol = 0 if F(amat).denominator == 1 else 0.005
        return dict(stem=stem, value=fmt_num(amat), check=fmt_num(check), solution=sol, mistakes=[],
                    checked_by="global miss rate expansion vs local miss rate conversion", tol=tol)
    stem = (
        f"A two-level cache has L1 hit time {t1} ns, L1 miss rate {m1_pct}%, L2 hit time {t2} ns, "
        f"and main memory miss penalty {tmem} ns. If the global L2 miss rate is {fmt_num(m2_global * 100)}%, "
        f"find the L2 local hit rate in percent. Give an integer percentage."
    )
    local_hit = 100 - m2_local_pct
    check_lh = (1 - (m2_global / m1)) * 100
    sol = (
        f"Local L2 miss rate = global miss rate / L1 miss rate = {fmt_num(m2_global)} / {fmt_num(m1)} = {fmt_num(m2_local)}.\n"
        f"Therefore the L2 local hit rate is 100% - {m2_local_pct}% = {local_hit}%."
    )
    return dict(stem=stem, value=local_hit, check=check_lh, solution=sol, mistakes=[],
                checked_by="global/L1 miss ratio vs direct complement")


# ---------- 2. bankers_algorithm ----------

def _all_safe_sequences(alloc, need, avail):
    n = len(alloc)
    m = len(avail)
    seqs = []

    def dfs(done, work, path):
        if len(path) == n:
            seqs.append(tuple(path))
            return
        for p in range(n):
            if not done[p] and all(need[p][r] <= work[r] for r in range(m)):
                done[p] = True
                dfs(done, [work[r] + alloc[p][r] for r in range(m)], path + [p])
                done[p] = False

    dfs([False] * n, list(avail), [])
    return seqs


def _safe_seqs_perm(alloc, need, avail):
    n = len(alloc)
    m = len(avail)
    seqs = []
    for perm in itertools.permutations(range(n)):
        ok = True
        for t, p in enumerate(perm):
            prefix = perm[:t]
            for r in range(m):
                if need[p][r] > avail[r] + sum(alloc[q][r] for q in prefix):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            seqs.append(perm)
    return seqs


def _fmt_matrix(rows, row_prefix="P"):
    header = "| Process | R0 | R1 | R2 |\n| --- | --- | --- | --- |"
    body = "\n".join(f"| {row_prefix}{i} | {r[0]} | {r[1]} | {r[2]} |" for i, r in enumerate(rows))
    return header + "\n" + body


def _fmt_two_matrices(alloc, mx):
    header = "| Process | Alloc (R0, R1, R2) | Max (R0, R1, R2) |\n| --- | --- | --- |"
    body = "\n".join(
        f"| P{i} | ({alloc[i][0]}, {alloc[i][1]}, {alloc[i][2]}) | ({mx[i][0]}, {mx[i][1]}, {mx[i][2]}) |"
        for i in range(len(alloc))
    )
    return header + "\n" + body


def _seq_str(seq):
    return "<" + ", ".join(f"P{p}" for p in seq) + ">"


def _seq_failure_reason(seq, alloc, need, avail):
    work = list(avail)
    for step, p in enumerate(seq):
        if not all(need[p][r] <= work[r] for r in range(len(avail))):
            return f"At step {step + 1}, P{p} cannot run because Need[P{p}] exceeds Work={tuple(work)}."
        work = [work[r] + alloc[p][r] for r in range(len(avail))]
    return ""


def t_bankers_algorithm(level, variant, rng):
    if level == 0:
        alloc = [[rng.randint(0, 3) for _ in range(3)] for _ in range(3)]
        need = [[rng.randint(1, 4) for _ in range(3)] for _ in range(3)]
        mx = [[alloc[i][j] + need[i][j] for j in range(3)] for i in range(3)]
        if variant == 0:
            pi, rj = rng.randrange(3), rng.randrange(3)
            val = mx[pi][rj] - alloc[pi][rj]
            check = (sum(mx[pi]) - sum(alloc[pi])) - sum(mx[pi][k] - alloc[pi][k] for k in range(3) if k != rj)
            stem = (
                f"Consider 3 processes and 3 resource types with Allocation and Max below.\n\n"
                f"{_fmt_two_matrices(alloc, mx)}\n\n"
                f"Find the entry Need[P{pi}, R{rj}]."
            )
            sol = (
                f"The remaining need satisfies Need = Max - Allocation.\n"
                f"So Need[P{pi}, R{rj}] = {mx[pi][rj]} - {alloc[pi][rj]} = {val}."
            )
            return dict(stem=stem, value=val, check=check, solution=sol, mistakes=[],
                        checked_by="Need = Max - Allocation vs row-sum difference")
        if variant == 2:
            pi = rng.randrange(3)
            val = sum(mx[pi][j] - alloc[pi][j] for j in range(3))
            check = sum(mx[pi]) - sum(alloc[pi])
            stem = (
                f"For the 3-process system below, compute the sum of all entries in the Need row for P{pi}.\n\n"
                f"{_fmt_two_matrices(alloc, mx)}"
            )
            sol = (
                f"Need[P{pi}] = Max[P{pi}] - Alloc[P{pi}] = {tuple(need[pi])}.\n"
                f"Summing the three entries gives {val}."
            )
            return dict(stem=stem, value=val, check=check, solution=sol, mistakes=[],
                        checked_by="element-wise Need sum vs row totals difference")
        # variant 1 MCQ: unique safe sequence in 3x3
        while True:
            alloc = [[rng.randint(0, 3) for _ in range(3)] for _ in range(3)]
            need = [[rng.randint(0, 4) for _ in range(3)] for _ in range(3)]
            mx = [[alloc[i][j] + need[i][j] for j in range(3)] for i in range(3)]
            avail = [rng.randint(1, 3) for _ in range(3)]
            s1 = _all_safe_sequences(alloc, need, avail)
            s2 = _safe_seqs_perm(alloc, need, avail)
            if s1 == s2 and len(s1) == 1:
                break
        good = s1[0]
        wrongs = []
        for perm in itertools.permutations(range(3)):
            if perm != good:
                reason = _seq_failure_reason(perm, alloc, need, avail)
                wrongs.append((_seq_str(perm), reason))
        rng.shuffle(wrongs)
        stem = (
            f"A system with 3 processes and Available = {tuple(avail)} has Allocation and Max:\n\n"
            f"{_fmt_two_matrices(alloc, mx)}\n\n"
            f"Which sequence is a valid safe sequence?"
        )
        sol = (
            f"Need = Max - Alloc gives P0:{tuple(need[0])}, P1:{tuple(need[1])}, P2:{tuple(need[2])}.\n"
            f"Tracing Available = {tuple(avail)} step by step shows only {_seq_str(good)} completes all processes."
        )
        return dict(stem=stem, value=_seq_str(good), check=_seq_str(s2[0]), solution=sol,
                    mistakes=wrongs[:4], checked_by="DFS safety vs permutation prefix check", force_mcq=True)

    if level == 1:
        if variant == 0:
            while True:
                alloc = [[rng.randint(0, 3) for _ in range(3)] for _ in range(3)]
                need = [[rng.randint(0, 4) for _ in range(3)] for _ in range(3)]
                mx = [[alloc[i][j] + need[i][j] for j in range(3)] for i in range(3)]
                avail = [rng.randint(1, 3) for _ in range(3)]
                s1 = _all_safe_sequences(alloc, need, avail)
                s2 = _safe_seqs_perm(alloc, need, avail)
                if len(s1) in (2, 3, 4) and set(s1) == set(s2):
                    break
            stem = (
                f"Consider 3 processes with Available = {tuple(avail)} and Allocation/Max below.\n\n"
                f"{_fmt_two_matrices(alloc, mx)}\n\n"
                f"How many distinct safe sequences exist for this state?"
            )
            sol = (
                f"Need rows are P0:{tuple(need[0])}, P1:{tuple(need[1])}, P2:{tuple(need[2])}.\n"
                f"Checking all 6 process orderings finds {len(s1)} valid safe sequence(s): "
                + ", ".join(_seq_str(s) for s in s1) + "."
            )
            return dict(stem=stem, value=len(s1), check=len(s2), solution=sol, mistakes=[],
                        checked_by="DFS backtracking vs all-permutations prefix check")
        if variant == 1:
            # MCQ: Total resources given instead of Available, unique safe sequence
            while True:
                alloc = [[rng.randint(0, 3) for _ in range(3)] for _ in range(3)]
                need = [[rng.randint(0, 4) for _ in range(3)] for _ in range(3)]
                mx = [[alloc[i][j] + need[i][j] for j in range(3)] for i in range(3)]
                avail = [rng.randint(0, 3) for _ in range(3)]
                s1 = _all_safe_sequences(alloc, need, avail)
                s2 = _safe_seqs_perm(alloc, need, avail)
                if s1 == s2 and len(s1) == 1:
                    break
            total = [avail[r] + sum(alloc[i][r] for i in range(3)) for r in range(3)]
            good = s1[0]
            wrongs = [(_seq_str(p), _seq_failure_reason(p, alloc, need, avail))
                      for p in itertools.permutations(range(3)) if p != good]
            rng.shuffle(wrongs)
            stem = (
                f"A 3-process system has total resource instances {tuple(total)} and the Allocation/Max table below.\n\n"
                f"{_fmt_two_matrices(alloc, mx)}\n\n"
                f"Which sequence is a valid safe sequence?"
            )
            sol = (
                f"Available = Total - sum(Alloc) = {tuple(avail)}, and Need = Max - Alloc.\n"
                f"Only {_seq_str(good)} satisfies Need <= Work at every step."
            )
            return dict(stem=stem, value=_seq_str(good), check=_seq_str(s2[0]), solution=sol,
                        mistakes=wrongs[:4], checked_by="DFS safety vs permutation prefix check", force_mcq=True)
        # variant 2: minimum available units x of R2 so state is safe
        while True:
            alloc = [[rng.randint(1, 3) for _ in range(3)] for _ in range(3)]
            need = [[rng.randint(1, 5) for _ in range(3)] for _ in range(3)]
            mx = [[alloc[i][j] + need[i][j] for j in range(3)] for i in range(3)]
            a0, a1 = rng.randint(1, 4), rng.randint(1, 4)
            # Check feasible permutations on R0, R1
            feas_perms = []
            for perm in itertools.permutations(range(3)):
                ok = True
                for t, p in enumerate(perm):
                    if need[p][0] > a0 + sum(alloc[q][0] for q in perm[:t]) or need[p][1] > a1 + sum(alloc[q][1] for q in perm[:t]):
                        ok = False
                        break
                if ok:
                    feas_perms.append(perm)
            if not feas_perms:
                continue
            x1 = next((x for x in range(20) if _all_safe_sequences(alloc, need, [a0, a1, x])), None)
            x2 = min(
                max(0, max(need[p][2] - sum(alloc[q][2] for q in perm[:t]) for t, p in enumerate(perm)))
                for perm in feas_perms
            )
            if x1 is not None and x1 > 0 and x1 == x2:
                break
        stem = (
            f"For the 3-process system below, Available is ({a0}, {a1}, x) where x >= 0 is unknown.\n\n"
            f"{_fmt_two_matrices(alloc, mx)}\n\n"
            f"Find the minimum integer value of x for which the state is safe."
        )
        sol = (
            f"Compute Need = Max - Alloc and test permutations feasible under R0={a0}, R1={a1}.\n"
            f"The minimum R2 threshold across feasible schedules is x = {x1}."
        )
        return dict(stem=stem, value=x1, check=x2, solution=sol, mistakes=[],
                    checked_by="iterative Banker search vs minimax permutation formula")

    # Level 2 (hard): 4 processes x 3 resources
    if variant == 0:
        while True:
            alloc = [[rng.randint(0, 3) for _ in range(3)] for _ in range(4)]
            need = [[rng.randint(0, 4) for _ in range(3)] for _ in range(4)]
            mx = [[alloc[i][j] + need[i][j] for j in range(3)] for i in range(4)]
            avail = [rng.randint(0, 3) for _ in range(3)]
            s1 = _all_safe_sequences(alloc, need, avail)
            s2 = _safe_seqs_perm(alloc, need, avail)
            if 1 <= len(s1) <= 6 and set(s1) == set(s2):
                break
        total = [avail[r] + sum(alloc[i][r] for i in range(4)) for r in range(3)]
        stem = (
            f"A 4-process system has Total resource instances {tuple(total)} and the Allocation/Max table below.\n\n"
            f"{_fmt_two_matrices(alloc, mx)}\n\n"
            f"How many distinct safe sequences exist?"
        )
        sol = (
            f"Available = Total - sum(Alloc) = {tuple(avail)}, and Need = Max - Alloc.\n"
            f"Exploring all feasible process completion orders yields {len(s1)} distinct safe sequence(s)."
        )
        return dict(stem=stem, value=len(s1), check=len(s2), solution=sol, mistakes=[],
                    checked_by="4x3 DFS safety count vs all 24 permutations check")

    if variant == 1:
        # Resource request on 4x3 with unique resulting safe sequence (MCQ)
        while True:
            alloc = [[rng.randint(0, 3) for _ in range(3)] for _ in range(4)]
            need = [[rng.randint(1, 4) for _ in range(3)] for _ in range(4)]
            mx = [[alloc[i][j] + need[i][j] for j in range(3)] for i in range(4)]
            avail = [rng.randint(1, 3) for _ in range(3)]
            pi = rng.randrange(4)
            req = [rng.randint(0, min(need[pi][r], avail[r])) for r in range(3)]
            if sum(req) == 0:
                continue
            alloc2 = [list(row) for row in alloc]
            need2 = [list(row) for row in need]
            avail2 = [avail[r] - req[r] for r in range(3)]
            for r in range(3):
                alloc2[pi][r] += req[r]
                need2[pi][r] -= req[r]
            s1 = _all_safe_sequences(alloc2, need2, avail2)
            s2 = _safe_seqs_perm(alloc2, need2, avail2)
            if s1 == s2 and len(s1) == 1:
                break
        good = s1[0]
        wrongs = []
        for p in itertools.permutations(range(4)):
            if p != good:
                reason = _seq_failure_reason(p, alloc2, need2, avail2)
                if reason:
                    wrongs.append((_seq_str(p), reason))
                if len(wrongs) >= 12:
                    break
        rng.shuffle(wrongs)
        stem = (
            f"A 4-process system has Available = {tuple(avail)} and the Allocation/Max table below.\n\n"
            f"{_fmt_two_matrices(alloc, mx)}\n\n"
            f"Process P{pi} requests {tuple(req)}. If the request is tentatively granted, which safe sequence is valid?"
        )
        sol = (
            f"After granting P{pi}'s request, Available becomes {tuple(avail2)}, Alloc[P{pi}] becomes {tuple(alloc2[pi])}, and Need[P{pi}] becomes {tuple(need2[pi])}.\n"
            f"Running Banker's safety check shows {_seq_str(good)} is the unique safe sequence."
        )
        return dict(stem=stem, value=_seq_str(good), check=_seq_str(s2[0]), solution=sol,
                    mistakes=wrongs[:4], checked_by="tentative-grant DFS vs permutation check", force_mcq=True)

    # variant 2: minimum Total units T2 of R2 for 4x3 state to be safe
    while True:
        alloc = [[rng.randint(0, 3) for _ in range(3)] for _ in range(4)]
        need = [[rng.randint(1, 5) for _ in range(3)] for _ in range(4)]
        mx = [[alloc[i][j] + need[i][j] for j in range(3)] for i in range(4)]
        a0, a1 = rng.randint(1, 4), rng.randint(1, 4)
        feas_perms = []
        for perm in itertools.permutations(range(4)):
            ok = True
            for t, p in enumerate(perm):
                if need[p][0] > a0 + sum(alloc[q][0] for q in perm[:t]) or need[p][1] > a1 + sum(alloc[q][1] for q in perm[:t]):
                    ok = False
                    break
            if ok:
                feas_perms.append(perm)
        if not feas_perms:
            continue
        x1 = next((x for x in range(25) if _all_safe_sequences(alloc, need, [a0, a1, x])), None)
        x2 = min(
            max(0, max(need[p][2] - sum(alloc[q][2] for q in perm[:t]) for t, p in enumerate(perm)))
            for perm in feas_perms
        )
        if x1 is not None and x1 > 0 and x1 == x2:
            break
    sum_alloc = [sum(alloc[i][r] for i in range(4)) for r in range(3)]
    t0, t1 = sum_alloc[0] + a0, sum_alloc[1] + a1
    t2_ans = sum_alloc[2] + x1
    t2_chk = sum_alloc[2] + x2
    stem = (
        f"A 4-process system has Total resources ({t0}, {t1}, T2) where T2 is unknown, and Allocation/Max below.\n\n"
        f"{_fmt_two_matrices(alloc, mx)}\n\n"
        f"Find the minimum total number of instances T2 of resource R2 required for the state to be safe."
    )
    sol = (
        f"Current Allocation sums are {tuple(sum_alloc)}, giving Available = ({a0}, {a1}, T2 - {sum_alloc[2]}).\n"
        f"Minimum extra Available R2 needed for a safe schedule is {x1}, so T2 >= {sum_alloc[2]} + {x1} = {t2_ans}."
    )
    return dict(stem=stem, value=t2_ans, check=t2_chk, solution=sol, mistakes=[],
                checked_by="4x3 iterative search vs minimax permutation bound")


# ---------- 3. b_trees ----------

class _BNode:
    def __init__(self, leaf=True):
        self.leaf = leaf
        self.keys = []
        self.children = []


def _btree_insert_count(order, keys):
    """Bottom-up B-tree insertion of odd order `order`; returns (splits, root)."""
    root = _BNode(leaf=True)
    splits = 0
    mid_idx = (order - 1) // 2

    def ins(node, k):
        nonlocal splits
        if node.leaf:
            node.keys.append(k)
            node.keys.sort()
        else:
            idx = 0
            while idx < len(node.keys) and k > node.keys[idx]:
                idx += 1
            promoted = ins(node.children[idx], k)
            if promoted is not None:
                pk, right = promoted
                node.keys.insert(idx, pk)
                node.children.insert(idx + 1, right)
        if len(node.keys) == order:
            splits += 1
            pk = node.keys[mid_idx]
            right = _BNode(leaf=node.leaf)
            right.keys = node.keys[mid_idx + 1:]
            node.keys = node.keys[:mid_idx]
            if not node.leaf:
                right.children = node.children[mid_idx + 1:]
                node.children = node.children[:mid_idx + 1]
            return pk, right
        return None

    for k in keys:
        res = ins(root, k)
        if res is not None:
            pk, right = res
            new_root = _BNode(leaf=False)
            new_root.keys = [pk]
            new_root.children = [root, right]
            root = new_root
    return splits, root


def _btree_stats(node, order, is_root=True):
    """Validate B-tree invariants and return (node_count, height, sorted_keys)."""
    min_keys = 1 if is_root else math.ceil(order / 2) - 1
    assert min_keys <= len(node.keys) <= order - 1
    assert node.keys == sorted(node.keys)
    if node.leaf:
        assert not node.children
        return 1, 0, list(node.keys)
    assert len(node.children) == len(node.keys) + 1
    total_nodes = 1
    heights = set()
    all_keys = []
    for idx, ch in enumerate(node.children):
        nc, h, ck = _btree_stats(ch, order, False)
        total_nodes += nc
        heights.add(h)
        all_keys.extend(ck)
        if idx < len(node.keys):
            all_keys.append(node.keys[idx])
    assert len(heights) == 1
    assert all_keys == sorted(all_keys)
    return total_nodes, heights.pop() + 1, all_keys


def t_b_trees(level, variant, rng):
    if level == 0:
        if variant == 0:
            m = rng.choice([3, 4, 5, 6])
            h = rng.choice([1, 2, 3])
            val = m ** (h + 1) - 1
            check = sum((m ** i) * (m - 1) for i in range(h + 1))
            stem = (
                f"In a B-tree of order {m} (at most {m} children per node) and height {h} "
                f"(where a single-node tree has height 0), what is the maximum number of keys it can hold?"
            )
            sol = (
                f"A full B-tree of order {m} has {m}^i nodes at level i, each holding {m - 1} keys.\n"
                f"Summing levels 0 to {h} gives ({m}-1) * sum({m}^i) = {m}^({h}+1) - 1 = {val}."
            )
            return dict(stem=stem, value=val, check=check, solution=sol, mistakes=[],
                        checked_by="closed-form m^(h+1)-1 vs level-by-level sum")
        if variant == 1:
            m = rng.choice([4, 5, 6, 7])
            h = rng.choice([1, 2])
            cmin = math.ceil(m / 2)
            val = 2 * (cmin ** h) - 1
            check = 1 + sum(2 * (cmin ** (i - 1)) * (cmin - 1) for i in range(1, h + 1))
            stem = (
                f"What is the minimum number of keys in a non-empty B-tree of order {m} "
                f"(maximum {m} children per node) and height {h}, where a single-node tree has height 0?"
            )
            mistakes = [
                ((cmin - 1) * (cmin ** (h + 1) - 1) // (cmin - 1), "Assumed the root also requires ceil(m/2)-1 keys instead of 1 key."),
                (2 * ((m // 2) ** h) - 1 if m % 2 else 2 * (cmin ** (h + 1)) - 1,
                 "Used floor(m/2) instead of ceil(m/2)." if m % 2 else "Used h+1 levels of non-root nodes instead of h."),
                (2 * (cmin ** (h - 1)) - 1, "Off by one in the height exponent."),
                (m ** (h + 1) - 1, "Computed the maximum number of keys instead of the minimum."),
            ]
            sol = (
                f"Minimum children for non-root nodes is ceil({m}/2) = {cmin}, so each holds {cmin - 1} {'key' if cmin - 1 == 1 else 'keys'}; the root holds at least 1 key.\n"
                f"Minimum keys = 2 * {cmin}^{h} - 1 = {val}."
            )
            return dict(stem=stem, value=val, check=check, solution=sol, mistakes=mistakes,
                        checked_by="closed-form 2*ceil(m/2)^h-1 vs level sum", force_mcq=True)
        m = rng.choice([5, 6, 7, 8])
        h = rng.choice([2, 3])
        cmin = math.ceil(m / 2)
        val = 2 * (cmin ** h) - 1
        check = 1 + sum(2 * (cmin ** (i - 1)) * (cmin - 1) for i in range(1, h + 1))
        stem = (
            f"A B-tree of order {m} (maximum {m} children per node) has height {h} "
            f"(a single-node tree has height 0). Find the minimum number of keys in the tree."
        )
        sol = (
            f"Each non-root node has at least ceil({m}/2) - 1 = {cmin - 1} keys and {cmin} children, while the root has at least 1 key.\n"
            f"Total minimum keys = 1 + sum for i=1..{h} of 2 * {cmin}^(i-1) * {cmin - 1} = {val}."
        )
        return dict(stem=stem, value=val, check=check, solution=sol, mistakes=[],
                    checked_by="closed-form 2*ceil(m/2)^h-1 vs level sum")

    if level == 1:
        if variant == 2:
            m = rng.choice([4, 5, 6])
            cmin = math.ceil(m / 2)
            # Choose N between min_keys(h) and min_keys(h+1)-1
            h_true = rng.choice([2, 3])
            lo = 2 * (cmin ** h_true) - 1
            hi = 2 * (cmin ** (h_true + 1)) - 2
            n_keys = rng.randint(lo, min(hi, lo + 80))
            check = max(h for h in range(10) if 2 * (cmin ** h) - 1 <= n_keys)
            val = int(math.floor(math.log((n_keys + 1) / 2, cmin)))
            stem = (
                f"A B-tree of order {m} (maximum {m} children per node) stores {n_keys} keys. "
                f"If height is the number of edges from root to a leaf (single node has height 0), "
                f"what is the maximum possible height of this B-tree?"
            )
            sol = (
                f"Maximum height occurs when nodes hold the minimum keys: N >= 2 * ceil({m}/2)^h - 1 = 2 * {cmin}^h - 1.\n"
                f"For h = {val}, minimum keys is {2*(cmin**val)-1} <= {n_keys} < {2*(cmin**(val+1))-1}, so max height is {val}."
            )
            return dict(stem=stem, value=val, check=check, solution=sol, mistakes=[],
                        checked_by="logarithmic bound vs min_keys table search")

        n_ins = 7 if variant == 0 else 8
        keys = rng.sample(range(10, 90), n_ins)
        splits, root = _btree_insert_count(3, keys)
        nodes, h, sorted_k = _btree_stats(root, 3)
        assert sorted_k == sorted(keys)
        check = nodes - 1 - h
        stem = (
            f"The keys {keys} are inserted in order into an initially empty B-tree of order 3 "
            f"(maximum 3 children and 2 keys per node) using standard bottom-up insertion "
            f"(a node splits only when it reaches 3 keys, promoting the middle key). "
            f"How many node splits occur in total?"
        )
        mistakes = [
            (splits + 1, "Counted one extra split (e.g., counted creating a new root separately)."),
            (max(0, splits - 1), "Missed a split (such as a cascading split or the first split)."),
            (nodes - 1, "Counted total non-root nodes instead of subtracting height for root splits."),
            (splits + 2, "Overcounted splits by counting leaf creations."),
        ]
        sol = (
            f"Insert keys sequentially; whenever a node reaches 3 keys, it splits and promotes its middle key.\n"
            f"The final tree has {nodes} nodes and height {h}, giving {nodes} - 1 - {h} = {splits} node splits."
        )
        return dict(stem=stem, value=splits, check=check, solution=sol, mistakes=mistakes,
                    checked_by="bottom-up split counter vs tree invariant nodes - 1 - height")

    # Level 2 (hard)
    if variant == 2:
        m = rng.choice([3, 4, 5])
        n_keys = rng.randint(150, 900)
        val = math.ceil(math.log(n_keys + 1, m)) - 1
        check = next(h for h in range(15) if m ** (h + 1) - 1 >= n_keys)
        stem = (
            f"A B-tree of order {m} (maximum {m} children per node) stores {n_keys} keys. "
            f"With height defined as edges from root to a leaf (single node has height 0), "
            f"what is the minimum possible height of this B-tree?"
        )
        sol = (
            f"A B-tree of height h holds at most {m}^(h+1) - 1 keys, so {m}^(h+1) - 1 >= {n_keys}.\n"
            f"Testing h gives {m}^{val+1}-1 = {m**(val+1)-1} >= {n_keys} while h={val-1} gives {m**val-1}, so minimum height is {val}."
        )
        return dict(stem=stem, value=val, check=check, solution=sol, mistakes=[],
                    checked_by="log bound ceil(log_m(N+1))-1 vs max_keys search")

    order = 3 if variant == 0 else 5
    n_ins = 12 if order == 3 else 14
    keys = rng.sample(range(5, 99), n_ins)
    splits, root = _btree_insert_count(order, keys)
    nodes, h, sorted_k = _btree_stats(root, order)
    assert sorted_k == sorted(keys)
    check = nodes - 1 - h
    stem = (
        f"The keys {keys} are inserted in order into an initially empty B-tree of order {order} "
        f"(maximum {order} children and {order - 1} keys per node) using standard bottom-up insertion "
        f"(a node splits only when it reaches {order} keys, promoting its median key). "
        f"How many node splits occur in total?"
    )
    mistakes = [
        (splits + 1, "Counted a root split as two splits instead of one."),
        (max(0, splits - 1), "Missed a cascading internal-node split."),
        (nodes - 1, "Equated splits with non-root node count without adjusting for root height growth."),
        (splits + 2, "Overcounted splits during cascading promotions."),
    ]
    sol = (
        f"Simulate bottom-up insertions into the order-{order} B-tree, splitting whenever a node accumulates {order} keys.\n"
        f"The resulting tree has {nodes} nodes and height {h}, confirming {nodes} - 1 - {h} = {splits} splits."
    )
    return dict(stem=stem, value=splits, check=check, solution=sol, mistakes=mistakes,
                checked_by="bottom-up split counter vs tree invariant nodes - 1 - height")


# ---------- 4. bfs_unweighted_shortest_path ----------

def _bfs_dists(n, edges, src, directed=False):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        if not directed:
            adj[v].append(u)
    dist = [-1] * n
    dist[src] = 0
    q = deque([src])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if dist[v] == -1:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def _bellman_dists(n, edges, src, directed=False):
    inf = 10**9
    dist = [inf] * n
    dist[src] = 0
    dir_edges = list(edges) if directed else list(edges) + [(v, u) for u, v in edges]
    for _ in range(n - 1):
        changed = False
        for u, v in dir_edges:
            if dist[u] + 1 < dist[v]:
                dist[v] = dist[u] + 1
                changed = True
        if not changed:
            break
    return [-1 if d >= inf else d for d in dist]


def _rand_graph(rng, n, extra_edges, directed=False):
    verts = list(range(n))
    perm = list(verts)
    rng.shuffle(perm)
    edges = set()
    for i in range(1, n):
        u, v = perm[rng.randrange(i)], perm[i]
        edges.add((u, v) if directed or u < v else (v, u))
    while len(edges) < (n - 1) + extra_edges:
        u, v = rng.randrange(n), rng.randrange(n)
        if u != v:
            e = (u, v) if directed or u < v else (v, u)
            edges.add(e)
    return sorted(edges)


def t_bfs_unweighted_shortest_path(level, variant, rng):
    if level == 0:
        n = 6
        edges = _rand_graph(rng, n, 3, directed=False)
        src = rng.randrange(n)
        d1 = _bfs_dists(n, edges, src)
        d2 = _bellman_dists(n, edges, src)
        assert d1 == d2
        if variant == 0:
            far = [v for v in range(n) if d1[v] >= 2]
            if not far:
                return None
            tgt = rng.choice(far)
            stem = (
                f"An undirected unweighted graph on vertices 0..{n-1} has edge list {edges}. "
                f"Using BFS from source vertex {src}, what is the shortest-path distance to vertex {tgt}?"
            )
            sol = (
                f"Running BFS layer by layer from {src} yields distances {d1}.\n"
                f"Vertex {tgt} is reached at distance {d1[tgt]}."
            )
            return dict(stem=stem, value=d1[tgt], check=d2[tgt], solution=sol, mistakes=[],
                        checked_by="FIFO BFS vs Bellman-Ford relaxation")
        if variant == 1:
            # MCQ: distance array [d(0), ..., d(5)]
            wrong1 = [d1[i] + 1 if i != src else 0 for i in range(n)]
            wrong2 = list(d1)
            idx = rng.choice([i for i in range(n) if d1[i] >= 2])
            wrong2[idx] = d1[idx] + 1
            wrong3 = list(d1)
            idx2 = rng.choice([i for i in range(n) if d1[i] >= 2])
            wrong3[idx2] = max(1, d1[idx2] - 1)
            wrong4 = [abs(i - src) for i in range(n)]
            stem = (
                f"An undirected unweighted graph on vertices 0..{n-1} has edge list {edges}. "
                f"What is the array of BFS shortest-path distances [d(0), d(1), ..., d({n-1})] from source {src}?"
            )
            mistakes = [
                (str(wrong1), "Added 1 to every non-source distance (counted edges as vertices)."),
                (str(wrong2), f"Miscomputed the shortest path distance to vertex {idx} (missed a shortcut edge)."),
                (str(wrong3), f"Assigned too short a distance to vertex {idx2}."),
                (str(wrong4), "Used index difference |v - s| instead of graph BFS distance."),
            ]
            sol = (
                f"Start at {src} with d({src}) = 0 and expand neighbors level by level.\n"
                f"The resulting shortest-path distances are {d1}."
            )
            return dict(stem=stem, value=str(d1), check=str(d2), solution=sol, mistakes=mistakes,
                        checked_by="FIFO BFS vs Bellman-Ford relaxation", force_mcq=True)
        # variant 2: sum of distances
        val = sum(d1)
        chk = sum(d2)
        stem = (
            f"An undirected unweighted graph on vertices 0..{n-1} has edge list {edges}. "
            f"Find the sum of BFS shortest-path distances from source vertex {src} to all {n} vertices."
        )
        sol = (
            f"BFS from {src} gives distance vector {d1}.\n"
            f"Summing all distances gives {' + '.join(map(str, d1))} = {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="FIFO BFS vs Bellman-Ford relaxation")

    if level == 1:
        n = 8
        edges = _rand_graph(rng, n, 4, directed=False)
        src = rng.randrange(n)
        if variant == 2:
            # Make vertex isolated / disconnected component of size 1
            iso = (src + 3) % n
            edges = [e for e in edges if iso not in e]
            d1 = _bfs_dists(n, edges, src)
            d2 = _bellman_dists(n, edges, src)
            val = sum(x for x in d1 if x >= 0)
            chk = sum(x for x in d2 if x >= 0)
            stem = (
                f"An undirected unweighted graph on vertices 0..{n-1} has edge list {edges}. "
                f"Starting BFS at source vertex {src}, find the sum of shortest-path distances to all reachable vertices."
            )
            sol = (
                f"BFS from {src} gives distances {d1} (-1 denotes unreachable).\n"
                f"Summing the finite distances over reachable vertices gives {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="FIFO BFS vs Bellman-Ford relaxation")
        d1 = _bfs_dists(n, edges, src)
        d2 = _bellman_dists(n, edges, src)
        if max(d1) < 2:
            return None
        if variant == 0:
            k = 2
            val = sum(1 for x in d1 if x == k)
            chk = sum(1 for x in d2 if x == k)
            stem = (
                f"An undirected unweighted graph on vertices 0..{n-1} has edge list {edges}. "
                f"How many vertices are at shortest-path distance exactly {k} from source {src}?"
            )
            sol = (
                f"BFS from {src} produces distance array {d1}.\n"
                f"Vertices at distance {k} are {[v for v in range(n) if d1[v] == k]}, giving count {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="FIFO BFS vs Bellman-Ford relaxation")
        # variant 1 MCQ: set of vertices at distance 2
        at2 = sorted(v for v in range(n) if d1[v] == 2)
        at1 = sorted(v for v in range(n) if d1[v] == 1)
        at3 = sorted(v for v in range(n) if d1[v] == 3)
        if not at2:
            return None
        w1 = sorted(set(at2) | {at1[0]}) if at1 else sorted(at2[:-1])
        w2 = sorted(set(at2) | set(at3[:1])) if at3 else sorted(at2[:-1])
        w3 = sorted(at2[:-1]) if len(at2) > 1 else sorted(at1)
        w4 = sorted(set(at1) | set(at2))
        fmt_set = lambda s: "{" + ", ".join(map(str, s)) + "}" if s else "{}"
        mistakes = [
            (fmt_set(w1), "Included a distance-1 neighbor in the distance-2 layer."),
            (fmt_set(w2), "Included a distance-3 vertex or dropped a distance-2 vertex."),
            (fmt_set(w3), "Missed a distance-2 vertex or confused layers 1 and 2."),
            (fmt_set(w4), "Listed all vertices with distance <= 2 instead of exactly 2."),
        ]
        stem = (
            f"An undirected unweighted graph on vertices 0..{n-1} has edge list {edges}. "
            f"Which set consists of all vertices at BFS shortest-path distance exactly 2 from source {src}?"
        )
        sol = (
            f"Layer 1 (neighbors of {src}) is {at1}; expanding unvisited neighbors yields layer 2.\n"
            f"Full distances {d1} show distance-2 vertices are {fmt_set(at2)}."
        )
        return dict(stem=stem, value=fmt_set(at2), check=fmt_set(sorted(v for v in range(n) if d2[v] == 2)),
                    solution=sol, mistakes=mistakes, checked_by="FIFO BFS vs Bellman-Ford relaxation", force_mcq=True)

    # Level 2 (hard): directed graph or edge-removal sensitivity
    n = 8
    if variant in (0, 1):
        edges = _rand_graph(rng, n, 6, directed=True)
        src = rng.randrange(n)
        d1 = _bfs_dists(n, edges, src, directed=True)
        d2 = _bellman_dists(n, edges, src, directed=True)
        reach = [x for x in d1 if x >= 0]
        if len(reach) < 5 or max(reach) < 3:
            return None
        if variant == 0:
            val = sum(reach)
            chk = sum(x for x in d2 if x >= 0)
            stem = (
                f"A directed unweighted graph on vertices 0..{n-1} has directed edge list {edges} (each (u, v) is u -> v). "
                f"Using BFS from source {src}, find the sum of shortest-path distances to all reachable vertices."
            )
            sol = (
                f"Following only outgoing arcs u -> v from {src} gives distances {d1} (-1 if unreachable).\n"
                f"Summing the distances of all {len(reach)} reachable vertices gives {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="directed BFS vs Bellman-Ford")
        # variant 1 MCQ: distance array on directed graph (-1 for unreachable)
        und = _bfs_dists(n, edges, src, directed=False)
        w1 = und  # treated as undirected
        w2 = [x + 1 if x >= 0 and i != src else x for i, x in enumerate(d1)]
        idx = rng.choice([i for i in range(n) if d1[i] >= 2 or d1[i] == -1])
        w3 = list(d1)
        w3[idx] = d1[idx] + 1 if d1[idx] >= 0 else 2
        w4 = list(d1)
        w4[(idx + 1) % n] = -1 if d1[(idx + 1) % n] >= 0 else 1
        mistakes = [
            (str(w1), "Treated directed edges as undirected."),
            (str(w2), "Added 1 to every reachable non-source distance."),
            (str(w3), f"Miscomputed the shortest directed path to vertex {idx}."),
            (str(w4), f"Misidentified reachability or distance for vertex {(idx + 1) % n}."),
        ]
        stem = (
            f"A directed unweighted graph on vertices 0..{n-1} has directed edges {edges}. "
            f"Give the BFS distance array [d(0), ..., d({n-1})] from source {src}, using -1 for unreachable vertices."
        )
        sol = (
            f"Running BFS along directed edges u -> v starting at {src} visits reachable layers in order.\n"
            f"The resulting distance array is {d1}."
        )
        return dict(stem=stem, value=str(d1), check=str(d2), solution=sol, mistakes=mistakes,
                    checked_by="directed BFS vs Bellman-Ford", force_mcq=True)

    # variant 2: edge removal impact on undirected graph
    edges = _rand_graph(rng, n, 4, directed=False)
    src = rng.randrange(n)
    d1 = _bfs_dists(n, edges, src)
    rem = rng.choice(edges)
    edges_after = [e for e in edges if e != rem]
    da1 = _bfs_dists(n, edges_after, src)
    da2 = _bellman_dists(n, edges_after, src)
    inc1 = sum(1 for a, b in zip(d1, da1) if b == -1 or b > a)
    inc2 = sum(1 for a, b in zip(_bellman_dists(n, edges, src), da2) if b == -1 or b > a)
    if inc1 == 0:
        return None
    stem = (
        f"An undirected unweighted graph on vertices 0..{n-1} has edge list {edges}. "
        f"How many vertices experience a strict increase in shortest-path distance from source {src} "
        f"(including becoming unreachable) if edge {rem} is removed?"
    )
    sol = (
        f"Original BFS distances from {src} are {d1}; after removing {rem} they are {da1}.\n"
        f"Comparing element-wise shows {inc1} {'vertex has' if inc1 == 1 else 'vertices have'} increased distance or become unreachable."
    )
    return dict(stem=stem, value=inc1, check=inc2, solution=sol, mistakes=[],
                checked_by="BFS before/after vs Bellman-Ford before/after")


# ---------- 5. bst_delete ----------

class _BSTNode:
    def __init__(self, key):
        self.key = key
        self.left = None
        self.right = None


def _bst_insert_obj(root, key):
    if root is None:
        return _BSTNode(key)
    if key < root.key:
        root.left = _bst_insert_obj(root.left, key)
    else:
        root.right = _bst_insert_obj(root.right, key)
    return root


def _bst_delete_obj(root, key):
    """Returns (new_root, successor_used_or_None)."""
    if root is None:
        return None, None
    if key < root.key:
        root.left, succ = _bst_delete_obj(root.left, key)
        return root, succ
    if key > root.key:
        root.right, succ = _bst_delete_obj(root.right, key)
        return root, succ
    if root.left is None:
        return root.right, None
    if root.right is None:
        return root.left, None
    cur = root.right
    while cur.left is not None:
        cur = cur.left
    succ_key = cur.key
    root.key = succ_key
    root.right, _ = _bst_delete_obj(root.right, succ_key)
    return root, succ_key


def _bst_preorder_obj(root):
    if root is None:
        return []
    return [root.key] + _bst_preorder_obj(root.left) + _bst_preorder_obj(root.right)


def _bst_insert_tup(t, key):
    if t is None:
        return (key, None, None)
    k, l, r = t
    return (k, _bst_insert_tup(l, key), r) if key < k else (k, l, _bst_insert_tup(r, key))


def _bst_min_tup(t):
    while t[1] is not None:
        t = t[1]
    return t[0]


def _bst_delete_tup(t, key):
    if t is None:
        return None, None
    k, l, r = t
    if key < k:
        nl, s = _bst_delete_tup(l, key)
        return (k, nl, r), s
    if key > k:
        nr, s = _bst_delete_tup(r, key)
        return (k, l, nr), s
    if l is None:
        return r, None
    if r is None:
        return l, None
    s = _bst_min_tup(r)
    nr, _ = _bst_delete_tup(r, s)
    return (s, l, nr), s


def _bst_inorder_tup(t):
    return [] if t is None else _bst_inorder_tup(t[1]) + [t[0]] + _bst_inorder_tup(t[2])


def _bst_preorder_tup(t):
    return [] if t is None else [t[0]] + _bst_preorder_tup(t[1]) + _bst_preorder_tup(t[2])


def _bst_find_two_child_nodes(t):
    res = []
    if t is None:
        return res
    k, l, r = t
    if l is not None and r is not None:
        # also record whether inorder successor has a right child
        cur = r
        while cur[1] is not None:
            cur = cur[1]
        res.append((k, cur[0], cur[2] is not None))
    res.extend(_bst_find_two_child_nodes(l))
    res.extend(_bst_find_two_child_nodes(r))
    return res


def _bst_delete_predecessor_tup(t, key):
    """Mistake helper: uses inorder predecessor instead of successor."""
    if t is None:
        return None
    k, l, r = t
    if key < k:
        return (k, _bst_delete_predecessor_tup(l, key), r)
    if key > k:
        return (k, l, _bst_delete_predecessor_tup(r, key))
    if l is None:
        return r
    if r is None:
        return l
    cur = l
    while cur[2] is not None:
        cur = cur[2]
    p = cur[0]
    return (p, _bst_delete_predecessor_tup(l, p), r)


def t_bst_delete(level, variant, rng):
    n_keys = 7 if level == 0 else (8 if level == 1 else 10)
    keys = rng.sample(range(10, 99), n_keys)
    r1 = None
    r2 = None
    for k in keys:
        r1 = _bst_insert_obj(r1, k)
        r2 = _bst_insert_tup(r2, k)
    candidates = _bst_find_two_child_nodes(r2)
    if level == 1:
        candidates = [c for c in candidates if c[2]]  # successor has right child
    if not candidates:
        return None
    target, succ_expected, _ = rng.choice(candidates)

    if level in (0, 1):
        nr1, s1 = _bst_delete_obj(r1, target)
        nr2, s2 = _bst_delete_tup(r2, target)
        pre1 = _bst_preorder_obj(nr1)
        pre2 = _bst_preorder_tup(nr2)
        assert pre1 == pre2 and s1 == s2 == succ_expected
        assert _bst_inorder_tup(nr2) == sorted(k for k in keys if k != target)
        if variant == 0:
            if level == 0:
                stem = (
                    f"Keys {keys} are inserted in order into an initially empty binary search tree (BST). "
                    f"If key {target} is deleted by replacing it with its inorder successor, what key is its inorder successor?"
                )
                sol = (
                    f"Build the BST from {keys}; node {target} has two children.\n"
                    f"Its inorder successor is the minimum key in its right subtree, which is {s1}."
                )
                return dict(stem=stem, value=s1, check=s2, solution=sol, mistakes=[],
                            checked_by="pointer BST vs immutable tuple BST")
            pos = rng.randint(2, len(pre1))
            stem = (
                f"Keys {keys} are inserted in order into an initially empty BST. "
                f"Delete key {target} using its inorder successor (reattaching the successor's right subtree). "
                f"What is the {_ord(pos)} key (1-indexed) in the resulting preorder traversal?"
            )
            sol = (
                f"Deleting {target} replaces it with inorder successor {s1} and shifts {s1}'s right subtree up.\n"
                f"The resulting preorder traversal is {pre1}, whose {_ord(pos)} element is {pre1[pos - 1]}."
            )
            return dict(stem=stem, value=pre1[pos - 1], check=pre2[pos - 1], solution=sol, mistakes=[],
                        checked_by="pointer BST vs tuple BST + inorder check")
        if variant == 1:
            # MCQ: resulting preorder traversal
            pred_tree = _bst_delete_predecessor_tup(r2, target)
            w_pred = _bst_preorder_tup(pred_tree)
            w_dup = [s1 if x == target else x for x in _bst_preorder_obj(
                _bst_insert_obj_list(keys))]
            w_drop_left = pre1[1:] + [pre1[0]]
            w_inorder = sorted(k for k in keys if k != target)
            mistakes = [
                (str(w_pred), "Used the inorder predecessor instead of the inorder successor."),
                (str(w_dup), "Replaced the deleted key with its successor without removing the original successor node."),
                (str(w_inorder), "Gave the inorder traversal instead of the preorder traversal."),
                (str(w_drop_left), "Rotated the root/preorder order incorrectly."),
            ]
            stem = (
                f"Keys {keys} are inserted in order into an initially empty BST. "
                f"After deleting key {target} using its inorder successor, what is the resulting preorder traversal?"
            )
            sol = (
                f"Node {target} is replaced by its inorder successor {s1}, and {s1} is removed from the right subtree.\n"
                f"The resulting preorder traversal is {pre1}."
            )
            return dict(stem=stem, value=str(pre1), check=str(pre2), solution=sol, mistakes=mistakes,
                        checked_by="pointer BST vs tuple BST + inorder check", force_mcq=True)
        # variant 2: k-th preorder (level 0) or sum of first 3 preorder keys (level 1)
        if level == 0:
            pos = rng.randint(1, len(pre1))
            stem = (
                f"Keys {keys} are inserted in order into an initially empty BST. "
                f"Delete key {target} using its inorder successor. What is the {_ord(pos)} key (1-indexed) in the resulting preorder traversal?"
            )
            sol = (
                f"Replacing {target} with its inorder successor {s1} gives preorder traversal {pre1}.\n"
                f"The {_ord(pos)} key in this traversal is {pre1[pos - 1]}."
            )
            return dict(stem=stem, value=pre1[pos - 1], check=pre2[pos - 1], solution=sol, mistakes=[],
                        checked_by="pointer BST vs tuple BST + inorder check")
        val = sum(pre1[:3])
        chk = sum(pre2[:3])
        stem = (
            f"Keys {keys} are inserted in order into an initially empty BST. "
            f"Delete key {target} using its inorder successor. What is the sum of the first 3 keys in the resulting preorder traversal?"
        )
        sol = (
            f"Deleting {target} (replaced by inorder successor {s1}) yields preorder {pre1}.\n"
            f"The first 3 keys are {pre1[:3]}, with sum {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="pointer BST vs tuple BST + inorder check")

    # Level 2 (hard): delete two 2-child nodes in sequence
    nr1, s1_a = _bst_delete_obj(r1, target)
    nr2, s2_a = _bst_delete_tup(r2, target)
    cands2 = _bst_find_two_child_nodes(nr2)
    if not cands2:
        return None
    target2, succ2_expected, _ = rng.choice(cands2)
    nr1, s1_b = _bst_delete_obj(nr1, target2)
    nr2, s2_b = _bst_delete_tup(nr2, target2)
    pre1 = _bst_preorder_obj(nr1)
    pre2 = _bst_preorder_tup(nr2)
    assert pre1 == pre2 and s1_b == s2_b == succ2_expected
    assert _bst_inorder_tup(nr2) == sorted(k for k in keys if k not in (target, target2))
    if variant == 0:
        stem = (
            f"Keys {keys} are inserted in order into an initially empty BST. "
            f"First delete {target}, then delete {target2}, always replacing a two-child node with its inorder successor. "
            f"What key is used as the inorder successor when deleting {target2}?"
        )
        sol = (
            f"Deleting {target} replaces it with {s1_a} and updates the tree.\n"
            f"In the updated tree, {target2} has two children and its right subtree's minimum is {s1_b}."
        )
        return dict(stem=stem, value=s1_b, check=s2_b, solution=sol, mistakes=[],
                    checked_by="pointer BST vs tuple BST + inorder check")
    if variant == 1:
        pred_1 = _bst_delete_predecessor_tup(r2, target)
        pred_2 = _bst_delete_predecessor_tup(pred_1, target2)
        w_pred = _bst_preorder_tup(pred_2)
        w_rev, _ = _bst_delete_tup(r2, target2)
        w_rev, _ = _bst_delete_tup(w_rev, target)
        w_rev_pre = _bst_preorder_tup(w_rev)
        w_in = sorted(k for k in keys if k not in (target, target2))
        w_swap = list(pre1)
        w_swap[1], w_swap[2] = w_swap[2], w_swap[1]
        mistakes = [
            (str(w_pred), "Used inorder predecessors instead of inorder successors."),
            (str(w_rev_pre), f"Deleted {target2} before {target} instead of the given order."),
            (str(w_in), "Reported the inorder traversal instead of the preorder traversal."),
            (str(w_swap), "Misplaced nodes in the left/right subtrees during successor replacement."),
        ]
        stem = (
            f"Keys {keys} are inserted in order into an initially empty BST. "
            f"Delete {target} and then {target2} using the inorder successor for two-child deletions. "
            f"What is the resulting preorder traversal?"
        )
        sol = (
            f"Deleting {target} uses successor {s1_a}; then deleting {target2} uses successor {s1_b}.\n"
            f"The final preorder traversal is {pre1}."
        )
        return dict(stem=stem, value=str(pre1), check=str(pre2), solution=sol, mistakes=mistakes,
                    checked_by="pointer BST vs tuple BST + inorder check", force_mcq=True)
    pos = rng.randint(2, len(pre1))
    stem = (
        f"Keys {keys} are inserted in order into an initially empty BST. "
        f"Delete {target} and then {target2}, using the inorder successor for any two-child node. "
        f"What is the {_ord(pos)} key (1-indexed) in the resulting preorder traversal?"
    )
    sol = (
        f"First replace {target} with {s1_a}, then replace {target2} with {s1_b}.\n"
        f"The final preorder traversal is {pre1}, whose {_ord(pos)} key is {pre1[pos - 1]}."
    )
    return dict(stem=stem, value=pre1[pos - 1], check=pre2[pos - 1], solution=sol, mistakes=[],
                checked_by="pointer BST vs tuple BST + inorder check")


def _bst_insert_obj_list(keys):
    r = None
    for k in keys:
        r = _bst_insert_obj(r, k)
    return r


# ---------- 6. binary_heap ----------

def _heap_sift_up_1(h, idx):
    swaps = 0
    while idx > 1 and h[idx] < h[idx // 2]:
        h[idx], h[idx // 2] = h[idx // 2], h[idx]
        swaps += 1
        idx //= 2
    return swaps


def _heap_sift_down_1(h, n, idx):
    swaps = 0
    while 2 * idx <= n:
        left = 2 * idx
        right = left + 1
        small = right if (right <= n and h[right] < h[left]) else left
        if h[small] < h[idx]:
            h[idx], h[small] = h[small], h[idx]
            swaps += 1
            idx = small
        else:
            break
    return swaps


def _heap_ops_1(init_arr, ops):
    """1-indexed min-heap operations; ops is list of ('ins', k) or ('pop',)."""
    h = [None] + list(init_arr)
    total_swaps = 0
    for op in ops:
        if op[0] == "ins":
            h.append(op[1])
            total_swaps += _heap_sift_up_1(h, len(h) - 1)
        elif op[0] == "pop":
            h[1] = h[-1]
            h.pop()
            if len(h) > 1:
                total_swaps += _heap_sift_down_1(h, len(h) - 1, 1)
    return h[1:], total_swaps


def _heap_ops_0(init_arr, ops):
    """0-indexed independent min-heap implementation."""
    h = list(init_arr)
    swaps = 0
    for op in ops:
        if op[0] == "ins":
            h.append(op[1])
            i = len(h) - 1
            while i > 0:
                p = (i - 1) // 2
                if h[i] < h[p]:
                    h[i], h[p] = h[p], h[i]
                    swaps += 1
                    i = p
                else:
                    break
        elif op[0] == "pop":
            h[0] = h[-1]
            h.pop()
            i = 0
            n = len(h)
            while 2 * i + 1 < n:
                l = 2 * i + 1
                r = l + 1
                s = r if (r < n and h[r] < h[l]) else l
                if h[s] < h[i]:
                    h[i], h[s] = h[s], h[i]
                    swaps += 1
                    i = s
                else:
                    break
    for i in range(n_len := len(h)):
        if 2 * i + 1 < n_len:
            assert h[i] <= h[2 * i + 1]
        if 2 * i + 2 < n_len:
            assert h[i] <= h[2 * i + 2]
    return h, swaps


def _heapify_1(arr):
    h = [None] + list(arr)
    n = len(arr)
    swaps = 0
    for i in range(n // 2, 0, -1):
        swaps += _heap_sift_down_1(h, n, i)
    return h[1:], swaps


def _heapify_0(arr):
    h = list(arr)
    n = len(h)
    swaps = 0
    for start in range(n // 2 - 1, -1, -1):
        i = start
        while 2 * i + 1 < n:
            l = 2 * i + 1
            r = l + 1
            s = r if (r < n and h[r] < h[l]) else l
            if h[s] < h[i]:
                h[i], h[s] = h[s], h[i]
                swaps += 1
                i = s
            else:
                break
    return h, swaps


def _make_valid_heap(rng, n):
    vals = rng.sample(range(5, 95), n)
    h, _ = _heapify_1(vals)
    return h


def t_binary_heap(level, variant, rng):
    if level == 0:
        if variant == 2:
            n = rng.randint(15, 63)
            h1 = n.bit_length() - 1
            h2 = int(math.floor(math.log2(n)))
            stem = (
                f"What is the height of a binary min-heap containing {n} elements, "
                f"where height is the number of edges on the longest root-to-leaf path (a 1-element heap has height 0)?"
            )
            sol = (
                f"A complete binary tree with n nodes has height floor(log2(n)).\n"
                f"For n = {n}, 2^{h1} = {2**h1} <= {n} < {2**(h1+1)}, so the height is {h1}."
            )
            return dict(stem=stem, value=h1, check=h2, solution=sol, mistakes=[],
                        checked_by="bit_length()-1 vs floor(log2(n))")

        base = _make_valid_heap(rng, 6)
        new_k = rng.randint(1, base[0] - 1) if base[0] > 3 else 1
        while new_k in base:
            new_k += 1
        if new_k >= base[2]:
            return None
        arr1, sw1 = _heap_ops_1(base, [("ins", new_k)])
        arr2, sw2 = _heap_ops_0(base, [("ins", new_k)])
        assert arr1 == arr2 and sw1 == sw2
        if variant == 0:
            stem = (
                f"A 1-indexed binary min-heap is stored as {base}. "
                f"How many element swaps occur while inserting key {new_k}?"
            )
            sol = (
                f"Append {new_k} at index 7 (parent index 3, value {base[2]}).\n"
                f"Sifting {new_k} up swaps along indices 7 -> 3 -> 1 as needed, performing {sw1} swap(s)."
            )
            return dict(stem=stem, value=sw1, check=sw2, solution=sol, mistakes=[],
                        checked_by="1-indexed heap vs 0-indexed heap")
        # variant 1 MCQ: array after insert
        w_no_swap = base + [new_k]
        w_one_swap = list(base) + [new_k]
        w_one_swap[2], w_one_swap[6] = w_one_swap[6], w_one_swap[2]
        w_sorted = sorted(arr1)
        w_swap_sib = list(arr1)
        w_swap_sib[1], w_swap_sib[2] = w_swap_sib[2], w_swap_sib[1]
        mistakes = [
            (str(w_no_swap), "Appended the new key without sifting it up."),
            (str(w_one_swap), "Stopped sifting up after only one swap with the parent."),
            (str(w_sorted), "Sorted the entire array instead of restoring only the heap path."),
            (str(w_swap_sib), "Swapped with a sibling instead of strictly moving up to the parent."),
        ]
        stem = (
            f"A 1-indexed binary min-heap is stored as {base}. "
            f"What is the resulting 1-indexed heap array after inserting {new_k}?"
        )
        sol = (
            f"Insert {new_k} at index 7 (child of index 3) and sift up while smaller than its parent.\n"
            f"The resulting min-heap array is {arr1}."
        )
        return dict(stem=stem, value=str(arr1), check=str(arr2), solution=sol, mistakes=mistakes,
                    checked_by="1-indexed heap vs 0-indexed heap", force_mcq=True)

    if level == 1:
        if variant == 0:
            arr = rng.sample(range(5, 95), 8)
            h1, sw1 = _heapify_1(arr)
            h2, sw2 = _heapify_0(arr)
            assert h1 == h2 and sw1 == sw2
            stem = (
                f"Floyd's bottom-up build-min-heap (heapify) runs from index floor(n/2) down to 1 on the 1-indexed array {arr}. "
                f"How many element swaps are performed in total?"
            )
            sol = (
                f"Sift down nodes at indices 4, 3, 2, 1 in order, swapping each with its smaller child when needed.\n"
                f"Counting swaps at every sift-down step gives {sw1} swap(s), yielding {h1}."
            )
            return dict(stem=stem, value=sw1, check=sw2, solution=sol, mistakes=[],
                        checked_by="1-indexed heapify vs 0-indexed heapify")
        base = _make_valid_heap(rng, 7)
        arr1, sw1 = _heap_ops_1(base, [("pop",)])
        arr2, sw2 = _heap_ops_0(base, [("pop",)])
        assert arr1 == arr2 and sw1 == sw2
        if sw1 < 2:
            return None
        if variant == 2:
            stem = (
                f"A 1-indexed binary min-heap is stored as {base}. "
                f"How many element swaps occur during a single extract-min operation (moving the last element to index 1 and sifting down)?"
            )
            sol = (
                f"Move {base[-1]} to index 1 (replacing {base[0]}), then sift down toward the smaller child at each step.\n"
                f"This requires {sw1} swap(s) and produces {arr1}."
            )
            return dict(stem=stem, value=sw1, check=sw2, solution=sol, mistakes=[],
                        checked_by="1-indexed extract-min vs 0-indexed extract-min")
        # variant 1 MCQ: array after extract-min
        w_shift = base[1:]
        w_no_last = [base[0]] + arr1[1:]
        # Mistake: picked larger child at root
        h_wrong = [None] + list(base)
        h_wrong[1] = h_wrong[-1]
        h_wrong.pop()
        lg = 3 if h_wrong[3] > h_wrong[2] else 2
        h_wrong[1], h_wrong[lg] = h_wrong[lg], h_wrong[1]
        w_big = h_wrong[1:]
        w_sorted = sorted(arr1)
        mistakes = [
            (str(w_shift), "Shifted remaining elements left instead of moving the last element to the root and sifting down."),
            (str(w_big), "Swapped with the larger child instead of the smaller child during sift-down."),
            (str(w_sorted), "Sorted the remaining array instead of performing a single sift-down."),
            (str(w_no_last), "Failed to update the root properly during extract-min."),
        ]
        stem = (
            f"A 1-indexed binary min-heap is stored as {base}. "
            f"What is the resulting 1-indexed heap array after one extract-min operation?"
        )
        sol = (
            f"Remove {base[0]}, place {base[-1]} at index 1, and sift down by repeatedly swapping with the smaller child.\n"
            f"The resulting min-heap array is {arr1}."
        )
        return dict(stem=stem, value=str(arr1), check=str(arr2), solution=sol, mistakes=mistakes,
                    checked_by="1-indexed extract-min vs 0-indexed extract-min", force_mcq=True)

    # Level 2 (hard)
    if variant == 2:
        arr = rng.sample(range(5, 95), 9)
        h_seq1, sw_seq1 = _heap_ops_1([], [("ins", k) for k in arr])
        h_seq2, sw_seq2 = _heap_ops_0([], [("ins", k) for k in arr])
        h_bot1, sw_bot1 = _heapify_1(arr)
        h_bot2, sw_bot2 = _heapify_0(arr)
        assert sw_seq1 == sw_seq2 and sw_bot1 == sw_bot2
        diff1 = sw_seq1 - sw_bot1
        diff2 = sw_seq2 - sw_bot2
        stem = (
            f"Consider the key sequence {arr}. Let S_ins be the total swaps needed to build a binary min-heap "
            f"by sequential insertion into an empty heap, and let S_bot be the swaps used by Floyd's bottom-up heapify "
            f"on {arr} (1-indexed). Compute S_ins - S_bot."
        )
        sol = (
            f"Sequential insertion performs S_ins = {sw_seq1} swaps.\n"
            f"Bottom-up heapify performs S_bot = {sw_bot1} swaps, so S_ins - S_bot = {diff1}."
        )
        return dict(stem=stem, value=diff1, check=diff2, solution=sol, mistakes=[],
                    checked_by="1-indexed sequential/heapify vs 0-indexed")

    keys = rng.sample(range(10, 95), 7)
    ops = [("ins", k) for k in keys] + [("pop",)]
    if variant == 1:
        ops.append(("pop",))
    arr1, sw1 = _heap_ops_1([], ops)
    arr2, sw2 = _heap_ops_0([], ops)
    assert arr1 == arr2 and sw1 == sw2
    if variant == 0:
        stem = (
            f"Starting from an empty binary min-heap, insert the keys {keys} in order and then perform one extract-min. "
            f"How many element swaps occur across all operations combined?"
        )
        sol = (
            f"Inserting {keys} one by one builds the min-heap with sift-up swaps, and extract-min sifts the last element down.\n"
            f"Summing swaps across all 8 operations gives {sw1}."
        )
        return dict(stem=stem, value=sw1, check=sw2, solution=sol, mistakes=[],
                    checked_by="1-indexed sequence vs 0-indexed sequence")
    # variant 1 MCQ: array after 7 inserts and 2 extract-mins
    w_one_pop, _ = _heap_ops_1([], [("ins", k) for k in keys] + [("pop",)])
    w_bot, _ = _heapify_1(sorted(keys)[2:])
    w_sorted = sorted(arr1)
    w_swap = list(arr1)
    w_swap[1], w_swap[2] = w_swap[2], w_swap[1]
    mistakes = [
        (str(w_sorted), "Sorted the remaining 5 elements instead of maintaining heap order."),
        (str(w_one_pop[:-1]), "Performed only one extract-min (or miscounted heap size)."),
        (str(w_swap), "Swapped two children during the final sift-down."),
        (str(w_bot), "Built bottom-up on the remaining keys instead of executing sequential inserts and pops."),
    ]
    if len({str(arr1), str(w_sorted), str(w_one_pop[:-1]), str(w_swap), str(w_bot)}) < 4:
        return None
    stem = (
        f"Starting from an empty 1-indexed binary min-heap, insert the keys {keys} in order "
        f"and then perform two extract-min operations. What is the resulting heap array?"
    )
    sol = (
        f"After inserting all 7 keys, two extract-min operations remove the two smallest keys ({sorted(keys)[:2]}).\n"
        f"Sifting down after each removal leaves the 1-indexed min-heap {arr1}."
    )
    return dict(stem=stem, value=str(arr1), check=str(arr2), solution=sol, mistakes=mistakes,
                checked_by="1-indexed sequence vs 0-indexed sequence", force_mcq=True)


# ---------- 7. c_bitwise_operators ----------

def t_c_bitwise_operators(level, variant, rng):
    if level == 0:
        a = rng.randint(5, 29)
        b = rng.randint(5, 29)
        c = rng.randint(1, 15)
        if variant == 0:
            code = f"int a = {a}, b = {b}, c = {c};\nprintf(\"%d\\n\", (a & b) | (a ^ c));"
            val = (a & b) | (a ^ c)
            sol = (
                f"Evaluate bitwise AND ({a} & {b} = {a & b}) and bitwise XOR ({a} ^ {c} = {a ^ c}).\n"
                f"Taking their bitwise OR gives {a & b} | {a ^ c} = {val}."
            )
        elif variant == 1:
            sh = rng.randint(1, 3)
            code = f"unsigned int a = {a}, b = {b};\nprintf(\"%u\\n\", (a << {sh}) ^ (b >> 1));"
            val = (a << sh) ^ (b >> 1)
            mistakes = [
                ((a << sh) | (b >> 1), "Used bitwise OR instead of bitwise XOR."),
                ((a >> sh) ^ (b << 1), "Reversed the shift directions."),
                ((a * sh) ^ (b // 2), "Multiplied by the shift count instead of multiplying by 2^shift."),
                ((a << sh) & (b >> 1), "Used bitwise AND instead of bitwise XOR."),
            ]
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            sol = (
                f"Left-shifting {a} by {sh} gives {a << sh}, and right-shifting {b} by 1 gives {b >> 1}.\n"
                f"Bitwise XOR yields {a << sh} ^ {b >> 1} = {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="direct Python bitwise vs mini-C interpreter")
        else:
            sh = rng.randint(1, 3)
            code = f"unsigned int x = {a}, y = {c};\nprintf(\"%u\\n\", ((~x) & 0x0F) | (y << {sh}));"
            val = ((~a) & 0x0F) | (c << sh)
            sol = (
                f"Masking ~{a} with 0x0F flips the lowest 4 bits of {a} (yielding {(~a) & 0x0F}).\n"
                f"ORing with {c} << {sh} = {c << sh} prints {val}."
            )
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="direct Python bitwise vs mini-C interpreter")

    if level == 1:
        a = rng.randint(3, 12)
        b = rng.randint(2, 9)
        c = rng.randint(1, 15)
        if variant == 0:
            # + binds tighter than <<
            code = f"int a = {a}, b = {b};\nprintf(\"%d\\n\", a + b << 2);"
            val = (a + b) << 2
            sol = (
                f"In C, addition (+) has higher precedence than left shift (<<), so the expression parses as ({a} + {b}) << 2.\n"
                f"Computing {a + b} << 2 gives {val}."
            )
        elif variant == 1:
            # & binds tighter than |, == binds tighter than &
            code = f"int a = {a}, b = {b}, c = {c};\nprintf(\"%d\\n\", a | b & c);"
            val = a | (b & c)
            mistakes = [
                ((a | b) & c, "Evaluated bitwise OR before bitwise AND instead of giving & higher precedence."),
                ((a & b) | c, "Swapped operands of | and &."),
                (int(bool(a) or (bool(b) and bool(c))), "Treated bitwise operators as logical || and &&."),
                (a ^ (b & c), "Used XOR instead of OR."),
            ]
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            sol = (
                f"Bitwise AND (&) has higher precedence than bitwise OR (|), so it evaluates {a} | ({b} & {c}).\n"
                f"Since {b} & {c} = {b & c}, the result is {a} | {b & c} = {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="direct Python bitwise vs mini-C interpreter")
        else:
            # == binds tighter than &
            b_val = rng.choice([a, a + 1])
            code = f"int a = {a}, b = {b_val}, c = {c | 1};\nprintf(\"%d\\n\", c & a == b);"
            val = (c | 1) & int(a == b_val)
            sol = (
                f"Equality (==) has higher precedence than bitwise AND (&), so this parses as c & (a == b).\n"
                f"Since ({a} == {b_val}) evaluates to {int(a == b_val)}, {c | 1} & {int(a == b_val)} = {val}."
            )
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="direct Python bitwise vs mini-C interpreter")

    # Level 2 (hard)
    if variant == 0:
        x0 = rng.randint(10, 60)
        code = (
            f"unsigned int x = {x0};\n"
            f"x = x ^ (x >> 1);\n"
            f"x = x & (x - 1);\n"
            f"printf(\"%u\\n\", x);"
        )
        g = x0 ^ (x0 >> 1)
        val = g & (g - 1)
        sol = (
            f"First, x ^ (x >> 1) converts {x0} to its Gray code {g}.\n"
            f"Next, x & (x - 1) clears the lowest set bit of {g}, printing {val}."
        )
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="direct Python bitwise vs mini-C interpreter")
    if variant == 1:
        x0 = rng.randint(20, 120)
        m = rng.choice([3, 5, 7])
        code = (
            f"unsigned int x = {x0};\n"
            f"unsigned int y = (x & 0x0F) << 4 | (x >> 4);\n"
            f"printf(\"%u\\n\", y ^ {m});"
        )
        y = ((x0 & 0x0F) << 4) | (x0 >> 4)
        val = y ^ m
        mistakes = [
            ((((x0 >> 4) << 4) | (x0 & 0x0F)) ^ m, "Shifted the wrong nibble or forgot to swap the 4-bit halves."),
            (y | m, "Used bitwise OR instead of XOR with the final constant."),
            ((((x0 & 0x0F) << 4) ^ (x0 >> 4)) ^ m, "Wait-check nibble shift") if False else (((x0 & 0xF0) | (x0 & 0x0F)) ^ m, "Failed to shift the nibbles when swapping."),
            (y + m, "Added the final constant instead of XORing it."),
        ]
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"The expression swaps the lower and upper 4-bit nibbles of {x0} (0x{x0:02x}) to form y = {y} (0x{y:02x}).\n"
            f"XORing with {m} yields {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="direct Python bitwise vs mini-C interpreter")
    # variant 2: combines c_bitwise_operators + c_arithmetic_operators
    a = rng.randint(4, 15)
    b = rng.randint(2, 7)
    c = rng.randint(3, 9)
    code = (
        f"int a = {a}, b = {b}, c = {c};\n"
        f"int r = (a + b << 1) ^ (a * c & 0x0F);\n"
        f"printf(\"%d\\n\", r + b % 3);"
    )
    r_val = ((a + b) << 1) ^ ((a * c) & 0x0F)
    val = r_val + (b % 3)
    stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
    chk = run_c_snippet(stem)
    sol = (
        f"Arithmetic (+, *) has higher precedence than << and &: ({a}+{b})<<1 = {(a+b)<<1}, ({a}*{c})&15 = {(a*c)&15}.\n"
        f"XORing gives r = {r_val}, and adding {b} % 3 = {b % 3} prints {val}."
    )
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="direct Python vs mini-C interpreter",
                extra_skills=[{"skill": "c_bitwise_operators", "w": 0.6}, {"skill": "c_arithmetic_operators", "w": 0.4}])


# ---------- 8. c_arithmetic_operators ----------

def t_c_arithmetic_operators(level, variant, rng):
    if level == 0:
        a = rng.randint(10, 30)
        b = rng.randint(7, 25)
        c = rng.randint(2, 6)
        d = rng.randint(2, 5)
        e = rng.randint(5, 19)
        f = rng.randint(3, 7)
        if variant == 0:
            code = f"int r = {a} + {b} / {c} * {d} - {e} % {f};\nprintf(\"%d\\n\", r);"
            val = a + (b // c) * d - (e % f)
            sol = (
                f"Division, multiplication, and modulo evaluate left-to-right before + and -.\n"
                f"{b}/{c}*{d} = {(b//c)*d} and {e}%{f} = {e%f}, so {a} + {(b//c)*d} - {e%f} = {val}."
            )
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="direct Python vs mini-C interpreter")
        if variant == 1:
            code = f"int r = {a} - {b} / {c} + {e} % {f} * {d};\nprintf(\"%d\\n\", r);"
            val = a - (b // c) + (e % f) * d
            mistakes = [
                (a - b // (c + e % f) * d, "Grouped addition before division."),
                (int(a - (b / c) + (e % f) * d), "Used floating-point division instead of truncating integer division.")
                if b % c != 0 else (a - (b // c) + (e // f) * d, "Used quotient / instead of remainder %."),
                (a - ((b // c) + (e % f) * d), "Negated the entire suffix after subtraction."),
                (a - (b // c) + (e % (f * d)), "Multiplied f*d before taking modulo %."),
            ]
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            sol = (
                f"Integer division {b}/{c} = {b//c} and ({e}%{f})*{d} = {(e%f)*d} evaluate first.\n"
                f"Then {a} - {b//c} + {(e%f)*d} = {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="direct Python vs mini-C interpreter")
        code = f"int x = {a}, y = {c};\nx += y * {d};\ny = x % {f};\nprintf(\"%d\\n\", x - y);"
        x = a + c * d
        y = x % f
        val = x - y
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"x += {c} * {d} updates x to {x}.\n"
            f"Then y = {x} % {f} = {y}, and {x} - {y} = {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="direct Python vs mini-C interpreter")

    if level == 1:
        x0 = rng.randint(3, 12)
        y0 = rng.randint(3, 12)
        if variant == 0:
            code = (
                f"int x = {x0}, y = {y0};\n"
                f"int z = ++x * y-- + x / 2;\n"
                f"printf(\"%d\\n\", z + y);"
            )
            x1 = x0 + 1
            z = x1 * y0 + (x1 // 2)
            y1 = y0 - 1
            val = z + y1
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            sol = (
                f"++x increments x to {x1} before multiplying by y's old value {y0}, while y becomes {y1}.\n"
                f"Thus z = {x1}*{y0} + ({x1}/2) = {z}, and z + {y1} = {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="direct Python vs mini-C interpreter")
        if variant == 1:
            num = -rng.randint(11, 29)
            den = rng.randint(3, 6)
            if num % den == 0:
                num -= 1
            code = f"int a = {num}, b = {den};\nprintf(\"%d\\n\", (a / b) * 10 + (a % b));"
            q = _c_div(num, den)
            r = _c_mod(num, den)
            val = q * 10 + r
            # Distractor: Python floor division instead of C truncation toward zero
            q_py, r_py = divmod(num, den)
            mistakes = [
                (q_py * 10 + r_py, "Used floor division (rounding toward -infinity) instead of C truncation toward zero."),
                (q * 10 + abs(r), "Made the remainder positive instead of matching the dividend's sign."),
                ((q - 1) * 10 + r, "Miscomputed integer division quotient."),
                (q * 10 - r, "Flipped the sign of the remainder."),
            ]
            stem = f"What integer does the following C snippet print (C99/C11 semantics)?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            sol = (
                f"In C99/C11, integer division truncates toward zero: {num}/{den} = {q}, and {num}%{den} = {r}.\n"
                f"Therefore ({q}) * 10 + ({r}) = {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="C99 truncation vs mini-C interpreter")
        code = (
            f"int a = {x0}, b = {y0};\n"
            f"int c = a++ - --b;\n"
            f"printf(\"%d\\n\", a * b + c);"
        )
        c_val = x0 - (y0 - 1)
        val = (x0 + 1) * (y0 - 1) + c_val
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"a++ returns {x0} (then a={x0+1}) and --b sets b={y0-1}, so c = {x0} - {y0-1} = {c_val}.\n"
            f"Finally ({x0+1}) * ({y0-1}) + {c_val} = {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="direct Python vs mini-C interpreter")

    # Level 2 (hard)
    a0 = rng.randint(4, 12)
    b0 = rng.randint(2, 7)
    c0 = rng.randint(3, 9)
    if variant == 0:
        code = (
            f"int a = {a0}, b = {b0}, c = {c0};\n"
            f"int k = (b += 3) > {a0 - 1} ? (a++ % b) : (--a * 2);\n"
            f"printf(\"%d\\n\", a + b + k);"
        )
        b1 = b0 + 3
        if b1 > a0 - 1:
            k = a0 % b1
            a1 = a0 + 1
        else:
            a1 = a0 - 1
            k = a1 * 2
        val = a1 + b1 + k
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"b += 3 sets b = {b1}; comparing {b1} > {a0 - 1} selects only the {'true' if b1 > a0 - 1 else 'false'} branch.\n"
            f"Only the chosen branch's side effect on a runs, leaving a={a1}, b={b1}, k={k}, sum = {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="direct Python vs mini-C interpreter")
    if variant == 1:
        code = (
            f"int x = {a0}, y = {b0}, z = 0;\n"
            f"z = (x > y && ++y > 3) + (x < y || ++x > 20);\n"
            f"printf(\"%d\\n\", x * 10 + y + z);"
        )
        cond1 = int(a0 > b0 and (b0 + 1) > 3)
        y1 = b0 + 1 if a0 > b0 else b0
        if a0 < y1:
            cond2 = 1
            x1 = a0
        else:
            x1 = a0 + 1
            cond2 = int(x1 > 20)
        z = cond1 + cond2
        val = x1 * 10 + y1 + z
        # Distractor: evaluated ++x even when left side of || was true, or skipped ++x
        mistakes = [
            (a0 * 10 + b0 + int(a0 > b0 and b0 > 3), "Ignored short-circuit side effects ++y and ++x."),
            ((a0 + 1) * 10 + (b0 + 1) + 2, "Assumed both relational expressions evaluate to 1."),
            (x1 * 10 + y1, "Forgot to add z to the final result."),
            ((a0 + (0 if a0 < b0 else 1)) * 10 + y1 + z, "Used initial y instead of updated y in the second test."),
        ]
        if len({val, *(m[0] for m in mistakes)}) < 4:
            return None
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"In &&, since {a0} > {b0} is true, ++y runs (y={y1}) and gives {cond1}.\n"
            f"In ||, {a0} < {y1} is {'true (short-circuit)' if a0 < y1 else f'false so ++x runs (x={x1})'}, giving z={z} and total {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="short-circuit trace vs mini-C interpreter", force_mcq=True)
    # variant 2: combined c_arithmetic_operators + c_bitwise_operators
    code = (
        f"int a = {a0}, b = {b0};\n"
        f"int c = (++a * 2) | (b++ << 1);\n"
        f"printf(\"%d\\n\", c - a + b);"
    )
    a1 = a0 + 1
    b1 = b0 + 1
    c_val = (a1 * 2) | (b0 << 1)
    val = c_val - a1 + b1
    stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
    chk = run_c_snippet(stem)
    sol = (
        f"++a sets a={a1} (using {a1}*2 = {a1*2}); b++ uses {b0} (giving {b0}<<1 = {b0<<1}) and sets b={b1}.\n"
        f"Thus c = {a1*2} | {b0<<1} = {c_val}, and {c_val} - {a1} + {b1} = {val}."
    )
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="direct Python vs mini-C interpreter",
                extra_skills=[{"skill": "c_arithmetic_operators", "w": 0.6}, {"skill": "c_bitwise_operators", "w": 0.4}])


# ---------- 9. byte_ordering_endianness ----------

def _distinct_hex_bytes(rng):
    bs = rng.sample(range(0x11, 0xEF), 4)
    val = (bs[0] << 24) | (bs[1] << 16) | (bs[2] << 8) | bs[3]
    return val, bs  # bs[0]=MSB .. bs[3]=LSB


def t_byte_ordering_endianness(level, variant, rng):
    base = rng.choice([0x1000, 0x2000, 0x4000, 0x8000])
    val, bs = _distinct_hex_bytes(rng)
    le_bytes = list(val.to_bytes(4, "little"))
    be_bytes = list(val.to_bytes(4, "big"))
    assert le_bytes == list(reversed(bs)) and be_bytes == bs

    if level == 0:
        off = rng.randrange(4)
        endian = "little-endian" if variant % 2 == 0 else "big-endian"
        b1 = le_bytes[off] if endian == "little-endian" else be_bytes[off]
        b2 = ((val >> (8 * off)) & 0xFF) if endian == "little-endian" else ((val >> (8 * (3 - off))) & 0xFF)
        if variant == 1:
            # MCQ in hex
            stem = (
                f"The 32-bit value 0x{val:08X} is stored at byte address 0x{base:04X} in {endian} byte order. "
                f"What byte is stored at address 0x{base + off:04X}?"
            )
            mistakes = [
                (f"0x{b:02X}",
                 f"This is the byte at offset +{j} in big-endian (offset +{3 - j} in little-endian), not offset +{off} in {endian}.")
                for j, b in enumerate(bs) if b != b1
            ]
            sol = (
                f"In {endian} order, bytes at 0x{base:04X}..0x{base+3:04X} are "
                + ", ".join(f"0x{b:02X}" for b in (le_bytes if endian == "little-endian" else be_bytes)) + ".\n"
                f"Therefore address 0x{base + off:04X} holds 0x{b1:02X}."
            )
            return dict(stem=stem, value=f"0x{b1:02X}", check=f"0x{b2:02X}", solution=sol,
                        mistakes=mistakes, checked_by="to_bytes vs bit-shift extraction", force_mcq=True)
        stem = (
            f"The 32-bit unsigned integer 0x{val:08X} is stored starting at byte address 0x{base:04X} in {endian} byte order. "
            f"What is the byte value stored at address 0x{base + off:04X}? Give the answer in decimal."
        )
        sol = (
            f"In {endian} order, address 0x{base + off:04X} holds 0x{b1:02X}.\n"
            f"Converting 0x{b1:02X} to decimal gives {b1}."
        )
        return dict(stem=stem, value=b1, check=b2, solution=sol, mistakes=[],
                    checked_by="to_bytes vs bit-shift extraction")

    if level == 1:
        if variant == 1:
            # MCQ: store little-endian, read back as big-endian 32-bit value
            swapped = int.from_bytes(val.to_bytes(4, "little"), "big")
            chk = ((bs[3] << 24) | (bs[2] << 16) | (bs[1] << 8) | bs[0])
            w1 = val
            w2 = ((bs[1] << 24) | (bs[0] << 16) | (bs[3] << 8) | bs[2])
            w3 = ((bs[2] << 24) | (bs[3] << 16) | (bs[0] << 8) | bs[1])
            mistakes = [
                (f"0x{w1:08X}", "Did not reverse the byte order."),
                (f"0x{w2:08X}", "Swapped 16-bit halfwords instead of reversing all 4 bytes."),
                (f"0x{w3:08X}", "Swapped bytes within each 16-bit halfword instead of across all 4 bytes."),
            ]
            stem = (
                f"A 32-bit value 0x{val:08X} is written to memory at 0x{base:04X} in little-endian order, "
                f"and then read back from 0x{base:04X} as a 32-bit big-endian integer. What value is read?"
            )
            sol = (
                f"Little-endian writes bytes [0x{bs[3]:02X}, 0x{bs[2]:02X}, 0x{bs[1]:02X}, 0x{bs[0]:02X}] at 0x{base:04X}..0x{base+3:04X}.\n"
                f"Reading those 4 bytes in big-endian order gives 0x{swapped:08X}."
            )
            return dict(stem=stem, value=f"0x{swapped:08X}", check=f"0x{chk:08X}", solution=sol,
                        mistakes=mistakes, checked_by="int.from_bytes vs byte-shift assembly", force_mcq=True)
        val2, bs2 = _distinct_hex_bytes(rng)
        off = rng.randrange(4)
        endian = "little-endian" if variant == 0 else "big-endian"
        arr_bytes = val.to_bytes(4, "little" if endian == "little-endian" else "big") + val2.to_bytes(4, "little" if endian == "little-endian" else "big")
        b1 = arr_bytes[4 + off]
        b2 = ((val2 >> (8 * off)) & 0xFF) if endian == "little-endian" else ((val2 >> (8 * (3 - off))) & 0xFF)
        stem = (
            f"An array uint32_t arr[2] = {{0x{val:08X}, 0x{val2:08X}}} is stored at byte address 0x{base:04X} in {endian} order. "
            f"What byte is at address 0x{base + 4 + off:04X}? Give the answer in decimal."
        )
        sol = (
            f"Element arr[1] = 0x{val2:08X} starts at 0x{base + 4:04X}.\n"
            f"At offset +{off} in {endian} order sits byte 0x{b1:02X}, which is {b1} in decimal."
        )
        return dict(stem=stem, value=b1, check=b2, solution=sol, mistakes=[],
                    checked_by="byte array indexing vs bit-shift extraction")

    # Level 2 (hard): cross-endian 16-bit slice read
    off = rng.choice([1, 2])
    write_end = "little-endian" if variant != 2 else "big-endian"
    read_end = "big-endian" if write_end == "little-endian" else "little-endian"
    mem = val.to_bytes(4, "little" if write_end == "little-endian" else "big")
    slice2 = mem[off:off + 2]
    res1 = int.from_bytes(slice2, "big" if read_end == "big-endian" else "little")
    # Independent check
    b_arr = [((val >> (8 * i)) & 0xFF) for i in range(4)] if write_end == "little-endian" else [((val >> (8 * (3 - i))) & 0xFF) for i in range(4)]
    res2 = (b_arr[off] << 8) | b_arr[off + 1] if read_end == "big-endian" else (b_arr[off + 1] << 8) | b_arr[off]
    if variant == 1:
        w_same_end = int.from_bytes(slice2, "little" if write_end == "little-endian" else "big")
        w_off0 = int.from_bytes(mem[0:2], "big" if read_end == "big-endian" else "little")
        w_swap_other = int.from_bytes(val.to_bytes(4, "big" if write_end == "little-endian" else "little")[off:off+2],
                                      "big" if read_end == "big-endian" else "little")
        mistakes = [
            (f"0x{w_same_end:04X}", f"Read the 16-bit slice using {write_end} instead of {read_end}."),
            (f"0x{w_off0:04X}", "Read from offset +0 instead of the requested offset."),
            (f"0x{w_swap_other:04X}", f"Stored the 32-bit integer in {read_end} instead of {write_end}."),
        ]
        stem = (
            f"The 32-bit value 0x{val:08X} is stored at byte address 0x{base:04X} in {write_end} order. "
            f"A 16-bit unsigned integer is then read starting at address 0x{base + off:04X} in {read_end} order. "
            f"What 16-bit hexadecimal value is read?"
        )
        sol = (
            f"Bytes at 0x{base+off:04X} and 0x{base+off+1:04X} are 0x{slice2[0]:02X} and 0x{slice2[1]:02X}.\n"
            f"Interpreting them as {read_end} produces 0x{res1:04X}."
        )
        return dict(stem=stem, value=f"0x{res1:04X}", check=f"0x{res2:04X}", solution=sol,
                    mistakes=mistakes, checked_by="from_bytes slice vs shift-mask", force_mcq=True)
    stem = (
        f"The 32-bit unsigned integer 0x{val:08X} is stored at address 0x{base:04X} in {write_end} order. "
        f"A 16-bit unsigned integer is then read from addresses 0x{base + off:04X} and 0x{base + off + 1:04X} in {read_end} order. "
        f"What is the resulting 16-bit value in decimal?"
    )
    sol = (
        f"In {write_end} layout, addresses 0x{base+off:04X} and 0x{base+off+1:04X} hold 0x{slice2[0]:02X} and 0x{slice2[1]:02X}.\n"
        f"Reading as {read_end} yields 0x{res1:04X}, which is {res1} in decimal."
    )
    return dict(stem=stem, value=res1, check=res2, solution=sol, mistakes=[],
                checked_by="from_bytes slice vs shift-mask")


# ---------- 10. bipartite_matching ----------

def _kuhn_matching(nu, nv, edges):
    adj = [[] for _ in range(nu)]
    for u, v in edges:
        adj[u].append(v)
    match_v = [-1] * nv

    def dfs(u, vis):
        for v in adj[u]:
            if not vis[v]:
                vis[v] = True
                if match_v[v] == -1 or dfs(match_v[v], vis):
                    match_v[v] = u
                    return True
        return False

    return sum(1 for u in range(nu) if dfs(u, [False] * nv))


def _hall_matching(nu, edges):
    """Exact maximum matching size via Hall's deficiency over all subsets of U."""
    nbrs = [0] * nu
    for u, v in edges:
        nbrs[u] |= (1 << v)
    best_def = 0
    for mask in range(1, 1 << nu):
        n_mask = 0
        s_cnt = 0
        for u in range(nu):
            if (mask >> u) & 1:
                s_cnt += 1
                n_mask |= nbrs[u]
        d = s_cnt - n_mask.bit_count()
        if d > best_def:
            best_def = d
    return nu - best_def


def _greedy_matching(nu, nv, edges):
    adj = [[] for _ in range(nu)]
    for u, v in edges:
        adj[u].append(v)
    used_v = set()
    cnt = 0
    for u in range(nu):
        for v in adj[u]:
            if v not in used_v:
                used_v.add(v)
                cnt += 1
                break
    return cnt


def t_bipartite_matching(level, variant, rng):
    if level == 0:
        nu, nv, ne = 3, 3, 5
    elif level == 1:
        nu, nv, ne = 4, 4, 7
    else:
        nu, nv, ne = 5, 5, 9

    for _ in range(40):
        all_pairs = [(u, v) for u in range(nu) for v in range(nv)]
        edges = sorted(rng.sample(all_pairs, ne))
        m1 = _kuhn_matching(nu, nv, edges)
        m2 = _hall_matching(nu, edges)
        gr = _greedy_matching(nu, nv, edges)
        assert m1 == m2
        if level >= 1 and gr >= m1:
            continue
        edge_str = ", ".join(f"(u{u}, v{v})" for u, v in edges)
        if variant == 1:
            cands = [
                (gr, "Stopped at a greedy matching without finding an augmenting path.") if gr != m1 else (m1 - 1, "Missed an augmenting path by 1."),
                (min(nu, nv) if m1 < min(nu, nv) else m1 - 1, "Assumed a perfect matching exists without checking bottlenecks."),
                (max(1, m1 - 2), "Counted only a disjoint subset of edges."),
                (m1 + 1, "Exceeded the bottleneck capacity (Hall's condition limit)."),
            ]
            # Deduplicate mistakes
            seen = {m1}
            mistakes = []
            for wv, wr in cands:
                if wv not in seen and wv >= 0:
                    seen.add(wv)
                    mistakes.append((wv, wr))
            if len(mistakes) < 3:
                continue
            stem = (
                f"Consider a bipartite graph with parts U = {{u0..u{nu-1}}} and V = {{v0..v{nv-1}}} "
                f"and edge list {{{edge_str}}}. What is the size of a maximum matching?"
            )
            sol = (
                f"A greedy pass matches only {gr} pair(s), leaving an augmenting path in the graph.\n"
                f"Augmenting along alternating paths (confirmed by Hall's deficiency bound) gives maximum matching size {m1}."
            )
            return dict(stem=stem, value=m1, check=m2, solution=sol, mistakes=mistakes[:4],
                        checked_by="Kuhn DFS vs Hall deficiency", force_mcq=True)
        if level == 2 and variant == 2:
            # Minimum vertex cover size via Konig's theorem
            stem = (
                f"A bipartite graph has parts U = {{u0..u{nu-1}}} and V = {{v0..v{nv-1}}} with edges {{{edge_str}}}. "
                f"By Konig's theorem, what is the size of a minimum vertex cover (equal to the maximum matching size)?"
            )
            sol = (
                f"By Konig's theorem, in any bipartite graph the minimum vertex cover size equals the maximum matching size.\n"
                f"Finding a maximum matching yields size {m1}."
            )
            return dict(stem=stem, value=m1, check=m2, solution=sol, mistakes=[],
                        checked_by="Kuhn DFS vs Hall deficiency")
        stem = (
            f"Find the maximum matching size of the bipartite graph with U = {{u0..u{nu-1}}}, "
            f"V = {{v0..v{nv-1}}}, and edges {{{edge_str}}}."
        )
        sol = (
            (f"Greedy matching already matches {gr} edges, and no augmenting path increases the matching."
             if gr == m1 else
             f"Starting from a greedy matching of size {gr}, apply augmenting paths until no more exist.")
            + f"\nThe maximum matching size is {m1}."
        )
        return dict(stem=stem, value=m1, check=m2, solution=sol, mistakes=[],
                    checked_by="Kuhn DFS vs Hall deficiency")
    return None


# ---------- 11 & 12. basic_blocks_cfg & available_expressions ----------

def _parse_tac_blocks_rule(lines):
    """Dragon Book 3-rule leader identification + block edges."""
    n = len(lines)
    leaders = {1}
    for i, line in enumerate(lines, 1):
        m = re.search(r"\bgoto\s+(\d+)$", line)
        if m:
            tgt = int(m.group(1))
            leaders.add(tgt)
            if i + 1 <= n:
                leaders.add(i + 1)
    sorted_l = sorted(leaders)
    blocks = []
    start_to_bid = {}
    for bid, s in enumerate(sorted_l):
        e = (sorted_l[bid + 1] - 1) if bid + 1 < len(sorted_l) else n
        blocks.append((bid, s, e))
        start_to_bid[s] = bid
    edges = []
    for bid, s, e in blocks:
        last = lines[e - 1]
        m_uncond = re.match(r"^goto\s+(\d+)$", last)
        m_cond = re.match(r"^if\b.*\bgoto\s+(\d+)$", last)
        if m_uncond:
            edges.append((bid, start_to_bid[int(m_uncond.group(1))]))
        elif m_cond:
            tgt_b = start_to_bid[int(m_cond.group(1))]
            edges.append((bid, tgt_b))
            if bid + 1 < len(blocks) and bid + 1 != tgt_b:
                edges.append((bid, bid + 1))
        else:
            if bid + 1 < len(blocks):
                edges.append((bid, bid + 1))
    return sorted_l, blocks, sorted(set(edges))


def _parse_tac_line_cfg(lines):
    """Independent line-level CFG contraction method."""
    n = len(lines)
    succ = {i: [] for i in range(1, n + 1)}
    pred = {i: [] for i in range(1, n + 1)}
    for i, line in enumerate(lines, 1):
        m_uncond = re.match(r"^goto\s+(\d+)$", line)
        m_cond = re.match(r"^if\b.*\bgoto\s+(\d+)$", line)
        if m_uncond:
            succ[i].append(int(m_uncond.group(1)))
        elif m_cond:
            succ[i].append(int(m_cond.group(1)))
            if i + 1 <= n:
                succ[i].append(i + 1)
        elif i + 1 <= n:
            succ[i].append(i + 1)
    for u, vs in succ.items():
        for v in vs:
            pred[v].append(u)
    leaders = sorted(
        i for i in range(1, n + 1)
        if i == 1
        or any(p != i - 1 for p in pred[i])
        or (i - 1 >= 1 and (len(succ[i - 1]) > 1 or (len(succ[i - 1]) == 1 and succ[i - 1][0] != i) or lines[i - 2].startswith("goto") or lines[i - 2].startswith("if")))
    )
    # Build block edges from contracted chains
    start_to_bid = {s: idx for idx, s in enumerate(leaders)}
    edges = set()
    for idx, s in enumerate(leaders):
        e = (leaders[idx + 1] - 1) if idx + 1 < len(leaders) else n
        for t in succ[e]:
            edges.add((idx, start_to_bid[t]))
    return leaders, len(leaders), sorted(edges)


def _tac_listing_template(level, variant, rng):
    v1, v2, v3 = rng.sample(["x", "y", "z", "t", "p"], 3)
    if level == 0:
        if variant == 0:
            lines = [
                f"{v1} = 1",
                f"{v2} = {v1} + 2",
                f"if {v2} > 5 goto 6",
                f"{v3} = {v2} * 2",
                "goto 7",
                f"{v3} = {v2} + 1",
                f"return {v3}",
            ]
        elif variant == 1:
            lines = [
                f"{v1} = 0",
                f"{v2} = {v1} + 1",
                f"if {v2} < 4 goto 5",
                f"{v3} = 10",
                f"{v3} = {v2} + 3",
                f"return {v3}",
            ]
        else:
            lines = [
                f"{v1} = 2",
                f"if {v1} == 0 goto 5",
                f"{v2} = {v1} + 4",
                f"{v3} = {v2} - 1",
                f"{v1} = {v1} + 1",
                f"return {v1}",
            ]
    elif level == 1:
        if variant == 0:
            lines = [
                f"{v1} = 0",
                f"{v2} = 10",
                f"if {v1} >= {v2} goto 7",
                f"{v3} = {v1} + 1",
                f"{v1} = {v3} * 2",
                "goto 3",
                f"{v3} = {v1} - {v2}",
                f"return {v3}",
            ]
        elif variant == 1:
            lines = [
                f"{v1} = 3",
                f"if {v1} > 5 goto 6",
                f"{v2} = {v1} + 2",
                f"{v3} = {v2} * 3",
                "goto 8",
                f"{v2} = {v1} - 1",
                f"{v3} = {v2} + 4",
                f"return {v3}",
            ]
        else:
            lines = [
                f"{v1} = 1",
                f"{v2} = 1",
                f"if {v1} > 4 goto 8",
                f"{v2} = {v2} * {v1}",
                f"{v1} = {v1} + 1",
                f"if {v2} > 10 goto 8",
                "goto 3",
                f"return {v2}",
            ]
    else:
        if variant == 0:
            # Includes line that is BOTH jump target AND follows a jump
            lines = [
                f"{v1} = 0",
                f"{v2} = 1",
                f"if {v1} > 5 goto 6",
                f"{v2} = {v2} + {v1}",
                "goto 8",
                f"{v2} = {v2} * 2",
                f"{v1} = {v1} + 1",
                f"if {v1} < 10 goto 3",
                f"return {v2}",
            ]
        elif variant == 1:
            lines = [
                f"{v1} = 1",
                f"{v2} = 0",
                f"if {v1} > 8 goto 10",
                f"{v3} = {v1} % 2",
                f"if {v3} == 0 goto 8",
                f"{v2} = {v2} + {v1}",
                "goto 9",
                f"{v2} = {v2} + 1",
                f"{v1} = {v1} + 1",
                f"if {v1} <= 8 goto 3",
                f"return {v2}",
            ]
        else:
            lines = [
                f"{v1} = 1",
                f"if {v1} == 0 goto 5",
                f"{v2} = 2",
                "goto 6",
                f"{v2} = 3",
                f"{v3} = {v1} + {v2}",
                f"if {v3} < 10 goto 3",
                f"if {v2} > 5 goto 10",
                "goto 11",
                f"{v3} = {v3} + 1",
                f"return {v3}",
            ]
    return lines


def t_basic_blocks_cfg(level, variant, rng):
    lines = _tac_listing_template(level, variant, rng)
    l1, blocks, e1 = _parse_tac_blocks_rule(lines)
    l2, nb2, e2 = _parse_tac_line_cfg(lines)
    assert l1 == l2 and len(blocks) == nb2 and e1 == e2
    listing = "\n".join(f"{i}: {line}" for i, line in enumerate(lines, 1))
    if variant == 1:
        # MCQ: set of leader line numbers
        fmt_l = lambda s: "{" + ", ".join(map(str, sorted(s))) + "}"
        no_one = [x for x in l1 if x != 1]
        # missed rule 3 (instruction after jump)
        only_targets = {1}
        for line in lines:
            m = re.search(r"\bgoto\s+(\d+)$", line)
            if m:
                only_targets.add(int(m.group(1)))
        # missed rule 2 (jump target)
        only_after = {1}
        for i, line in enumerate(lines, 1):
            if "goto" in line and i + 1 <= len(lines):
                only_after.add(i + 1)
        extra_last = l1 + [len(lines)]
        extra_mid = sorted(set(l1) | {2 if 2 not in l1 else 4})
        cands = [
            (fmt_l(no_one), "Forgot that line 1 is always a leader."),
            (fmt_l(only_targets), "Missed leaders that immediately follow a jump instruction."),
            (fmt_l(only_after), "Missed jump target lines as leaders."),
            (fmt_l(extra_mid), "Marked an interior non-branch instruction as a leader."),
            (fmt_l(extra_last), "Marked the final return line as a separate leader."),
        ]
        seen = {fmt_l(l1)}
        mistakes = []
        for wv, wr in cands:
            if wv not in seen:
                seen.add(wv)
                mistakes.append((wv, wr))
        if len(mistakes) < 3:
            return None
        stem = (
            f"Identify the set of leader line numbers in the following three-address code listing:\n\n"
            f"```\n{listing}\n```"
        )
        sol = (
            f"By the three leader rules: line 1 is a leader, every jump target is a leader, and every line immediately after a jump is a leader.\n"
            f"The distinct leader lines are {fmt_l(l1)}."
        )
        return dict(stem=stem, value=fmt_l(l1), check=fmt_l(l2), solution=sol, mistakes=mistakes[:4],
                    checked_by="Dragon Book rules vs line-CFG contraction", force_mcq=True)

    ask_edges = (level >= 1 and variant == 2) or (level == 2 and variant == 0)
    if ask_edges:
        stem = (
            f"Partition the three-address code below into basic blocks and build its control-flow graph "
            f"(without dummy ENTRY or EXIT nodes). How many directed edges are in the CFG?\n\n"
            f"```\n{listing}\n```"
        )
        sol = (
            f"Leaders are lines {l1}, forming {len(blocks)} basic blocks.\n"
            f"Tracing conditional (two outgoing edges) and unconditional/fall-through transitions gives {len(e1)} CFG edges."
        )
        return dict(stem=stem, value=len(e1), check=len(e2), solution=sol, mistakes=[],
                    checked_by="Dragon Book rules vs line-CFG contraction")

    stem = (
        f"How many basic blocks are formed from the following three-address code listing?\n\n"
        f"```\n{listing}\n```"
    )
    sol = (
        f"Each leader starts one basic block. Applying the three leader rules gives leaders at lines {l1}.\n"
        f"Therefore there are {len(blocks)} basic blocks."
    )
    return dict(stem=stem, value=len(blocks), check=nb2, solution=sol, mistakes=[],
                checked_by="Dragon Book rules vs line-CFG contraction")


def _expr_vars(expr):
    return set(re.findall(r"[a-z]", expr))


def _block_gen_kill(stmts, universe):
    """Compute e_gen and e_kill for a sequence of assignments `lhs = x op y`."""
    gen = set()
    kill = set()
    for lhs, expr in stmts:
        # Evaluating expr generates it (unless killed later)
        if expr in universe:
            gen.add(expr)
        # Assigning lhs kills any expression using lhs
        for e in universe:
            if lhs in _expr_vars(e):
                gen.discard(e)
                kill.add(e)
    # Remove any expression that is in gen from kill (standard Dragon Book: kill = killed and NOT subsequently generated)
    kill -= gen
    return gen, kill


def _avail_kildall(blocks, preds, entry_bid, universe):
    """Iterative data-flow fixpoint for available expressions."""
    in_set = {b: set() for b in blocks}
    out_set = {b: set(universe) if b != entry_bid else set() for b in blocks}
    changed = True
    while changed:
        changed = False
        for b in blocks:
            if b == entry_bid:
                continue
            ps = preds[b]
            new_in = set.intersection(*(out_set[p] for p in ps)) if ps else set()
            gen, kill = blocks[b]
            new_out = gen | (new_in - kill)
            if new_in != in_set[b] or new_out != out_set[b]:
                in_set[b] = new_in
                out_set[b] = new_out
                changed = True
    return in_set, out_set


def _avail_mop(blocks, succs, entry_bid, universe, max_len=9):
    """Independent bounded Meet-Over-All-Paths solver (exact for small graphs)."""
    avail_in = {b: None for b in blocks}
    avail_out = {b: None for b in blocks}

    def dfs(b, cur_avail, depth):
        # On arrival at b (before executing b)
        if b != entry_bid:
            avail_in[b] = set(cur_avail) if avail_in[b] is None else (avail_in[b] & cur_avail)
        gen, kill = blocks[b]
        after = gen | (cur_avail - kill)
        avail_out[b] = set(after) if avail_out[b] is None else (avail_out[b] & after)
        if depth >= max_len:
            return
        for nxt in succs[b]:
            dfs(nxt, after, depth + 1)

    dfs(entry_bid, set(), 0)
    return {b: (avail_in[b] or set()) for b in blocks}, {b: (avail_out[b] or set()) for b in blocks}


def t_available_expressions(level, variant, rng):
    expr_pool = ["a + b", "c - d", "b * c", "a - c", "c + d"]
    universe = set(rng.sample(expr_pool, 4))
    u_list = sorted(universe)
    u_str = _fmt_set(u_list)

    def rand_stmt(prefer_exprs=None):
        expr = rng.choice(prefer_exprs or u_list)
        lhs = rng.choice(["a", "b", "c", "d"])
        return (lhs, expr)

    if level == 0:
        # Straight-line or 2 sequential blocks B1 -> B2
        b1 = [rand_stmt() for _ in range(3)]
        b2 = [rand_stmt() for _ in range(2)]
        blocks = {0: (set(), set()), 1: _block_gen_kill(b1, universe), 2: _block_gen_kill(b2, universe)}
        preds = {0: [], 1: [0], 2: [1]}
        succs = {0: [1], 1: [2], 2: []}
        in1, out1 = _avail_kildall(blocks, preds, 0, universe)
        in2, out2 = _avail_mop(blocks, succs, 0, universe)
        assert in1 == in2 and out1 == out2
        ans_set = out1[2]
        b_txt = "B1:\n  " + "\n  ".join(f"{l} = {e}" for l, e in b1) + "\nB2:\n  " + "\n  ".join(f"{l} = {e}" for l, e in b2)
        if variant == 1:
            w_no_kill = set(e for _, e in b1 + b2)
            w_only_b2 = blocks[2][0]
            w_all = set(u_list)
            w_drop = set(sorted(ans_set)[:-1]) if ans_set else {u_list[0]}
            cands = [
                (_fmt_set(w_no_kill), "Forgot to kill expressions whose operands were redefined."),
                (_fmt_set(w_only_b2), "Included only expressions generated in B2, ignoring those preserved from B1."),
                (_fmt_set(w_all), "Included all program expressions without tracing generation and kill."),
                (_fmt_set(w_drop), "Dropped a surviving expression or added a killed one."),
            ]
            seen = {_fmt_set(ans_set)}
            mistakes = [(wv, wr) for wv, wr in cands if wv not in seen and not seen.add(wv)]
            if len(mistakes) < 3:
                return None
            stem = (
                f"Over the expression universe {u_str}, consider the sequential blocks B1 -> B2 below.\n\n"
                f"```\n{b_txt}\n```\n\nWhich expressions are available at OUT[B2]?"
            )
            sol = (
                f"B1 outputs {_fmt_set(out1[1])}.\n"
                f"Passing through B2 kills expressions whose operands are reassigned and adds B2's surviving computations, giving {_fmt_set(ans_set)}."
            )
            return dict(stem=stem, value=_fmt_set(ans_set), check=_fmt_set(out2[2]), solution=sol,
                        mistakes=mistakes[:4], checked_by="Kildall fixpoint vs bounded MOP", force_mcq=True)
        stem = (
            f"Over the expression universe {u_str}, consider the sequential blocks B1 -> B2 below.\n\n"
            f"```\n{b_txt}\n```\n\nHow many expressions are available at OUT[B2]?"
        )
        sol = (
            f"OUT[B1] = {_fmt_set(out1[1])}.\n"
            f"After B2 generates {_fmt_set(blocks[2][0])} and kills {_fmt_set(blocks[2][1])}, OUT[B2] = {_fmt_set(ans_set)} (count {len(ans_set)})."
        )
        return dict(stem=stem, value=len(ans_set), check=len(out2[2]), solution=sol, mistakes=[],
                    checked_by="Kildall fixpoint vs bounded MOP")

    if level == 1:
        # 4-block diamond: B1 -> B2, B1 -> B3, B2 -> B4, B3 -> B4; ask IN[B4]
        b1 = [rand_stmt() for _ in range(2)]
        b2 = [rand_stmt() for _ in range(2)]
        b3 = [rand_stmt() for _ in range(2)]
        b4 = [rand_stmt() for _ in range(1)]
        blocks = {
            0: (set(), set()),
            1: _block_gen_kill(b1, universe),
            2: _block_gen_kill(b2, universe),
            3: _block_gen_kill(b3, universe),
            4: _block_gen_kill(b4, universe),
        }
        preds = {0: [], 1: [0], 2: [1], 3: [1], 4: [2, 3]}
        succs = {0: [1], 1: [2, 3], 2: [4], 3: [4], 4: []}
        in1, out1 = _avail_kildall(blocks, preds, 0, universe)
        in2, out2 = _avail_mop(blocks, succs, 0, universe)
        assert in1 == in2 and out1 == out2
        ans_set = in1[4]
        if not ans_set or out1[2] == out1[3]:
            return None  # ensure non-trivial intersection across diamond arms
        b_txt = (
            "B1: " + "; ".join(f"{l} = {e}" for l, e in b1)
            + "\nB2: " + "; ".join(f"{l} = {e}" for l, e in b2)
            + "\nB3: " + "; ".join(f"{l} = {e}" for l, e in b3)
            + "\nB4: " + "; ".join(f"{l} = {e}" for l, e in b4)
        )
        if variant == 1:
            w_union = out1[2] | out1[3]
            w_b2 = out1[2]
            w_b3 = out1[3]
            w_b1 = out1[1]
            cands = [
                (_fmt_set(w_union), "Took the union instead of the intersection of predecessors at join point B4."),
                (_fmt_set(w_b2), "Used only OUT[B2] without intersecting with OUT[B3]."),
                (_fmt_set(w_b3), "Used only OUT[B3] without intersecting with OUT[B2]."),
                (_fmt_set(w_b1), "Used OUT[B1] without accounting for kills/gens in B2 and B3."),
            ]
            seen = {_fmt_set(ans_set)}
            mistakes = [(wv, wr) for wv, wr in cands if wv not in seen and not seen.add(wv)]
            if len(mistakes) < 3:
                return None
            stem = (
                f"Over expression universe {u_str}, a diamond CFG has edges ENTRY->B1, B1->B2, B1->B3, B2->B4, B3->B4:\n\n"
                f"```\n{b_txt}\n```\n\nWhich expressions are available at IN[B4]?"
            )
            sol = (
                f"OUT[B2] = {_fmt_set(out1[2])} and OUT[B3] = {_fmt_set(out1[3])}.\n"
                f"Available expressions meet by intersection: IN[B4] = OUT[B2] & OUT[B3] = {_fmt_set(ans_set)}."
            )
            return dict(stem=stem, value=_fmt_set(ans_set), check=_fmt_set(in2[4]), solution=sol,
                        mistakes=mistakes[:4], checked_by="Kildall fixpoint vs bounded MOP", force_mcq=True)
        stem = (
            f"Over expression universe {u_str}, a diamond CFG has edges ENTRY->B1, B1->B2, B1->B3, B2->B4, B3->B4:\n\n"
            f"```\n{b_txt}\n```\n\nHow many expressions are available at IN[B4]?"
        )
        sol = (
            f"OUT[B2] = {_fmt_set(out1[2])} and OUT[B3] = {_fmt_set(out1[3])}.\n"
            f"Intersecting predecessor outputs gives IN[B4] = {_fmt_set(ans_set)} (count {len(ans_set)})."
        )
        return dict(stem=stem, value=len(ans_set), check=len(in2[4]), solution=sol, mistakes=[],
                    checked_by="Kildall fixpoint vs bounded MOP")

    # Level 2 (hard): Loop CFG ENTRY -> B1 -> B2 -> B3 -> B2 (back edge) and B3 -> B4
    # In variants 1 & 2, present as numbered 3-address code listing (tests both available_expressions and basic_blocks_cfg!)
    e_inv, e_kill, e_loop, e_other = rng.sample(u_list, 4)
    v_inv = _expr_vars(e_inv)
    avail_lhs = [v for v in ("a", "b", "c", "d") if v not in v_inv]
    if not avail_lhs:
        return None
    lhs_loop = rng.choice(avail_lhs)
    b1_l1 = rng.choice(avail_lhs)
    b1_stmts = [(b1_l1, e_inv), (rng.choice(avail_lhs), e_kill)]
    b2_stmts = [(lhs_loop, e_loop)]
    b3_stmts = [(rng.choice(avail_lhs), e_other)]
    b4_stmts = [(rng.choice(["a", "b", "c", "d"]), e_inv)]

    blocks = {
        0: (set(), set()),
        1: _block_gen_kill(b1_stmts, universe),
        2: _block_gen_kill(b2_stmts, universe),
        3: _block_gen_kill(b3_stmts, universe),
        4: _block_gen_kill(b4_stmts, universe),
    }
    preds = {0: [], 1: [0], 2: [1, 3], 3: [2], 4: [3]}
    succs = {0: [1], 1: [2], 2: [3], 3: [2, 4], 4: []}
    in1, out1 = _avail_kildall(blocks, preds, 0, universe)
    in2, out2 = _avail_mop(blocks, succs, 0, universe, max_len=10)
    assert in1 == in2 and out1 == out2
    ans_set = in1[2] if variant != 2 else out1[3]
    chk_set = in2[2] if variant != 2 else out2[3]
    if not ans_set:
        return None
    tac_lines = [
        f"1: {b1_stmts[0][0]} = {b1_stmts[0][1]}",
        f"2: {b1_stmts[1][0]} = {b1_stmts[1][1]}",
        f"3: {b2_stmts[0][0]} = {b2_stmts[0][1]}",
        f"4: {b3_stmts[0][0]} = {b3_stmts[0][1]}",
        "5: if a < 10 goto 3",
        f"6: {b4_stmts[0][0]} = {b4_stmts[0][1]}",
    ]
    if variant == 0:
        b_txt = (
            f"B1: {b1_stmts[0][0]} = {b1_stmts[0][1]}; {b1_stmts[1][0]} = {b1_stmts[1][1]}\n"
            f"B2: {b2_stmts[0][0]} = {b2_stmts[0][1]}\n"
            f"B3: {b3_stmts[0][0]} = {b3_stmts[0][1]}\n"
            f"B4: {b4_stmts[0][0]} = {b4_stmts[0][1]}"
        )
        stem = (
            f"Over expression universe {u_str}, a loop CFG has edges ENTRY->B1, B1->B2, B2->B3, B3->B2, B3->B4:\n\n"
            f"```\n{b_txt}\n```\n\nHow many expressions are available at IN[B2]?"
        )
        sol = (
            f"Initialize OUT[B] = U for non-entry blocks and iterate IN[B] = intersection of predecessor OUT sets.\n"
            f"At fixpoint, IN[B2] = OUT[B1] & OUT[B3] = {_fmt_set(ans_set)}, giving {len(ans_set)} expression(s)."
        )
        return dict(stem=stem, value=len(ans_set), check=len(chk_set), solution=sol, mistakes=[],
                    checked_by="Kildall fixpoint vs bounded MOP")

    listing = "\n".join(tac_lines)
    if variant == 1:
        w_empty = set()
        w_out1 = out1[1]
        w_out3 = out1[3]
        w_union = out1[1] | out1[3]
        cands = [
            (_fmt_set(w_empty), "Initialized loop blocks to empty set instead of U, dropping loop-invariant expressions."),
            (_fmt_set(w_out1), "Used OUT[B1] without intersecting with the back-edge OUT[B3]."),
            (_fmt_set(w_out3), "Used OUT[B3] without intersecting with ENTRY-path OUT[B1]."),
            (_fmt_set(w_union), "Used union instead of intersection at the loop header."),
        ]
        seen = {_fmt_set(ans_set)}
        mistakes = [(wv, wr) for wv, wr in cands if wv not in seen and not seen.add(wv)]
        if len(mistakes) < 3:
            return None
        stem = (
            f"Over expression universe {u_str}, partition the three-address code below into basic blocks "
            f"and compute available expressions (with OUT[ENTRY] = {{}}).\n\n"
            f"```\n{listing}\n```\n\nWhich expressions are available immediately before line 3 (the loop header)?"
        )
        sol = (
            f"Leaders are lines {{1, 3, 6}}, forming B1 (1-2), B2 (3-5, with back-edge to line 3), and B3 (6).\n"
            f"Initializing loop OUT sets to U and iterating until convergence yields {_fmt_set(ans_set)} before line 3."
        )
        return dict(stem=stem, value=_fmt_set(ans_set), check=_fmt_set(chk_set), solution=sol, mistakes=mistakes[:4],
                    checked_by="Kildall fixpoint vs bounded MOP", force_mcq=True,
                    extra_skills=[{"skill": "available_expressions", "w": 0.6}, {"skill": "basic_blocks_cfg", "w": 0.4}])

    stem = (
        f"Over expression universe {u_str}, partition the three-address code below into basic blocks "
        f"and compute available expressions (with OUT[ENTRY] = {{}}).\n\n"
        f"```\n{listing}\n```\n\nHow many expressions are available immediately after line 5 (on exit from the loop body)?"
    )
    sol = (
        f"Lines 1-2 form the preheader block, lines 3-5 form the loop block (with back-edge to 3), and line 6 is the exit block.\n"
        f"At fixpoint, OUT of the loop block is {_fmt_set(ans_set)}, which has {len(ans_set)} expression(s)."
    )
    return dict(stem=stem, value=len(ans_set), check=len(chk_set), solution=sol, mistakes=[],
                checked_by="Kildall fixpoint vs bounded MOP",
                extra_skills=[{"skill": "available_expressions", "w": 0.6}, {"skill": "basic_blocks_cfg", "w": 0.4}])


# ---------- 13. alu_design ----------

def _ripple_add8(a, b, cin=0):
    """8-bit full-adder simulation; returns (res8, s, z, c8, v)."""
    c = cin
    res = 0
    c7 = 0
    for bit in range(8):
        ab = (a >> bit) & 1
        bb = (b >> bit) & 1
        s_bit = ab ^ bb ^ c
        c_next = (ab & bb) | (ab & c) | (bb & c)
        res |= (s_bit << bit)
        if bit == 6:
            c7 = c_next
        c = c_next
    c8 = c
    v = c7 ^ c8
    s = (res >> 7) & 1
    z = int(res == 0)
    return res, s, z, c8, v


def _alu_arith_check(a, b, sub=False):
    sa = a - 256 if a >= 128 else a
    sb = b - 256 if b >= 128 else b
    true_s = (sa - sb) if sub else (sa + sb)
    v = int(not (-128 <= true_s <= 127))
    b_eff = (~b & 0xFF) if sub else b
    raw = a + b_eff + (1 if sub else 0)
    res = raw & 0xFF
    c8 = raw >> 8
    s = (res >> 7) & 1
    z = int(res == 0)
    return res, s, z, c8, v


def _to_signed8(x):
    return x - 256 if x >= 128 else x


def t_alu_design(level, variant, rng):
    if level == 0:
        if variant == 2:
            sa = rng.randint(15, 115)
            ans = 128 - sa
            chk = next(b for b in range(1, 128) if _ripple_add8(sa, b, 0)[4] == 1)
            stem = (
                f"In an 8-bit two's complement ALU, operand A = {sa} (0x{sa:02X}). "
                f"What is the smallest positive 8-bit signed integer B > 0 such that A + B sets the signed overflow flag V = 1?"
            )
            sol = (
                f"The maximum positive 8-bit two's complement value is +127.\n"
                f"Overflow occurs when {sa} + B >= 128, so the smallest B is 128 - {sa} = {ans}."
            )
            return dict(stem=stem, value=ans, check=chk, solution=sol, mistakes=[],
                        checked_by="signed bound 128-A vs 8-bit ripple adder")

        a = rng.randint(0x20, 0xDF)
        b = rng.randint(0x20, 0xDF)
        r1, s1, z1, c1, v1 = _ripple_add8(a, b, 0)
        r2, s2, z2, c2, v2 = _alu_arith_check(a, b, sub=False)
        assert (r1, s1, z1, c1, v1) == (r2, s2, z2, c2, v2)
        if variant == 0:
            if v1 == 0:
                return None  # make easy numeric test wraparound overflow explicitly
            ans = _to_signed8(r1)
            chk = _to_signed8(r2)
            stem = (
                f"An 8-bit two's complement ALU adds A = 0x{a:02X} and B = 0x{b:02X}. "
                f"Give the resulting 8-bit sum interpreted as a signed decimal integer in [-128, 127]."
            )
            sol = (
                f"Adding 0x{a:02X} ({_to_signed8(a)}) and 0x{b:02X} ({_to_signed8(b)}) wraps modulo 256 to 0x{r1:02X}.\n"
                f"In 8-bit two's complement, 0x{r1:02X} represents {ans}."
            )
            return dict(stem=stem, value=ans, check=chk, solution=sol, mistakes=[],
                        checked_by="ripple-carry adder vs signed modular arithmetic")
        # variant 1 MCQ: flags S, Z, C, V for A + B
        fmt_f = lambda s, z, c, v: f"S={s}, Z={z}, C={c}, V={v}"
        key_f = fmt_f(s1, z1, c1, v1)
        cands = [
            (fmt_f(s1, z1, c1, 1 - v1), "Confused signed overflow V with carry-out or inverted V."),
            (fmt_f(s1, z1, 1 - c1, v1), "Miscomputed unsigned carry-out C."),
            (fmt_f(1 - s1, z1, c1, v1), "Used the wrong sign bit S."),
            (fmt_f(s1, z1, 1 - c1, 1 - v1), "Swapped or misread both C and V."),
        ]
        mistakes = [(wv, wr) for wv, wr in cands if wv != key_f]
        stem = (
            f"An 8-bit two's complement ALU computes A + B for A = 0x{a:02X} and B = 0x{b:02X}. "
            f"What are the resulting status flags (Sign S, Zero Z, Carry-out C, Overflow V)?"
        )
        sol = (
            f"0x{a:02X} + 0x{b:02X} gives 8-bit result 0x{r1:02X} (S={s1}, Z={z1}) with carry-out C={c1}.\n"
            f"Signed operands ({_to_signed8(a)}) + ({_to_signed8(b)}) produce V = C7 xor C8 = {v1}."
        )
        return dict(stem=stem, value=key_f, check=fmt_f(s2, z2, c2, v2), solution=sol,
                    mistakes=mistakes[:4], checked_by="ripple-carry adder vs signed range check", force_mcq=True)

    if level == 1:
        if variant == 2:
            sa = rng.randint(-100, -15)
            a_byte = sa & 0xFF
            ans = 128 + sa
            chk = max(b for b in range(1, 128) if _ripple_add8(a_byte, (~b) & 0xFF, 1)[4] == 0)
            stem = (
                f"In an 8-bit two's complement ALU, operand A = {sa} (0x{a_byte:02X}). "
                f"What is the largest positive 8-bit signed integer B in [1, 127] such that A - B does NOT cause signed overflow (V = 0)?"
            )
            sol = (
                f"No underflow occurs as long as {sa} - B >= -128, which rearranges to B <= 128 + ({sa}).\n"
                f"Thus the largest safe positive integer is B = {ans}."
            )
            return dict(stem=stem, value=ans, check=chk, solution=sol, mistakes=[],
                        checked_by="signed bound 128+A vs 8-bit subtractor simulation")

        a = rng.randint(0x10, 0xEF)
        b = rng.randint(0x10, 0xEF)
        r1, s1, z1, c1, v1 = _ripple_add8(a, (~b) & 0xFF, 1)
        r2, s2, z2, c2, v2 = _alu_arith_check(a, b, sub=True)
        assert (r1, s1, z1, c1, v1) == (r2, s2, z2, c2, v2)
        if variant == 0:
            if v1 == 0:
                return None
            ans = _to_signed8(r1)
            chk = _to_signed8(r2)
            stem = (
                f"An 8-bit two's complement ALU computes A - B as A + ~B + 1, with A = 0x{a:02X} and B = 0x{b:02X}. "
                f"What is the resulting 8-bit value as a signed decimal integer in [-128, 127]?"
            )
            sol = (
                f"Here A = {_to_signed8(a)} and B = {_to_signed8(b)}, so A + ~B + 1 yields 0x{r1:02X}.\n"
                f"Interpreted as 8-bit two's complement, 0x{r1:02X} equals {ans}."
            )
            return dict(stem=stem, value=ans, check=chk, solution=sol, mistakes=[],
                        checked_by="8-bit adder-subtractor vs signed wraparound")
        # variant 1 MCQ: flags for A - B
        fmt_f = lambda s, z, c, v: f"S={s}, Z={z}, C8={c}, V={v}"
        key_f = fmt_f(s1, z1, c1, v1)
        cands = [
            (fmt_f(s1, z1, 1 - c1, v1), "Inverted C8 (forgot that A + ~B + 1 sets C8 = 1 when A >= B unsigned)."),
            (fmt_f(s1, z1, c1, 1 - v1), "Miscomputed signed overflow V = C7 xor C8."),
            (fmt_f(1 - s1, z1, c1, v1), "Used wrong sign flag S."),
            (fmt_f(s1, z1, 1 - c1, 1 - v1), "Miscomputed both carry-out C8 and overflow V."),
        ]
        mistakes = [(wv, wr) for wv, wr in cands if wv != key_f]
        stem = (
            f"An 8-bit two's complement ALU performs A - B via the 8-bit adder as A + ~B + 1 "
            f"(with C8 = carry-out from the MSB and V = C7 xor C8). For A = 0x{a:02X} and B = 0x{b:02X}, find (S, Z, C8, V)."
        )
        sol = (
            f"Computing 0x{a:02X} + 0x{(~b)&0xFF:02X} + 1 gives 8-bit result 0x{r1:02X} (S={s1}, Z={z1}) and C8={c1}.\n"
            f"Checking signed operands ({_to_signed8(a)}) - ({_to_signed8(b)}) gives overflow V = {v1}."
        )
        return dict(stem=stem, value=key_f, check=fmt_f(s2, z2, c2, v2), solution=sol,
                    mistakes=mistakes[:4], checked_by="8-bit adder-subtractor vs signed check", force_mcq=True)

    # Level 2 (hard)
    if variant == 0:
        sa = rng.randint(-100, -5)
        a_byte = sa & 0xFF
        ans = 129 + sa
        chk = next(b for b in range(1, 128) if _ripple_add8(a_byte, (~b) & 0xFF, 1)[4] == 1)
        stem = (
            f"In an 8-bit two's complement ALU, operand A = {sa} (0x{a_byte:02X}). "
            f"What is the smallest positive 8-bit signed integer B > 0 such that A - B sets signed overflow V = 1?"
        )
        sol = (
            f"Signed underflow occurs when {sa} - B < -128, i.e., B > 128 + ({sa}).\n"
            f"The smallest integer satisfying this is B = 129 + ({sa}) = {ans}."
        )
        return dict(stem=stem, value=ans, check=chk, solution=sol, mistakes=[],
                    checked_by="signed threshold 129+A vs 8-bit subtractor")
    if variant == 1:
        # Force an interesting overflow/zero case for subtraction MCQ
        a = rng.randint(0x80, 0xDF)
        b = rng.randint(0x20, 0x7F)
        r1, s1, z1, c1, v1 = _ripple_add8(a, (~b) & 0xFF, 1)
        r2, s2, z2, c2, v2 = _alu_arith_check(a, b, sub=True)
        if v1 == 0:
            return None
        fmt_f = lambda s, z, c, v: f"S={s}, Z={z}, C8={c}, V={v}"
        key_f = fmt_f(s1, z1, c1, v1)
        cands = [
            (fmt_f(s1, z1, c1, 0), "Assumed no signed overflow because C8 = 1 (or treated operands as unsigned)."),
            (fmt_f(s1, z1, 1 - c1, v1), "Reversed the C8 carry-out semantics for A + ~B + 1."),
            (fmt_f(1 - s1, z1, c1, v1), "Inverted the sign flag S after wraparound."),
            (fmt_f(s1, z1, 1 - c1, 0), "Inverted C8 and missed signed underflow V = 1."),
        ]
        stem = (
            f"An 8-bit two's complement ALU computes A - B as A + ~B + 1 (C8 = MSB carry-out, V = C7 xor C8). "
            f"For A = 0x{a:02X} ({_to_signed8(a)}) and B = 0x{b:02X} ({_to_signed8(b)}), what are (S, Z, C8, V)?"
        )
        sol = (
            f"Since {_to_signed8(a)} - {_to_signed8(b)} = {_to_signed8(a) - _to_signed8(b)} < -128, signed overflow V = 1 occurs and wraps to 0x{r1:02X} (S={s1}, Z={z1}).\n"
            f"Because unsigned A >= B, the adder A + ~B + 1 produces carry-out C8 = {c1}."
        )
        return dict(stem=stem, value=key_f, check=fmt_f(s2, z2, c2, v2), solution=sol,
                    mistakes=cands, checked_by="8-bit adder-subtractor vs signed check", force_mcq=True)

    # variant 2: count of B in [-128, 127] causing overflow in A + B
    sa = rng.choice([rng.randint(15, 110), rng.randint(-110, -15)])
    a_byte = sa & 0xFF
    ans = sa if sa > 0 else (-sa - 1)
    chk = sum(1 for b in range(256) if _ripple_add8(a_byte, b, 0)[4] == 1)
    stem = (
        f"Fix the 8-bit two's complement operand A = {sa} (0x{a_byte:02X}). "
        f"Across all 256 possible 8-bit signed integers B in [-128, 127], how many values of B cause signed overflow (V = 1) when computing A + B?"
    )
    if sa > 0:
        sol = (
            f"Overflow occurs when {sa} + B >= 128, so B must lie in [{128 - sa}, 127].\n"
            f"The count of such integers is 127 - ({128 - sa}) + 1 = {ans}."
        )
    else:
        sol = (
            f"Overflow occurs when {sa} + B <= -129, so B must lie in [-128, {-129 - sa}].\n"
            f"The count of such integers is ({-129 - sa}) - (-128) + 1 = {ans}."
        )
    return dict(stem=stem, value=ans, check=chk, solution=sol, mistakes=[],
                checked_by="closed-form range count vs exhaustive 256-case ripple-adder")


# ---------- 14. c_break_continue ----------

def t_c_break_continue(level, variant, rng):
    if level == 0:
        n = rng.randint(5, 8)
        skip = rng.randint(2, 3)
        stop = rng.randint(n - 1, n + 1)
        if variant == 0:
            code = (
                f"int sum = 0;\n"
                f"for (int i = 1; i <= {n}; i++) {{\n"
                f"    if (i % {skip} == 0) continue;\n"
                f"    sum += i;\n"
                f"}}\n"
                f"printf(\"%d\\n\", sum);"
            )
            val = sum(i for i in range(1, n + 1) if i % skip != 0)
            sol = (
                f"The loop iterates i = 1..{n} and skips multiples of {skip} via continue.\n"
                f"Summing {[i for i in range(1, n + 1) if i % skip != 0]} prints {val}."
            )
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="filtered comprehension vs mini-C interpreter")
        if variant == 1:
            code = (
                f"int sum = 0;\n"
                f"for (int i = 1; i <= {n + 3}; i++) {{\n"
                f"    if (i == {stop}) break;\n"
                f"    sum += i;\n"
                f"}}\n"
                f"printf(\"%d\\n\", sum);"
            )
            val = sum(range(1, stop))
            mistakes = [
                (sum(range(1, stop + 1)), "Included the iteration where i equals the break threshold."),
                (sum(range(1, n + 4)) - stop, "Treated break as continue (skipped only i = threshold)."),
                (sum(range(1, stop - 1)), "Stopped one iteration too early."),
                (sum(range(1, n + 4)), "Ignored the break statement."),
            ]
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            sol = (
                f"Because break executes before sum += i when i == {stop}, only i = 1..{stop - 1} are added.\n"
                f"The sum is {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="range sum vs mini-C interpreter", force_mcq=True)
        code = (
            f"int sum = 0;\n"
            f"for (int i = 1; i <= {n + 2}; i++) {{\n"
            f"    sum += i;\n"
            f"    if (sum >= {n * 2}) break;\n"
            f"}}\n"
            f"printf(\"%d\\n\", sum);"
        )
        s = 0
        for i in range(1, n + 3):
            s += i
            if s >= n * 2:
                break
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"sum accumulates 1 + 2 + ... until it first reaches at least {n * 2}, then immediately breaks.\n"
            f"The printed value is {s}."
        )
        return dict(stem=stem, value=s, check=chk, solution=sol, mistakes=[],
                    checked_by="loop trace vs mini-C interpreter")

    if level == 1:
        n = rng.randint(8, 12)
        skip = rng.choice([2, 3])
        stop = rng.randint(6, n - 1)
        if variant == 0:
            code = (
                f"int sum = 0;\n"
                f"for (int i = 1; i <= {n}; i++) {{\n"
                f"    if (i % {skip} == 0) continue;\n"
                f"    if (i > {stop}) break;\n"
                f"    sum += i;\n"
                f"}}\n"
                f"printf(\"%d\\n\", sum);"
            )
            val = sum(i for i in range(1, stop + 1) if i % skip != 0)
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            sol = (
                f"Multiples of {skip} skip via continue, and the loop breaks once i > {stop}.\n"
                f"Adding {[i for i in range(1, stop + 1) if i % skip != 0]} prints {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="filtered comprehension vs mini-C interpreter")
        if variant == 1:
            # while loop with i++ before continue
            code = (
                f"int i = 0, sum = 0;\n"
                f"while (i < {n}) {{\n"
                f"    i++;\n"
                f"    if (i % {skip} == 0) continue;\n"
                f"    if (i == {stop}) break;\n"
                f"    sum += i;\n"
                f"}}\n"
                f"printf(\"%d\\n\", sum);"
            )
            # Notice if stop % skip == 0, continue fires BEFORE break! Great subtle case!
            eff_end = stop - 1 if (stop % skip != 0) else n
            val = sum(i for i in range(1, eff_end + 1) if i % skip != 0)
            w_break_anyway = sum(i for i in range(1, stop) if i % skip != 0)
            w_incl_stop = sum(i for i in range(1, stop + 1) if i % skip != 0)
            w_no_skip = sum(range(1, stop))
            w_all = sum(i for i in range(1, n + 1) if i % skip != 0)
            cands = [
                (w_break_anyway, "Assumed break stops at i == threshold even when continue skipped the break check.")
                if eff_end == n else (w_all, "Ignored the break statement."),
                (w_incl_stop, "Added i before checking break.")
                if w_incl_stop != val else (val + 1, "Off by one in loop bound."),
                (w_no_skip, "Ignored continue for multiples of the divisor."),
                (val + skip, "Included one skipped value in the sum."),
            ]
            seen = {val}
            mistakes = [(wv, wr) for wv, wr in cands if wv not in seen and not seen.add(wv)]
            if len(mistakes) < 3:
                return None
            stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
            chk = run_c_snippet(stem)
            sol = (
                f"Each iteration increments i first, then checks continue (i % {skip} == 0) before break (i == {stop}).\n"
                f"Tracing i = 1..{eff_end} skipping multiples of {skip} gives sum = {val}."
            )
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes[:4],
                        checked_by="analytic iteration bound vs mini-C interpreter", force_mcq=True)
        # variant 2: break triggers on odd/even or accumulator
        code = (
            f"int cnt = 0, sum = 0;\n"
            f"for (int i = 1; i <= {n}; i++) {{\n"
            f"    if (i % {skip} == 0) continue;\n"
            f"    cnt++;\n"
            f"    sum += i * cnt;\n"
            f"    if (cnt == 4) break;\n"
            f"}}\n"
            f"printf(\"%d\\n\", sum);"
        )
        kept = [i for i in range(1, n + 1) if i % skip != 0][:4]
        val = sum(v * (idx + 1) for idx, v in enumerate(kept))
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"The first 4 non-multiples of {skip} are {kept}, with cnt = 1, 2, 3, 4.\n"
            f"Summing i * cnt gives {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="sliced comprehension vs mini-C interpreter")

    # Level 2 (hard): nested loops with inner continue and break
    outer = rng.randint(4, 5)
    inner = rng.randint(4, 5)
    if variant == 0:
        code = (
            f"int total = 0;\n"
            f"for (int i = 1; i <= {outer}; i++) {{\n"
            f"    for (int j = 1; j <= {inner}; j++) {{\n"
            f"        if (j == i) continue;\n"
            f"        if (i + j > {outer + 2}) break;\n"
            f"        total += i + j;\n"
            f"    }}\n"
            f"}}\n"
            f"printf(\"%d\\n\", total);"
        )
        val = sum(
            i + j
            for i in range(1, outer + 1)
            for j in range(1, min(inner, outer + 2 - i) + 1)
            if j != i
        )
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"The inner continue skips j == i, and the inner break exits only the j-loop when i + j > {outer + 2}.\n"
            f"Summing (i + j) over all surviving (i, j) pairs gives {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="analytic pair sum vs mini-C interpreter")
    if variant == 1:
        code = (
            f"int cnt = 0;\n"
            f"for (int i = 1; i <= {outer}; i++) {{\n"
            f"    for (int j = 1; j <= {inner}; j++) {{\n"
            f"        if ((i + j) % 2 == 0) continue;\n"
            f"        if (j > i + 1) break;\n"
            f"        cnt += j;\n"
            f"    }}\n"
            f"}}\n"
            f"printf(\"%d\\n\", cnt);"
        )
        val = sum(
            j
            for i in range(1, outer + 1)
            for j in range(1, min(inner, i + 1) + 1)
            if (i + j) % 2 != 0
        )
        # Distractor: break exits outer loop when first triggered
        w_outer_break = 0
        done = False
        for i in range(1, outer + 1):
            for j in range(1, inner + 1):
                if (i + j) % 2 == 0:
                    continue
                if j > i + 1:
                    done = True
                    break
                w_outer_break += j
            if done:
                break
        w_no_cont = sum(j for i in range(1, outer + 1) for j in range(1, min(inner, i + 1) + 1))
        w_no_brk = sum(j for i in range(1, outer + 1) for j in range(1, inner + 1) if (i + j) % 2 != 0)
        w_add_i = sum(i for i in range(1, outer + 1) for j in range(1, min(inner, i + 1) + 1) if (i + j) % 2 != 0)
        cands = [
            (w_outer_break, "Assumed break exits the outer loop instead of only the inner loop."),
            (w_no_cont, "Ignored the continue for even i + j."),
            (w_no_brk, "Ignored the inner break when j > i + 1."),
            (w_add_i, "Accumulated i instead of j."),
        ]
        seen = {val}
        mistakes = [(wv, wr) for wv, wr in cands if wv not in seen and not seen.add(wv)]
        if len(mistakes) < 3:
            return None
        stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
        chk = run_c_snippet(stem)
        sol = (
            f"Inner break terminates only the j-loop when j > i + 1, while continue skips even sums i + j.\n"
            f"Summing j across all remaining pairs for i = 1..{outer} yields {val}."
        )
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes[:4],
                    checked_by="analytic pair sum vs mini-C interpreter", force_mcq=True)

    # variant 2: outer continue + inner break
    code = (
        f"int ans = 0;\n"
        f"for (int i = 1; i <= {outer}; i++) {{\n"
        f"    if (i == 2) continue;\n"
        f"    for (int j = 1; j <= {inner}; j++) {{\n"
        f"        if (j * i > 8) break;\n"
        f"        ans += i;\n"
        f"    }}\n"
        f"}}\n"
        f"printf(\"%d\\n\", ans);"
    )
    val = sum(i * min(inner, 8 // i) for i in range(1, outer + 1) if i != 2)
    stem = f"What integer does the following C snippet print?\n\n```c\n{code}\n```"
    chk = run_c_snippet(stem)
    sol = (
        f"Outer continue skips i = 2 completely; for other i, the inner loop runs for j = 1..min({inner}, floor(8/i)).\n"
        f"Summing i * count_j over i in {[i for i in range(1, outer + 1) if i != 2]} prints {val}."
    )
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="closed-form floor sum vs mini-C interpreter")


TEMPLATES = {
    "amat": t_amat,
    "bankers_algorithm": t_bankers_algorithm,
    "b_trees": t_b_trees,
    "bfs_unweighted_shortest_path": t_bfs_unweighted_shortest_path,
    "bst_delete": t_bst_delete,
    "binary_heap": t_binary_heap,
    "c_bitwise_operators": t_c_bitwise_operators,
    "c_arithmetic_operators": t_c_arithmetic_operators,
    "byte_ordering_endianness": t_byte_ordering_endianness,
    "bipartite_matching": t_bipartite_matching,
    "available_expressions": t_available_expressions,
    "basic_blocks_cfg": t_basic_blocks_cfg,
    "alu_design": t_alu_design,
    "c_break_continue": t_c_break_continue,
}


def problem(skill, level, variant, seed=0):
    """Build one verified problem dict for (skill, level, variant, seed)."""
    fn = TEMPLATES[skill]
    for salt in range(80):
        rng = random.Random(f"gate_numeric:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            res = fn(level, variant, rng)
        except IndexError:  # a draw left nothing to choose from (e.g. no vertex at distance 2); redraw
            continue
        if res is None:
            continue
        if str(res["value"]) != str(res["check"]):
            # Try numeric closeness when both are numeric strings
            try:
                if F(str(res["value"])) != F(str(res["check"])):
                    continue
            except Exception:
                continue
        return res
    raise RuntimeError(f"failed to generate valid item for {skill} {level} {variant}")


def _build_item(skill, level, variant, seed, idx, key_positions, rng):
    """Turn a verified problem into a bank item (numeric or MCQ)."""
    for attempt in range(40):
        try:
            p = problem(skill, level, variant, seed + attempt * 100003)
        except RuntimeError:  # this seed's 80 salts found no valid draw; try the next attempt
            continue
        is_mcq = bool(p.get("force_mcq")) or (variant == 1 and len(p.get("mistakes", [])) >= 3)
        if is_mcq:
            ans_str = str(p["value"])
            choices = [(ans_str, "")]
            seen = {ans_str}
            for wrong_val, reason in p.get("mistakes", []):
                ws = str(wrong_val)
                if ws not in seen and reason:
                    seen.add(ws)
                    choices.append((ws, reason))
                if len(choices) == 4:
                    break
            if len(choices) < 4:
                continue
            stem = p.get("mcq_stem", p["stem"])
            rng.shuffle(choices)
            if not key_positions:
                key_positions.extend(range(4))
                rng.shuffle(key_positions)
            target = key_positions.pop()
            cur_k = next(i for i, (_, r) in enumerate(choices) if not r)
            choices[cur_k], choices[target] = choices[target], choices[cur_k]
            ans_letter = "ABCD"[next(i for i, (_, r) in enumerate(choices) if not r)]
            parts = _parts(level, True)
            tests = p.get("extra_skills", [{"skill": skill, "w": 1.0}])
            return dict(
                id=f"g_{FAMILY}_{idx:04}",
                family=FAMILY,
                format="mcq",
                question_text=stem,
                options=[c[0] for c in choices],
                answer=ans_letter,
                distractor_reasons=[c[1] for c in choices],
                solution=p["solution"],
                tests=tests,
                difficulty_parts=parts,
                difficulty_raw=sum(parts.values()),
                checked_by=p["checked_by"],
            )
        # Numeric item
        ans_str = str(p["value"])
        ans_frac = F(ans_str)
        tol = p.get("tol", 0 if ans_frac.denominator == 1 else 0.005)
        parts = _parts(level, False)
        tests = p.get("extra_skills", [{"skill": skill, "w": 1.0}])
        return dict(
            id=f"g_{FAMILY}_{idx:04}",
            family=FAMILY,
            format="numeric",
            question_text=p["stem"],
            answer=ans_str,
            answer_value=float(ans_frac),
            tolerance=tol,
            solution=p["solution"],
            tests=tests,
            difficulty_parts=parts,
            difficulty_raw=sum(parts.values()),
            checked_by=p["checked_by"],
        )
    raise RuntimeError(f"could not finalize item {skill} {level} {variant}")


def generate(seed=0):
    """Generate the full deterministic gate_numeric family (126 items for 14 skills)."""
    rng = random.Random(seed)
    items = []
    seen_stems = set()
    key_positions = []
    for skill in SKILLS:
        for level in range(3):
            for variant in range(3):
                salt = 0
                while True:
                    it = _build_item(skill, level, variant, seed + salt * 999983, len(items) + 1, key_positions, rng)
                    if it["question_text"] not in seen_stems:
                        seen_stems.add(it["question_text"])
                        items.append(it)
                        break
                    salt += 1
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
