"""GATE CS numeric and MCQ questions — batch 3 (graph cs, skills in seed_data/kg/cs and common).

Code writes every stem and computes every key. Each key is computed by a first
method and verified by an independent second method (mini-C interpreter on the
emitted code snippet, byte-level struct/union layout simulation, recursive-descent
boolean parser, exact Fraction matrix powers vs eigendecomposition, brute-force
Z_n order enumeration, deque vs list simulation, etc.). Any item whose two
methods disagree or whose MCQ distractors collide is retried with a new salt.
"""
from collections import Counter, deque
from fractions import Fraction as F
import itertools
import math
import random
import re
import struct

from bank.common import write_items

FAMILY = "gate_numeric3"
SKILLS = (
    "c_data_types",
    "c_type_conversion",
    "c_string_library",
    "c_struct_basics",
    "c_unions",
    "c_while_do_while",
    "c_relational_logical_operators",
    "case_analysis",
    "comparison_sort_lower_bound",
    "connectives_truth_tables",
    "cyclic_groups",
    "deque",
    "dma",
    "diagonalization",
)
PART_NAMES = ("concepts", "length", "insight", "calculation")
BASE_PARTS = {0: (1, 1, 2), 1: (2, 2, 3), 2: (3, 3, 4)}

# Standard LP64 primitive sizes and natural alignments (bytes)
C_LAYOUT = {
    "char": (1, 1),
    "signed char": (1, 1),
    "unsigned char": (1, 1),
    "short": (2, 2),
    "unsigned short": (2, 2),
    "int": (4, 4),
    "unsigned int": (4, 4),
    "long": (8, 8),
    "unsigned long": (8, 8),
    "float": (4, 4),
    "double": (8, 8),
}
TYPE_RULES_LINE = (
    "Assume standard 64-bit sizes and two's complement representation: "
    "char = 1 byte, short = 2 bytes, int = 4 bytes, long = 8 bytes, "
    "float = 4 bytes, double = 8 bytes."
)
ALIGN_RULES_LINE = (
    "Assume natural alignment (64-bit): char (size 1, align 1), short (2, 2), "
    "int (4, 4), long (8, 8), float (4, 4), double (8, 8); each member starts at "
    "an offset divisible by its alignment, and total size is padded to a multiple "
    "of the largest member alignment."
)


def fmt_num(v):
    """Format a Fraction or int cleanly as decimal (<=2 dp when exact) or integer/fraction."""
    v = F(v)
    if v.denominator == 1:
        return str(v.numerator)
    if (v * 100).denominator == 1:
        return f"{float(v):.2f}".rstrip("0").rstrip(".")
    return f"{v.numerator}/{v.denominator}"


def _parts(level, is_mcq, extra_calc=0):
    c, l, i = BASE_PARTS[level]
    calc = min(4, 1 + level + (1 if is_mcq else 0) + extra_calc)
    if level == 0:
        calc = min(calc, 3)
    elif level == 1:
        calc = max(1, min(calc, 4))
    else:
        calc = max(2, min(calc, 4))
    return dict(zip(PART_NAMES, (c, l, i, calc)))


# ---------- Mini-C interpreter for independent C snippet verification ----------

_C_TYPES = (
    "unsigned long",
    "unsigned int",
    "unsigned short",
    "unsigned char",
    "signed char",
    "unsigned",
    "double",
    "float",
    "long",
    "int",
    "short",
    "char",
)

_C_RANK = {
    "char": 1,
    "signed char": 1,
    "unsigned char": 1,
    "short": 2,
    "unsigned short": 2,
    "int": 3,
    "unsigned int": 4,
    "long": 5,
    "unsigned long": 6,
    "float": 7,
    "double": 8,
}


def _c_norm_type(t):
    return "unsigned int" if t == "unsigned" else t


def _c_cast(val, typ):
    typ = _c_norm_type(typ)
    if typ == "double":
        return float(val)
    if typ == "float":
        return struct.unpack("f", struct.pack("f", float(val)))[0]
    iv = int(val)  # truncates toward zero for floats
    bits = C_LAYOUT[typ][0] * 8
    mask = (1 << bits) - 1
    iv &= mask
    if typ.startswith("unsigned"):
        return iv
    sign_bit = 1 << (bits - 1)
    return iv - (1 << bits) if (iv & sign_bit) else iv


def _c_div(a, b):
    """C99 integer division truncating toward zero."""
    q = abs(a) // abs(b)
    return -q if (a < 0) ^ (b < 0) else q


def _c_mod(a, b):
    return a - _c_div(a, b) * b


def _c_promote_int(typ):
    typ = _c_norm_type(typ)
    if typ in ("char", "signed char", "unsigned char", "short", "unsigned short"):
        return "int"
    return typ


def _c_uac(t1, t2):
    """C usual arithmetic conversions for LP64 primitive types."""
    t1, t2 = _c_norm_type(t1), _c_norm_type(t2)
    if "double" in (t1, t2):
        return "double"
    if "float" in (t1, t2):
        return "float"
    t1, t2 = _c_promote_int(t1), _c_promote_int(t2)
    if t1 == t2:
        return t1
    if "unsigned long" in (t1, t2):
        return "unsigned long"
    if "long" in (t1, t2):
        return "long"  # long (64-bit) holds all unsigned int (32-bit)
    if "unsigned int" in (t1, t2):
        return "unsigned int"
    return "int"


_C_TOKEN_RE = re.compile(
    r"\s*("
    r"\d+\.\d+[fF]?|\d+[uUlL]*"
    r"|'(?:\\.|[^'])'"
    r"|<<=|>>=|<<|>>|<=|>=|==|!=|&&|\|\||\+\+|--"
    r"|[+\-*/%&|^]="
    r"|[A-Za-z_]\w*"
    r"|[+\-*/%&|^~!<>=?:;(),{}]"
    r")"
)


class _MiniC:
    """Deterministic C subset interpreter supporting types, casts, sizeof, loops, and short-circuiting."""

    def __init__(self, code):
        self.tokens = _C_TOKEN_RE.findall(code)
        self.pos = 0
        self.env = {}  # name -> (val, type)
        self.output = []

    def peek(self, offset=0):
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else None

    def eat(self, expected=None):
        tok = self.peek()
        if expected is not None and tok != expected:
            raise ValueError(f"expected {expected}, got {tok} at {self.pos}")
        self.pos += 1
        return tok

    def _try_eat_type(self):
        t = self.peek()
        if t in ("unsigned", "signed"):
            nxt = self.peek(1)
            if nxt in ("char", "short", "int", "long"):
                self.eat()
                self.eat()
                return _c_norm_type(f"{t} {nxt}")
            if t == "unsigned":
                self.eat()
                return "unsigned int"
        if t in ("char", "short", "int", "long", "float", "double"):
            self.eat()
            return t
        return None

    def _looks_like_cast(self):
        if self.peek() != "(":
            return False
        save = self.pos
        self.eat("(")
        typ = self._try_eat_type()
        ok = typ is not None and self.peek() == ")"
        self.pos = save
        return ok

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
        elif self._peek_is_type():
            typ = self._try_eat_type()
            while True:
                name = self.eat()
                val = _c_cast(0, typ)
                if self.peek() == "=":
                    self.eat("=")
                    v, _ = self.eval_assign(eval_side=True)
                    val = _c_cast(v, typ)
                self.env[name] = (val, typ)
                if self.peek() == ",":
                    self.eat(",")
                else:
                    break
            self.eat(";")
        elif tok == "if":
            self.eat("if")
            self.eat("(")
            cond, _ = self.eval_expr(True)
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
        elif tok == "while":
            self.eat("while")
            self.eat("(")
            cond_pos = self.pos
            self.skip_balanced("(", ")")
            self.eat(")")
            body_pos = self.pos
            steps = 0
            while True:
                steps += 1
                if steps > 10000:
                    raise RuntimeError("loop bound exceeded")
                save = self.pos
                self.pos = cond_pos
                cond, _ = self.eval_expr(True)
                self.pos = body_pos
                if not cond:
                    self.skip_stmt()
                    break
                self.exec_stmt()
        elif tok == "do":
            self.eat("do")
            body_pos = self.pos
            self.skip_stmt()
            self.eat("while")
            self.eat("(")
            cond_pos = self.pos
            self.skip_balanced("(", ")")
            self.eat(")")
            self.eat(";")
            end_pos = self.pos
            steps = 0
            while True:
                steps += 1
                if steps > 10000:
                    raise RuntimeError("loop bound exceeded")
                self.pos = body_pos
                self.exec_stmt()
                self.pos = cond_pos
                cond, _ = self.eval_expr(True)
                if not cond:
                    break
            self.pos = end_pos
        elif tok == "printf":
            self.eat("printf")
            self.eat("(")
            # Parse format string skipped via tokens or simple %d/%u/%.2f
            # Note: our regex skips quotes if not matched; handle printf via simple expr args
            raise ValueError("printf with string literal not expected directly; use env or format")
        elif tok == ";":
            self.eat(";")
        else:
            self.eval_expr(True)
            self.eat(";")

    def _peek_is_type(self):
        save = self.pos
        t = self._try_eat_type()
        self.pos = save
        return t is not None

    def skip_balanced(self, open_tok, close_tok):
        depth = 0
        while self.pos < len(self.tokens):
            t = self.peek()
            if t == open_tok:
                depth += 1
            elif t == close_tok:
                if depth == 0:
                    return
                depth -= 1
            self.pos += 1

    def skip_stmt(self):
        tok = self.peek()
        if tok == "{":
            self.eat("{")
            depth = 1
            while depth > 0:
                t = self.eat()
                if t == "{":
                    depth += 1
                elif t == "}":
                    depth -= 1
        elif tok == "if":
            self.eat("if")
            self.eat("(")
            self.skip_balanced("(", ")")
            self.eat(")")
            self.skip_stmt()
            if self.peek() == "else":
                self.eat("else")
                self.skip_stmt()
        elif tok in ("while", "for"):
            self.eat()
            self.eat("(")
            self.skip_balanced("(", ")")
            self.eat(")")
            self.skip_stmt()
        elif tok == "do":
            self.eat("do")
            self.skip_stmt()
            self.eat("while")
            self.eat("(")
            self.skip_balanced("(", ")")
            self.eat(")")
            self.eat(";")
        else:
            while self.eat() != ";":
                pass

    def eval_expr(self, eval_side=True):
        val = self.eval_assign(eval_side)
        while self.peek() == ",":
            self.eat(",")
            val = self.eval_assign(eval_side)
        return val

    def eval_assign(self, eval_side=True):
        if self.peek(1) in ("=", "+=", "-=", "*=", "/=", "%="):
            name = self.eat()
            op = self.eat()
            rval, rtyp = self.eval_assign(eval_side)
            if not eval_side:
                _, ltyp = self.env[name]
                return _c_cast(0, ltyp), ltyp
            lval, ltyp = self.env[name]
            if op == "=":
                nv = _c_cast(rval, ltyp)
            else:
                ct = _c_uac(ltyp, rtyp)
                a, b = _c_cast(lval, ct), _c_cast(rval, ct)
                if op == "+=":
                    res = a + b
                elif op == "-=":
                    res = a - b
                elif op == "*=":
                    res = a * b
                elif op == "/=":
                    res = a / b if ct in ("float", "double") else _c_div(a, b)
                else:
                    res = _c_mod(a, b)
                nv = _c_cast(res, ltyp)
            self.env[name] = (nv, ltyp)
            return nv, ltyp
        return self.eval_ternary(eval_side)

    def eval_ternary(self, eval_side=True):
        cval, _ = self.eval_or(eval_side)
        if self.peek() == "?":
            self.eat("?")
            tval, ttyp = self.eval_expr(eval_side and bool(cval))
            self.eat(":")
            fval, ftyp = self.eval_ternary(eval_side and not bool(cval))
            ct = _c_uac(ttyp, ftyp)
            chosen = tval if cval else fval
            return _c_cast(chosen, ct), ct
        return cval, _

    def eval_or(self, eval_side=True):
        val, typ = self.eval_and(eval_side)
        while self.peek() == "||":
            self.eat("||")
            rval, _ = self.eval_and(eval_side and not bool(val))
            val = 1 if (bool(val) or bool(rval)) else 0
            typ = "int"
        return val, typ

    def eval_and(self, eval_side=True):
        val, typ = self.eval_bitor(eval_side)
        while self.peek() == "&&":
            self.eat("&&")
            rval, _ = self.eval_bitor(eval_side and bool(val))
            val = 1 if (bool(val) and bool(rval)) else 0
            typ = "int"
        return val, typ

    def eval_bitor(self, eval_side=True):
        val, typ = self.eval_bitxor(eval_side)
        while self.peek() == "|":
            self.eat("|")
            rval, rtyp = self.eval_bitxor(eval_side)
            ct = _c_uac(typ, rtyp)
            val, typ = _c_cast(int(val) | int(rval), ct), ct
        return val, typ

    def eval_bitxor(self, eval_side=True):
        val, typ = self.eval_bitand(eval_side)
        while self.peek() == "^":
            self.eat("^")
            rval, rtyp = self.eval_bitand(eval_side)
            ct = _c_uac(typ, rtyp)
            val, typ = _c_cast(int(val) ^ int(rval), ct), ct
        return val, typ

    def eval_bitand(self, eval_side=True):
        val, typ = self.eval_eq(eval_side)
        while self.peek() == "&":
            self.eat("&")
            rval, rtyp = self.eval_eq(eval_side)
            ct = _c_uac(typ, rtyp)
            val, typ = _c_cast(int(val) & int(rval), ct), ct
        return val, typ

    def eval_eq(self, eval_side=True):
        val, typ = self.eval_rel(eval_side)
        while self.peek() in ("==", "!="):
            op = self.eat()
            rval, rtyp = self.eval_rel(eval_side)
            ct = _c_uac(typ, rtyp)
            a, b = _c_cast(val, ct), _c_cast(rval, ct)
            val = int(a == b) if op == "==" else int(a != b)
            typ = "int"
        return val, typ

    def eval_rel(self, eval_side=True):
        val, typ = self.eval_shift(eval_side)
        while self.peek() in ("<", "<=", ">", ">="):
            op = self.eat()
            rval, rtyp = self.eval_shift(eval_side)
            ct = _c_uac(typ, rtyp)
            a, b = _c_cast(val, ct), _c_cast(rval, ct)
            if op == "<":
                val = int(a < b)
            elif op == "<=":
                val = int(a <= b)
            elif op == ">":
                val = int(a > b)
            else:
                val = int(a >= b)
            typ = "int"
        return val, typ

    def eval_shift(self, eval_side=True):
        val, typ = self.eval_add(eval_side)
        while self.peek() in ("<<", ">>"):
            op = self.eat()
            rval, _ = self.eval_add(eval_side)
            pt = _c_promote_int(typ)
            a = _c_cast(val, pt)
            val = _c_cast(a << int(rval) if op == "<<" else a >> int(rval), pt)
            typ = pt
        return val, typ

    def eval_add(self, eval_side=True):
        val, typ = self.eval_mul(eval_side)
        while self.peek() in ("+", "-"):
            op = self.eat()
            rval, rtyp = self.eval_mul(eval_side)
            ct = _c_uac(typ, rtyp)
            a, b = _c_cast(val, ct), _c_cast(rval, ct)
            val = _c_cast(a + b if op == "+" else a - b, ct)
            typ = ct
        return val, typ

    def eval_mul(self, eval_side=True):
        val, typ = self.eval_unary(eval_side)
        while self.peek() in ("*", "/", "%"):
            op = self.eat()
            rval, rtyp = self.eval_unary(eval_side)
            ct = _c_uac(typ, rtyp)
            a, b = _c_cast(val, ct), _c_cast(rval, ct)
            if op == "*":
                res = a * b
            elif op == "/":
                if not eval_side:
                    res = 0
                else:
                    res = a / b if ct in ("float", "double") else _c_div(a, b)
            else:
                res = 0 if not eval_side else _c_mod(a, b)
            val = _c_cast(res, ct)
            typ = ct
        return val, typ

    def eval_unary(self, eval_side=True):
        tok = self.peek()
        if tok == "sizeof":
            self.eat("sizeof")
            if self.peek() == "(":
                save = self.pos
                self.eat("(")
                typ = self._try_eat_type()
                if typ is not None and self.peek() == ")":
                    self.eat(")")
                    return C_LAYOUT[typ][0], "unsigned long"
                self.pos = save
            _, etyp = self.eval_unary(eval_side=False)
            return C_LAYOUT[_c_norm_type(etyp)][0], "unsigned long"
        if self._looks_like_cast():
            self.eat("(")
            typ = self._try_eat_type()
            self.eat(")")
            val, _ = self.eval_unary(eval_side)
            return _c_cast(val, typ), typ
        if tok in ("++", "--"):
            op = self.eat()
            name = self.eat()
            v, typ = self.env[name]
            if eval_side:
                v = _c_cast(v + (1 if op == "++" else -1), typ)
                self.env[name] = (v, typ)
            return v, typ
        if tok in ("+", "-", "!", "~"):
            op = self.eat()
            val, typ = self.eval_unary(eval_side)
            if op == "!":
                return (0 if val else 1), "int"
            pt = _c_promote_int(typ) if typ not in ("float", "double") else typ
            a = _c_cast(val, pt)
            if op == "+":
                return a, pt
            if op == "-":
                return _c_cast(-a, pt), pt
            return _c_cast(~int(a), pt), pt
        return self.eval_postfix(eval_side)

    def eval_postfix(self, eval_side=True):
        val, typ = self.eval_primary(eval_side)
        while self.peek() in ("++", "--"):
            op = self.eat()
            name = self.tokens[self.pos - 2]
            if eval_side:
                old_v, typ = self.env[name]
                nv = _c_cast(old_v + (1 if op == "++" else -1), typ)
                self.env[name] = (nv, typ)
                val = old_v
        return val, typ

    def eval_primary(self, eval_side=True):
        tok = self.eat()
        if tok == "(":
            val, typ = self.eval_expr(eval_side)
            self.eat(")")
            return val, typ
        if tok.startswith("'") and tok.endswith("'"):
            inner = tok[1:-1]
            ch = {"\\n": 10, "\\0": 0, "\\t": 9}.get(inner, ord(inner[0]))
            return ch, "int"  # character literal has type int in C
        if "." in tok:
            if tok.lower().endswith("f"):
                return _c_cast(float(tok[:-1]), "float"), "float"
            return float(tok), "double"
        if re.fullmatch(r"\d+[uUlL]*", tok):
            low = tok.lower()
            digits = int(low.rstrip("ul"))
            if "ul" in low or "lu" in low:
                return _c_cast(digits, "unsigned long"), "unsigned long"
            if "u" in low:
                return _c_cast(digits, "unsigned int"), "unsigned int"
            if "l" in low:
                return _c_cast(digits, "long"), "long"
            return _c_cast(digits, "int"), "int"
        if tok in self.env:
            return self.env[tok]
        raise ValueError(f"unknown token {tok}")


def _eval_c_var(code_lines, var_name):
    """Run _MiniC on C declaration/statement lines and return env[var_name][0]."""
    mc = _MiniC("\n".join(code_lines))
    mc.run()
    return mc.env[var_name][0]


# ---------- Skill 1: c_data_types ----------

def t_c_data_types(level, variant, rng):
    if level == 0:
        if variant == 0:
            # sizeof primitive array + scalar type
            typ_arr, sz_arr = rng.choice([("short", 2), ("int", 4), ("long", 8), ("double", 8)])
            n = rng.randint(5, 12)
            typ_sc, sz_sc = rng.choice([("char", 1), ("short", 2), ("int", 4), ("float", 4)])
            code = f"{typ_arr} arr[{n}];\n{typ_sc} x = 0;\nsize_t ans = sizeof(arr) + sizeof(x);"
            val = n * sz_arr + sz_sc
            # Second method: sum element-by-element + sizeof(x)
            chk = sum(sz_arr for _ in range(n)) + C_LAYOUT[typ_sc][0]
            stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                    f"```c\n{code}\n```\nGive an exact integer (in bytes).")
            sol = (f"`arr` has {n} elements of `{typ_arr}` ({sz_arr} bytes each), so `sizeof(arr) = {n * sz_arr}`.\n"
                   f"`sizeof(x)` for `{typ_sc}` is {sz_sc} bytes, giving `ans = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="array-size formula and element sum")
        if variant == 1:
            # Integer promotion in sizeof(c + s) or sizeof('a')
            kind = rng.choice(["promo", "charlit"])
            if kind == "promo":
                c_val = rng.randint(10, 40)
                s_val = rng.randint(10, 40)
                code_lines = [f"char c = {c_val};", f"short s = {s_val};", "int ans = (int)sizeof(c + s);"]
                val = 4
                chk = _eval_c_var(code_lines, "ans")
                code_str = "\n".join(code_lines)
                mistakes = [
                    (2, "chose the size of short without applying C integer promotion"),
                    (1, "chose the size of char, the first operand"),
                    (3, "added sizeof(char) + sizeof(short)"),
                ]
                sol = ("In C, operands smaller than `int` (`char` and `short`) undergo integer promotion to `int` before `+`.\n"
                       "Thus `c + s` has type `int`, and `sizeof(c + s)` evaluates to 4 bytes.")
            else:
                ch = rng.choice(["'A'", "'z'", "'0'"])
                code_lines = [f"char c = {ch};", f"int ans = (int)(sizeof({ch}) + sizeof(c));"]
                val = 4 + 1
                chk = _eval_c_var(code_lines, "ans")
                code_str = "\n".join(code_lines)
                mistakes = [
                    (2, "treated a character constant in C as type char (1 byte) instead of int (4 bytes)"),
                    (8, "treated char variable c as having size 4 bytes"),
                    (4, "only counted sizeof(character literal) and dropped sizeof(c)"),
                ]
                sol = (f"In C, a character constant like `{ch}` has type `int` (4 bytes), while variable `c` has type `char` (1 byte).\n"
                       f"Adding them gives `4 + 1 = 5` bytes.")
            stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                    f"```c\n{code_str}\n```")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="C integer-promotion rule and _MiniC interpreter")
        # variant == 2: unsigned char wraparound
        init = rng.randint(200, 250)
        add = rng.randint(15, 75)
        code_lines = [f"unsigned char u = {init};", f"u = u + {add};", "int ans = u;"]
        val = (init + add) % 256
        chk = _eval_c_var(code_lines, "ans")
        stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"`unsigned char` holds values `0..255` modulo 256.\n"
               f"`{init} + {add} = {init + add}`, and `{init + add} mod 256 = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="mod-256 arithmetic and _MiniC interpreter")

    if level == 1:
        if variant == 0:
            # unsigned char truncation after arithmetic on int
            a = rng.randint(300, 700)
            b = rng.randint(50, 150)
            code_lines = [f"int a = {a}, b = {b};", "unsigned char c = a - b;", "int ans = c;"]
            val = (a - b) % 256
            chk = _eval_c_var(code_lines, "ans")
            stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
            sol = (f"`a - b = {a - b}` exceeds `unsigned char` range `0..255`.\n"
                   f"Converting to `unsigned char` reduces modulo 256: `{a - b} mod 256 = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="mod-256 truncation and _MiniC interpreter")
        if variant == 1:
            # sizeof(c + s) + k * sizeof(f + d) + m * sizeof(i + l)
            k = rng.choice([1, 2])
            m = rng.choice([1, 2, 3])
            code_lines = [
                "char c = 1; short s = 2;",
                "float f = 1.5f; double d = 2.0;",
                "int i = 3; long l = 4L;",
                f"int ans = (int)(sizeof(c + s) + {k} * sizeof(f + d) + {m} * sizeof(i + l));",
            ]
            val = 4 + k * 8 + m * 8
            chk = _eval_c_var(code_lines, "ans")
            mistakes = [
                (2 + k * 8 + m * 8, "missed integer promotion of char + short to int"),
                (4 + k * 4 + m * 8, "assumed float + double stays float (4 bytes)"),
                (2 + k * 4 + m * 4, "used smaller operand sizes without any promotion"),
            ]
            if len({val, *(x[0] for x in mistakes)}) < 4:
                mistakes[1] = (4 + k * 4 + m * 4, "assumed float + double stays float and int + long stays int")
            stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```")
            sol = (f"`c + s` promotes to `int` (4 bytes), `f + d` promotes to `double` (8 bytes), and `i + l` promotes to `long` (8 bytes).\n"
                   f"Thus `ans = 4 + {k}*8 + {m}*8 = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="C type-rank table and _MiniC interpreter")
        # variant == 2: signed char two's complement from unsigned char
        u_val = rng.randint(150, 245)
        code_lines = [f"unsigned char u = {u_val};", "signed char s = u;", "int ans = s;"]
        val = u_val - 256
        chk = _eval_c_var(code_lines, "ans")
        stem = (f"{TYPE_RULES_LINE} Assume `signed char` uses 8-bit two's complement (`-128` to `127`) "
                f"when converting out-of-range values.\nWhat value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"In 8-bit two's complement, `{u_val}` has MSB 1 and represents `{u_val} - 256 = {val}`.\n"
               f"Assigning `s` to `int ans` sign-extends `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="two's complement wrap and _MiniC interpreter")

    # level == 2 (hard)
    if variant == 0:
        # unsigned short wraparound + sizeof check
        u0 = rng.randint(65500, 65530)
        add = rng.randint(40, 120)
        code_lines = [
            f"unsigned short x = {u0};",
            f"x = x + {add};",
            "char c = 1;",
            "int ans = x + (int)sizeof(c + 1);",
        ]
        val = ((u0 + add) % 65536) + 4
        chk = _eval_c_var(code_lines, "ans")
        stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"`x` wraps modulo `2^16 = 65536`: `({u0} + {add}) mod 65536 = {(u0 + add) % 65536}`.\n"
               f"`c + 1` promotes to `int`, so `sizeof(c + 1) = 4`, giving `ans = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="mod-65536 + promotion and _MiniC interpreter")
    if variant == 1:
        # sizeof does NOT evaluate side effects!
        a0 = rng.randint(5, 15)
        b0 = rng.randint(2, 6)
        code_lines = [
            f"int a = {a0}, b = {b0};",
            "short s = 3;",
            "int k = (int)sizeof(++a + s);",
            "int ans = a * 10 + k;",
        ]
        val = a0 * 10 + 4
        chk = _eval_c_var(code_lines, "ans")
        mistakes = [
            ((a0 + 1) * 10 + 4, "evaluated ++a inside sizeof (sizeof does not evaluate its operand)"),
            (a0 * 10 + 2, "took sizeof(++a + s) as sizeof(short) = 2 instead of sizeof(int) = 4"),
            ((a0 + 1) * 10 + 2, "both evaluated ++a inside sizeof and missed integer promotion to int"),
        ]
        stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```")
        sol = (f"`sizeof` is evaluated at compile time for non-VLA types, so `++a` is NOT executed (`a` stays {a0}).\n"
               f"`++a + s` has promoted type `int` (4 bytes), so `k = 4` and `ans = {a0}*10 + 4 = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="sizeof non-evaluation rule and _MiniC interpreter")
    # variant == 2 (hard, paired c_data_types + c_type_conversion)
    a0 = rng.randint(200, 250)
    b0 = rng.randint(20, 60)
    code_lines = [
        f"unsigned char a = {a0}, b = {b0};",
        "unsigned char c = a + b;",
        "int d = (a + b) / 2;",
        "int ans = c + d;",
    ]
    c_val = (a0 + b0) % 256
    d_val = (a0 + b0) // 2
    val = c_val + d_val
    chk = _eval_c_var(code_lines, "ans")
    stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
            f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
    sol = (f"`a + b = {a0 + b0}` wraps to `{c_val}` when stored in `unsigned char c`.\n"
           f"In `(a + b) / 2`, both promote to `int` BEFORE addition, so `d = {a0 + b0} / 2 = {d_val}`, and `ans = {val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="promotion-before-truncation and _MiniC interpreter",
                extra_skills=[{"skill": "c_data_types", "w": 0.6}, {"skill": "c_type_conversion", "w": 0.4}])


# ---------- Skill 2: c_type_conversion ----------

def t_c_type_conversion(level, variant, rng):
    if level == 0:
        if variant == 0:
            a = rng.randrange(5, 25, 2)  # odd
            b = 2
            c = rng.randrange(3, 19, 2)
            d = 4
            code_lines = [
                f"int a = {a}, b = {b}, c = {c}, d = {d};",
                "double r = a / b + (double)c / d;",
            ]
            val = F(a // b) + F(c, d)
            chk = F(_eval_c_var(code_lines, "r")).limit_denominator(1000)
            stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `r` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```\nGive the exact decimal value (to 2 decimal places).")
            sol = (f"`a / b` is integer division `{a} / {b} = {a // b}`, while `(double)c / d = {c} / {d} = {fmt_num(F(c, d))}`.\n"
                   f"Their sum is `r = {fmt_num(val)}`.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                        checked_by="exact Fraction and _MiniC interpreter", tol=0.005)
        if variant == 1:
            a = rng.choice([7, 9, 11, 13, 15])
            b = 4
            code_lines = [f"int a = {a}, b = {b};", "double x = a / b;", "double y = (double)a / b;",
                          "double r = x + y;"]
            val = F(a // b) + F(a, b)
            chk = F(_eval_c_var(code_lines, "r")).limit_denominator(1000)
            mistakes = [
                (fmt_num(F(a, b) * 2), "assumed a / b yields floating-point division because x is double"),
                (fmt_num(F(a // b) * 2), "assumed (double)a / b casts after integer division"),
                (fmt_num(F(a // b) + F(a, b) + 1), "rounded integer division up instead of truncating toward zero"),
            ]
            stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `r` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```")
            sol = (f"`x = a / b` performs integer division first (`{a // b}.0`).\n"
                   f"`y = (double)a / b` casts `a` to `double` first (`{fmt_num(F(a, b))}`), so `r = {fmt_num(val)}`.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=mistakes,
                        checked_by="exact Fraction and _MiniC interpreter")
        # variant == 2: negative integer division truncation toward zero + cast
        a = -rng.choice([7, 9, 11, 13, 17])
        b = 4
        code_lines = [f"int a = {a}, b = {b};", "double r = (double)(a / b) + (double)a / b;"]
        q = -((-a) // b)  # truncate toward zero
        val = F(q) + F(a, b)
        chk = F(_eval_c_var(code_lines, "r")).limit_denominator(1000)
        stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `r` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive the exact decimal value (to 2 decimal places).")
        sol = (f"In C99/C11, integer division truncates toward zero: `{a} / {b} = {q}`.\n"
               f"`(double)a / b = {fmt_num(F(a, b))}`, so `r = {q} + ({fmt_num(F(a, b))}) = {fmt_num(val)}`.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                    checked_by="truncation-toward-zero and _MiniC interpreter", tol=0.005)

    if level == 1:
        if variant == 0:
            # Explicit cast truncation sum
            x1 = rng.choice([2.7, 3.8, 4.6, 5.9])
            x2 = rng.choice([1.6, 2.5, 3.7, 4.4])
            code_lines = [
                f"double a = {x1}, b = {x2};",
                "int ans = (int)(a + b) - (int)a - (int)b;",
            ]
            val = int(x1 + x2) - int(x1) - int(x2)
            chk = _eval_c_var(code_lines, "ans")
            stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
            sol = (f"`(int)({x1} + {x2}) = (int)({x1 + x2:.1f}) = {int(x1 + x2)}`, while `(int)a = {int(x1)}` and `(int)b = {int(x2)}`.\n"
                   f"Subtracting gives `ans = {int(x1 + x2)} - {int(x1)} - {int(x2)} = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="direct truncation and _MiniC interpreter")
        if variant == 1:
            # Signed vs unsigned comparison trap!
            neg = -rng.randint(1, 9)
            pos = rng.randint(1, 9)
            t_v = rng.randint(10, 30)
            f_v = rng.randint(40, 70)
            code_lines = [
                f"int a = {neg};",
                f"unsigned int b = {pos}u;",
                f"int ans = (a < b) ? {t_v} : {f_v};",
            ]
            val = f_v  # neg converts to 2^32 + neg > pos
            chk = _eval_c_var(code_lines, "ans")
            mistakes = [
                (t_v, "compared signed int and unsigned int mathematically without usual arithmetic conversion"),
                (0, "returned the boolean comparison result instead of the ternary branch value"),
                (neg, "returned operand a instead of the ternary result"),
            ]
            stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```")
            sol = (f"When comparing `int` and `unsigned int`, `a = {neg}` is converted to `unsigned int` (`2^32 - {-neg}`), which exceeds `{pos}`.\n"
                   f"Therefore `a < b` is false (0), and `ans` gets `{f_v}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="usual-arithmetic-conversion rule and _MiniC interpreter")
        # variant == 2: int + unsigned int arithmetic then cast
        neg = -rng.randint(3, 12)
        u = rng.randint(20, 50)
        code_lines = [
            f"int a = {neg};",
            f"unsigned int b = {u}u;",
            "unsigned int c = a + b;",
            "int ans = (int)c;",
        ]
        val = (neg + u) & 0xFFFFFFFF
        chk = _eval_c_var(code_lines, "ans")
        stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"`a` is converted to `unsigned int` (`2^32 - {-neg}`); adding `{u}` wraps modulo `2^32` to `{val}`.\n"
               f"Since `{val}` fits in signed `int`, `ans = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="mod-2^32 conversion and _MiniC interpreter")

    # level == 2 (hard)
    if variant == 0:
        a = rng.choice([11, 13, 17, 19])
        b = 4
        c = rng.choice([3, 5, 7])
        d = 2
        code_lines = [
            f"int a = {a}, b = {b}, c = {c}, d = {d};",
            "double x = (double)(a / b) + (double)a / b - (c / (double)d);",
        ]
        val = F(a // b) + F(a, b) - F(c, d)
        chk = F(_eval_c_var(code_lines, "x")).limit_denominator(1000)
        stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `x` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive the exact decimal value (to 2 decimal places).")
        sol = (f"`(double)(a / b) = {a // b}`, `(double)a / b = {fmt_num(F(a, b))}`, and `c / (double)d = {fmt_num(F(c, d))}`.\n"
               f"Combining them yields `x = {fmt_num(val)}`.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                    checked_by="exact Fraction and _MiniC interpreter", tol=0.005)
    if variant == 1:
        # Mixed unsigned, int, and double promotion chain
        neg = -rng.randint(2, 6)
        pos = rng.randint(5, 11)
        code_lines = [
            f"int a = {neg};",
            f"unsigned int b = {pos}u;",
            "double c = (a > b) ? (double)pos_val : 0.0;".replace("pos_val", str(pos)),
        ]
        # Wait: let's also combine integer division & cast in ternary!
        k = rng.choice([5, 7, 9])
        code_lines = [
            f"int a = {neg}, k = {k};",
            f"unsigned int b = {pos}u;",
            "double r = (a < b) ? (double)k / 2 : (double)(k / 2) + 0.25;",
        ]
        val = F(k // 2) + F(1, 4)  # a < b is FALSE -> (double)(k // 2) + 0.25
        chk = F(_eval_c_var(code_lines, "r")).limit_denominator(1000)
        true_branch = F(k, 2)
        mistakes = [
            (fmt_num(true_branch), "evaluated a < b as signed comparison instead of unsigned"),
            (fmt_num(F(k // 2)), "dropped + 0.25 in the false branch"),
            (fmt_num(F(k, 2) + F(1, 4)), "avoided integer truncation in (k / 2) + 0.25"),
        ]
        stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `r` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```")
        sol = (f"`a = {neg}` promotes to `unsigned int` (`2^32 - {-neg} > {pos}`), so `a < b` is false.\n"
               f"The false branch computes `(double)({k} / 2) + 0.25 = {k // 2} + 0.25 = {fmt_num(val)}`.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=mistakes,
                    checked_by="UAC + truncation and _MiniC interpreter")
    # variant == 2 (hard, paired c_type_conversion + c_data_types)
    a = rng.randint(15, 29)
    b = 4
    code_lines = [
        f"int a = {a}, b = {b};",
        "char ch = 5;",
        "double r = (a / b) + (double)a / b + sizeof(ch + 1);",
    ]
    val = F(a // b) + F(a, b) + 4
    chk = F(_eval_c_var(code_lines, "r")).limit_denominator(1000)
    stem = (f"{TYPE_RULES_LINE}\nWhat value is stored in `r` after running:\n"
            f"```c\n" + "\n".join(code_lines) + "\n```\nGive the exact decimal value (to 2 decimal places).")
    sol = (f"`a / b = {a // b}`, `(double)a / b = {fmt_num(F(a, b))}`, and `ch + 1` promotes to `int` so `sizeof(ch + 1) = 4`.\n"
           f"Summing gives `r = {a // b} + {fmt_num(F(a, b))} + 4 = {fmt_num(val)}`.")
    return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                checked_by="promotion + Fraction and _MiniC interpreter", tol=0.005,
                extra_skills=[{"skill": "c_type_conversion", "w": 0.6}, {"skill": "c_data_types", "w": 0.4}])


# ---------- Skill 3: c_string_library ----------

def _c_str_bytes(s):
    """Represent a C string literal (with possible \\0 escapes) as a byte array."""
    out = []
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s) and s[i + 1] == "0":
            out.append(0)
            i += 2
        else:
            out.append(ord(s[i]))
            i += 1
    out.append(0)
    return out


def _c_strlen_sim(buf):
    idx = 0
    while buf[idx] != 0:
        idx += 1
    return idx


def _c_strcmp_sim(b1, b2):
    i = 0
    while True:
        c1, c2 = b1[i], b2[i]
        if c1 != c2:
            return -1 if c1 < c2 else 1
        if c1 == 0:
            return 0
        i += 1


def _c_strcat_sim(dest_buf, src_buf):
    out = list(dest_buf)
    pos = _c_strlen_sim(out)
    i = 0
    while src_buf[i] != 0:
        out[pos] = src_buf[i]
        pos += 1
        i += 1
    out[pos] = 0
    return bytes(out[:pos]).decode("ascii")


def t_c_string_library(level, variant, rng):
    if level == 0:
        if variant == 0:
            words = [("kernel", "os"), ("stack", "frame"), ("cache", "line"), ("graph", "node"), ("logic", "gate")]
            w1, w2 = rng.choice(words)
            buf = [0] * 32
            b1 = _c_str_bytes(w1)
            b2 = _c_str_bytes(w2)
            buf[:len(b1)] = b1
            res_str = _c_strcat_sim(buf, b2)
            val = len(w1) + len(w2)
            chk = len(res_str)
            stem = (f"What integer does the following C snippet print?\n"
                    f"```c\nchar s[32] = \"{w1}\";\nstrcat(s, \"{w2}\");\n"
                    f"printf(\"%zu\\n\", strlen(s));\n```\nGive an exact integer.")
            sol = (f"`strcat` appends `\"{w2}\"` onto `\"{w1}\"` to form `\"{res_str}\"`, excluding the single null terminator.\n"
                   f"Thus `strlen(s) = {len(w1)} + {len(w2)} = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="string length sum and C char-buffer simulation")
        if variant == 1:
            pairs = [("bit", "map"), ("net", "work"), ("data", "base"), ("pipe", "line"), ("hash", "key")]
            w1, w2 = rng.choice(pairs)
            buf = [0] * 32
            b1 = _c_str_bytes(w1)
            b2 = _c_str_bytes(w2)
            buf[:len(b1)] = b1
            val = _c_strcat_sim(buf, b2)
            chk = w1 + w2
            mistakes = [
                (w2 + w1, "reversed the order of destination and source in strcat"),
                (w1 + w2[1:], "overwrote the first character of the appended string"),
                (w1[:-1] + w2, "overwrote the last character of the destination string instead of '\\0'"),
            ]
            stem = (f"What string does the following C snippet print?\n"
                    f"```c\nchar s[32] = \"{w1}\";\nstrcat(s, \"{w2}\");\n"
                    f"printf(\"%s\\n\", s);\n```")
            sol = (f"`strcat(s, \"{w2}\")` finds the `'\\0'` at the end of `\"{w1}\"` and copies `\"{w2}\"` plus `'\\0'` there.\n"
                   f"This produces `\"{val}\"`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="string concatenation and C char-buffer simulation", force_mcq=True)
        # variant == 2: embedded \0 stops strlen
        p1 = rng.choice(["byte", "node", "tree", "loop", "port"])
        p2 = rng.choice(["code", "mask", "heap", "sort"])
        raw = f"{p1}\\0{p2}"
        buf = _c_str_bytes(raw)
        val = len(p1)
        chk = _c_strlen_sim(buf)
        stem = (f"What integer does the following C snippet print?\n"
                f"```c\nchar s[] = \"{raw}\";\nprintf(\"%zu\\n\", strlen(s));\n```\n"
                f"Give an exact integer.")
        sol = (f"`strlen` counts characters only up to the first null character `'\\0'`.\n"
               f"Since `\"{p1}\"` precedes `'\\0'`, `strlen(s)` returns `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="prefix length and C char-buffer simulation")

    if level == 1:
        if variant == 0:
            # sizeof(buf) vs strlen after strcat
            w1 = rng.choice(["heap", "disk", "bus", "alu"])
            w2 = rng.choice(["sort", "page", "port", "reg"])
            cap = rng.choice([20, 24, 30])
            buf = [0] * cap
            b1 = _c_str_bytes(w1)
            b2 = _c_str_bytes(w2)
            buf[:len(b1)] = b1
            res = _c_strcat_sim(buf, b2)
            val = cap + len(res)
            chk = cap + _c_strlen_sim(_c_str_bytes(res))
            stem = (f"Assume `char` is 1 byte. What integer does the following C snippet print?\n"
                    f"```c\nchar s[{cap}] = \"{w1}\";\nstrcat(s, \"{w2}\");\n"
                    f"printf(\"%zu\\n\", sizeof(s) + strlen(s));\n```\nGive an exact integer.")
            sol = (f"`sizeof(s)` is the fixed array capacity `{cap}`, whereas `strlen(s)` is `{len(res)}` for `\"{res}\"`.\n"
                   f"Their sum is `{cap} + {len(res)} = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="capacity + length and C char-buffer simulation")
        if variant == 1:
            # strcmp sign chooses which string to print/concatenate!
            cases = [
                ("CAT", "cat", "upper", "lower"),
                ("apple", "apricot", "first", "second"),
                ("code", "cod", "longer", "shorter"),
                ("zoo", "ant", "zebra", "ant"),
            ]
            a, b, tag_lt, tag_gt = rng.choice(cases)
            ba, bb = _c_str_bytes(a), _c_str_bytes(b)
            sign_sim = _c_strcmp_sim(ba, bb)
            sign_py = -1 if a < b else (1 if a > b else 0)
            assert sign_sim == sign_py
            val = tag_lt if sign_sim < 0 else (tag_gt if sign_sim > 0 else "equal")
            chk = tag_lt if sign_py < 0 else (tag_gt if sign_py > 0 else "equal")
            other = tag_gt if val == tag_lt else tag_lt
            mistakes = [
                (other, "reversed the ASCII sign of strcmp(a, b)"),
                ("equal", "treated strcmp as returning 0 (ignoring case or length differences)"),
                (val + "_" + other, "concatenated both branches instead of taking only the selected branch"),
            ]
            stem = (f"What string does the following C snippet print?\n"
                    f"```c\nchar a[] = \"{a}\", b[] = \"{b}\", out[32] = \"\";\n"
                    f"int c = strcmp(a, b);\n"
                    f"if (c < 0) strcat(out, \"{tag_lt}\");\n"
                    f"else if (c > 0) strcat(out, \"{tag_gt}\");\n"
                    f"else strcat(out, \"equal\");\n"
                    f"printf(\"%s\\n\", out);\n```")
            sol = (f"`strcmp` compares unsigned characters lexicographically; `'A'..'Z'` (65..90) precede `'a'..'z'` (97..122), and shorter prefixes precede longer strings.\n"
                   f"Comparing `\"{a}\"` and `\"{b}\"` gives `c {'<' if sign_sim < 0 else '>'} 0`, so `out` receives `\"{val}\"`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="lexicographic byte comparison and C char-buffer simulation", force_mcq=True)
        # variant == 2: strcmp sign with embedded \0 + strlen
        base = rng.choice(["ab", "xy", "pq"])
        tail = rng.choice(["cd", "zw"])
        a_raw = f"{base}\\0{tail}"
        b_raw = base
        ba, bb = _c_str_bytes(a_raw), _c_str_bytes(b_raw)
        cmp_s = _c_strcmp_sim(ba, bb)  # 0 because both stop at \0!
        val = (10 if cmp_s == 0 else (20 if cmp_s < 0 else 30)) + len(base)
        chk = (10 if base == b_raw else 20) + _c_strlen_sim(ba)
        stem = (f"What integer does the following C snippet print?\n"
                f"```c\nchar a[] = \"{a_raw}\", b[] = \"{b_raw}\";\n"
                f"int r = (strcmp(a, b) == 0) ? 10 : (strcmp(a, b) < 0 ? 20 : 30);\n"
                f"printf(\"%zu\\n\", r + strlen(a));\n```\nGive an exact integer.")
        sol = (f"Both `strcmp` and `strlen` stop at the first `'\\0'`, so `a` is treated as `\"{base}\"`, matching `b`.\n"
               f"Hence `strcmp(a, b) == 0` gives `r = 10`, and `strlen(a) = {len(base)}`, totaling `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="null-terminated string equality and C char-buffer simulation")

    # level == 2 (hard)
    if variant == 0:
        w1 = rng.choice(["gate", "mips", "risc", "fifo"])
        w2 = rng.choice(["exam", "core", "pipe", "node"])
        off = rng.randint(1, 2)
        buf = [0] * 32
        b1 = _c_str_bytes(w1)
        b2 = _c_str_bytes(w2)
        buf[:len(b1)] = b1
        # strcat(s, s2 + off)
        res = _c_strcat_sim(buf, b2[off:])
        val = len(res)
        chk = len(w1) + len(w2) - off
        stem = (f"What integer does the following C snippet print?\n"
                f"```c\nchar s[32] = \"{w1}\";\nchar t[] = \"{w2}\";\n"
                f"strcat(s, t + {off});\n"
                f"printf(\"%zu\\n\", strlen(s));\n```\nGive an exact integer.")
        sol = (f"`t + {off}` points to substring `\"{w2[off:]}\"` of length `{len(w2) - off}`.\n"
               f"`strcat` appends it to `\"{w1}\"` to give `\"{res}\"`, whose length is `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="pointer offset length and C char-buffer simulation")
    if variant == 1:
        w1 = rng.choice(["Byte", "Node", "Code", "Loop"])
        w2 = w1.lower()
        tail = rng.choice(["X", "Y", "Z"])
        # strcmp(w1, w2) < 0 because uppercase < lowercase in ASCII
        b1, b2 = _c_str_bytes(w1), _c_str_bytes(w2)
        cmp_res = _c_strcmp_sim(b1, b2)
        assert cmp_res < 0
        buf = [0] * 32
        buf[:len(b1)] = b1
        res = _c_strcat_sim(buf, _c_str_bytes(tail))
        val = res
        chk = w1 + tail
        mistakes = [
            (w2 + tail, "assumed lowercase precedes uppercase in ASCII (or reversed strcmp sign)"),
            (w1 + w2, "concatenated w1 and w2 instead of appending tail to the chosen string"),
            (tail + w1, "reversed strcat argument order"),
        ]
        stem = (f"What string does the following C snippet print?\n"
                f"```c\nchar a[32] = \"{w1}\", b[32] = \"{w2}\";\n"
                f"char *p = (strcmp(a, b) < 0) ? a : b;\n"
                f"strcat(p, \"{tail}\");\n"
                f"printf(\"%s\\n\", p);\n```")
        sol = (f"In ASCII, uppercase `'{w1[0]}'` ({ord(w1[0])}) is less than lowercase `'{w2[0]}'` ({ord(w2[0])}), so `strcmp(a, b) < 0`.\n"
               f"Thus `p` points to `a` (`\"{w1}\"`), and `strcat` produces `\"{val}\"`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="ASCII ordering and C char-buffer simulation", force_mcq=True)
    # variant == 2: chained strcat + strcmp with \0
    s1 = rng.choice(["ram", "cpu", "bus"])
    s2 = rng.choice(["io", "os", "db"])
    s3 = rng.choice(["ok", "hi"])
    buf = [0] * 32
    buf[:len(_c_str_bytes(s1))] = _c_str_bytes(s1)
    r1 = _c_strcat_sim(buf, _c_str_bytes(s2))
    buf2 = [0] * 32
    buf2[:len(_c_str_bytes(r1))] = _c_str_bytes(r1)
    r2 = _c_strcat_sim(buf2, _c_str_bytes(s3))
    cmp_val = _c_strcmp_sim(_c_str_bytes(r2), _c_str_bytes(r1))  # > 0 since r2 extends r1
    val = len(r2) + (10 if cmp_val > 0 else 0)
    chk = len(s1) + len(s2) + len(s3) + 10
    stem = (f"What integer does the following C snippet print?\n"
            f"```c\nchar a[32] = \"{s1}\", b[32] = \"{s1}{s2}\";\n"
            f"strcat(a, \"{s2}\");\nstrcat(a, \"{s3}\");\n"
            f"int bonus = (strcmp(a, b) > 0) ? 10 : 0;\n"
            f"printf(\"%zu\\n\", strlen(a) + bonus);\n```\nGive an exact integer.")
    sol = (f"After both `strcat` calls, `a` holds `\"{r2}\"` (length `{len(r2)}`), which extends `b` (`\"{s1}{s2}\"`).\n"
           f"Thus `strcmp(a, b) > 0`, giving `bonus = 10` and total `{val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="prefix comparison + total length and C char-buffer simulation")


# ---------- Skill 4 & 5: c_struct_basics and c_unions ----------

def _struct_size_formula(fields):
    """fields: list of (name, size, align). Returns total padded size."""
    off = 0
    max_a = 1
    for _, sz, al in fields:
        off = ((off + al - 1) // al) * al
        off += sz
        max_a = max(max_a, al)
    return ((off + max_a - 1) // max_a) * max_a, max_a


def _struct_size_tape(fields):
    """Independent byte-tape simulator for struct layout."""
    tape = []
    max_a = 1
    for name, sz, al in fields:
        while len(tape) % al != 0:
            tape.append("PAD")
        for _ in range(sz):
            tape.append(name)
        max_a = max(max_a, al)
    while len(tape) % max_a != 0:
        tape.append("PAD")
    return len(tape), max_a


def _union_size_formula(fields):
    max_sz = max(sz for _, sz, _ in fields)
    max_al = max(al for _, _, al in fields)
    return ((max_sz + max_al - 1) // max_al) * max_al, max_al


def _union_size_tape(fields):
    max_sz = max(sz for _, sz, _ in fields)
    max_al = max(al for _, _, al in fields)
    tape = ["U"] * max_sz
    while len(tape) % max_al != 0:
        tape.append("PAD")
    return len(tape), max_al


def _fmt_struct_decl(name, members):
    lines = [f"struct {name} {{"] + [f"    {decl};" for decl in members] + ["};"]
    return "\n".join(lines)


def t_c_struct_basics(level, variant, rng):
    if level == 0:
        if variant == 0:
            # Classic 3-field padded struct
            t_mid, sz_mid = rng.choice([("int", 4), ("long", 8), ("short", 2)])
            fields = [("a", 1, 1), ("b", sz_mid, sz_mid), ("c", 1, 1)]
            val, _ = _struct_size_formula(fields)
            chk, _ = _struct_size_tape(fields)
            decl = _fmt_struct_decl("S", ["char a", f"{t_mid} b", "char c"])
            stem = (f"{ALIGN_RULES_LINE}\nWhat is `sizeof(struct S)` for:\n```c\n{decl}\n```\n"
                    f"Give an exact integer (in bytes).")
            sol = (f"`a` is at offset 0 (1 byte). `b` aligns to {sz_mid} at offset {sz_mid}..{2 * sz_mid - 1}. "
                   f"`c` sits at offset {2 * sz_mid} (1 byte).\n"
                   f"Padding to a multiple of max alignment {sz_mid} gives `{val}` bytes.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="offset formula and byte-tape simulation")
        if variant == 1:
            t_big, sz_big = rng.choice([("int", 4), ("double", 8)])
            fields = [("a", 1, 1), ("b", sz_big, sz_big), ("c", 2, 2)]
            val, max_a = _struct_size_formula(fields)
            chk, _ = _struct_size_tape(fields)
            raw_sum = 1 + sz_big + 2
            no_tail = sz_big + sz_big + 2
            decl = _fmt_struct_decl("S", ["char a", f"{t_big} b", "short c"])
            mistakes = [
                (raw_sum, "summed member sizes without any alignment padding"),
                (no_tail, "aligned members internally but omitted trailing struct padding"),
                (2 * sz_big, "packed char and short together as if the compiler reordered struct fields"),
            ]
            stem = (f"{ALIGN_RULES_LINE}\nWhat is `sizeof(struct S)` for:\n```c\n{decl}\n```")
            sol = (f"`a` takes byte 0, `b` aligns to {sz_big} at {sz_big}..{2 * sz_big - 1}, and `c` takes {2 * sz_big}..{2 * sz_big + 1}.\n"
                   f"Rounding up to a multiple of {max_a} yields `{val}` bytes.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="offset formula and byte-tape simulation")
        # variant == 2: array inside struct
        k = rng.choice([5, 6, 7, 9])
        fields = [("buf", k, 1), ("x", 4, 4), ("flag", 1, 1)]
        val, _ = _struct_size_formula(fields)
        chk, _ = _struct_size_tape(fields)
        decl = _fmt_struct_decl("S", [f"char buf[{k}]", "int x", "char flag"])
        stem = (f"{ALIGN_RULES_LINE}\nWhat is `sizeof(struct S)` for:\n```c\n{decl}\n```\n"
                f"Give an exact integer (in bytes).")
        x_off = ((k + 3) // 4) * 4
        sol = (f"`buf` occupies bytes `0..{k - 1}` (align 1), so `x` starts at `{x_off}..{x_off + 3}` and `flag` at `{x_off + 4}`.\n"
               f"Trailing padding to a multiple of 4 gives `{val}` bytes.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="offset formula and byte-tape simulation")

    if level == 1:
        if variant == 0:
            # Difference between bad ordering and packed ordering (2 + 1 + k <= 8 so B saves 8 bytes)
            k = rng.choice([3, 4, 5])
            bad = [("c1", 1, 1), ("d", 8, 8), ("s", 2, 2), ("c2", k, 1)]
            good = [("d", 8, 8), ("s", 2, 2), ("c1", 1, 1), ("c2", k, 1)]
            s_bad, _ = _struct_size_formula(bad)
            s_good, _ = _struct_size_formula(good)
            t_bad, _ = _struct_size_tape(bad)
            t_good, _ = _struct_size_tape(good)
            val = s_bad - s_good
            chk = t_bad - t_good
            d1 = _fmt_struct_decl("A", ["char c1", "double d", "short s", f"char c2[{k}]"])
            d2 = _fmt_struct_decl("B", ["double d", "short s", "char c1", f"char c2[{k}]"])
            stem = (f"{ALIGN_RULES_LINE}\nConsider:\n```c\n{d1}\n{d2}\n```\n"
                    f"Compute `sizeof(struct A) - sizeof(struct B)`. Give an exact integer (in bytes).")
            sol = (f"`struct A` places `c1` before `double` (7 pad bytes) and pads tail to 8, giving `{s_bad}` bytes.\n"
                   f"`struct B` packs smaller fields after `double`, giving `{s_good}` bytes; difference = `{val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="offset formula and byte-tape simulation")
        if variant == 1:
            k = rng.choice([3, 5, 7])
            fields = [("a", 2, 2), ("b", k, 1), ("d", 8, 8), ("c", 4, 4)]
            val, max_a = _struct_size_formula(fields)
            chk, _ = _struct_size_tape(fields)
            raw_sum = 2 + k + 8 + 4
            no_tail = ((2 + k + 7) // 8) * 8 + 8 + 4
            d_off = ((2 + k + 7) // 8) * 8
            mistakes = [
                (raw_sum, "summed field sizes without alignment padding"),
                (no_tail, "forgot trailing struct padding to a multiple of max alignment 8"),
                (val - 8, "under-counted padding before double d"),
            ]
            decl = _fmt_struct_decl("S", ["short a", f"char b[{k}]", "double d", "int c"])
            stem = (f"{ALIGN_RULES_LINE}\nWhat is `sizeof(struct S)` for:\n```c\n{decl}\n```")
            sol = (f"`a` takes `0..1`, `b` takes `2..{2 + k - 1}`, and `d` aligns at `{d_off}..{d_off + 7}`.\n"
                   f"`c` takes `{d_off + 8}..{d_off + 11}`, and trailing padding to multiple of 8 gives `{val}` bytes.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="offset formula and byte-tape simulation")
        # variant == 2: array of structs
        cnt = rng.randint(3, 6)
        k = rng.choice([3, 5])
        fields = [("tag", 1, 1), ("val", 4, 4), ("buf", k, 1)]
        sz1, _ = _struct_size_formula(fields)
        sz2, _ = _struct_size_tape(fields)
        val = cnt * sz1
        chk = cnt * sz2
        decl = _fmt_struct_decl("Item", ["char tag", "int val", f"char buf[{k}]"])
        stem = (f"{ALIGN_RULES_LINE}\nGiven:\n```c\n{decl}\nstruct Item arr[{cnt}];\n```\n"
                f"What is `sizeof(arr)`? Give an exact integer (in bytes).")
        sol = (f"Each `struct Item` has size `{sz1}` bytes (aligned to 4-byte multiple).\n"
               f"An array of `{cnt}` elements has `sizeof(arr) = {cnt} * {sz1} = {val}` bytes.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="struct-array formula and byte-tape simulation")

    # level == 2 (hard): nested struct!
    if variant == 0:
        inner_k = rng.choice([3, 5, 7])
        inner = [("t", 1, 1), ("v", 4, 4), ("b", inner_k, 1)]
        in_sz, in_al = _struct_size_formula(inner)
        in_sz2, in_al2 = _struct_size_tape(inner)
        outer = [("flag", 1, 1), ("in", in_sz, in_al), ("end", 1, 1)]
        val, _ = _struct_size_formula(outer)
        chk, _ = _struct_size_tape([("flag", 1, 1), ("in", in_sz2, in_al2), ("end", 1, 1)])
        decl = (
            _fmt_struct_decl("Inner", ["char t", "int v", f"char b[{inner_k}]"]) + "\n" +
            _fmt_struct_decl("Outer", ["char flag", "struct Inner in", "char end"])
        )
        stem = (f"{ALIGN_RULES_LINE} A nested struct has alignment equal to its largest member's alignment.\n"
                f"What is `sizeof(struct Outer)` for:\n```c\n{decl}\n```\nGive an exact integer (in bytes).")
        sol = (f"`struct Inner` has size `{in_sz}` and alignment `{in_al}`.\n"
               f"`Outer` places `flag` at 0, `in` at `{in_al}..{in_al + in_sz - 1}`, `end` at `{in_al + in_sz}`, and pads to `{val}` bytes.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="nested-struct formula and byte-tape simulation")
    if variant == 1:
        inner_k = rng.choice([2, 3, 5])
        inner = [("s", 2, 2), ("d", 8, 8), ("c", inner_k, 1)]
        in_sz, in_al = _struct_size_formula(inner)
        in_sz2, in_al2 = _struct_size_tape(inner)
        outer = [("a", 4, 4), ("in", in_sz, in_al), ("b", 2, 2)]
        val, out_al = _struct_size_formula(outer)
        chk, _ = _struct_size_tape([("a", 4, 4), ("in", in_sz2, in_al2), ("b", 2, 2)])
        no_nest_align = ((4 + in_sz + 2 + out_al - 1) // out_al) * out_al
        no_tail = 8 + in_sz + 2
        raw_sum = 4 + (2 + 8 + inner_k) + 2
        mistakes = [
            (no_nest_align, "forgot to align nested struct Inner to its alignment 8"),
            (no_tail, "omitted trailing padding at the end of struct Outer"),
            (raw_sum, "summed all primitive sizes without any alignment padding"),
        ]
        decl = (
            _fmt_struct_decl("Inner", ["short s", "double d", f"char c[{inner_k}]"]) + "\n" +
            _fmt_struct_decl("Outer", ["int a", "struct Inner in", "short b"])
        )
        stem = (f"{ALIGN_RULES_LINE} A nested struct has alignment equal to its largest member's alignment.\n"
                f"What is `sizeof(struct Outer)` for:\n```c\n{decl}\n```")
        sol = (f"`struct Inner` has size `{in_sz}` and alignment `8` (from `double d`).\n"
               f"In `Outer`, `a` takes `0..3`, `in` aligns to `8..{8 + in_sz - 1}`, `b` takes `{8 + in_sz}..{8 + in_sz + 1}`, padding to `{val}` bytes.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="nested-struct formula and byte-tape simulation")
    # variant == 2: offsetof(Outer, end) + sizeof(Outer)
    in_k = rng.choice([3, 5])
    inner = [("c", 1, 1), ("l", 8, 8), ("s", in_k, 1)]
    in_sz, in_al = _struct_size_formula(inner)
    in_sz2, in_al2 = _struct_size_tape(inner)
    outer = [("a", 2, 2), ("in", in_sz, in_al), ("end", 4, 4)]
    out_sz, _ = _struct_size_formula(outer)
    out_sz2, _ = _struct_size_tape([("a", 2, 2), ("in", in_sz2, in_al2), ("end", 4, 4)])
    end_off = 8 + in_sz  # a at 0..1, in at 8..8+in_sz-1, end (align 4) at 8+in_sz (since in_sz%8==0)
    val = out_sz + end_off
    chk = out_sz2 + end_off
    decl = (
        _fmt_struct_decl("Inner", ["char c", "long l", f"char s[{in_k}]"]) + "\n" +
        _fmt_struct_decl("Outer", ["short a", "struct Inner in", "int end"])
    )
    stem = (f"{ALIGN_RULES_LINE} A nested struct has alignment equal to its largest member's alignment.\n"
            f"Given:\n```c\n{decl}\n```\n"
            f"Compute `sizeof(struct Outer) + offsetof(struct Outer, end)`. Give an exact integer (in bytes).")
    sol = (f"`struct Inner` has size `{in_sz}` and alignment `8`, so `in` starts at offset `8` and `end` starts at `{end_off}`.\n"
           f"`sizeof(struct Outer) = {out_sz}`, giving `{out_sz} + {end_off} = {val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="offsetof + sizeof formula and byte-tape simulation")


def t_c_unions(level, variant, rng):
    if level == 0:
        if variant == 0:
            k = rng.choice([5, 6, 7, 9, 10])
            fields = [("i", 4, 4), ("buf", k, 1), ("c", 1, 1)]
            val, al = _union_size_formula(fields)
            chk, _ = _union_size_tape(fields)
            decl = f"union U {{\n    int i;\n    char buf[{k}];\n    char c;\n}};"
            stem = (f"{ALIGN_RULES_LINE} A union's size is at least its largest member and is padded to a multiple "
                    f"of its largest member alignment.\nWhat is `sizeof(union U)` for:\n```c\n{decl}\n```\n"
                    f"Give an exact integer (in bytes).")
            sol = (f"The largest member is `char buf[{k}]` ({k} bytes) and max alignment is `4` (from `int`).\n"
                   f"Rounding `{k}` up to a multiple of `4` gives `{val}` bytes.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="union formula and byte-tape simulation")
        if variant == 1:
            k = rng.choice([9, 10, 11, 13])
            fields = [("d", 8, 8), ("buf", k, 1), ("s", 2, 2)]
            val, al = _union_size_formula(fields)
            chk, _ = _union_size_tape(fields)
            mistakes = [
                (k, "used the largest member size without padding to max alignment 8"),
                (8, "used sizeof(double) without checking larger char array member"),
                (8 + k + 2, "summed member sizes like a struct instead of taking max for a union"),
            ]
            decl = f"union U {{\n    double d;\n    char buf[{k}];\n    short s;\n}};"
            stem = (f"{ALIGN_RULES_LINE} A union's size is at least its largest member and is padded to a multiple "
                    f"of its largest member alignment.\nWhat is `sizeof(union U)` for:\n```c\n{decl}\n```")
            sol = (f"The largest member is `buf[{k}]` ({k} bytes) and the largest alignment is `8` (`double`).\n"
                   f"Rounding `{k}` up to a multiple of `8` gives `{val}` bytes.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="union formula and byte-tape simulation")
        # variant == 2: array of unions
        k = rng.choice([5, 7, 9])
        cnt = rng.randint(3, 6)
        fields = [("x", 4, 4), ("a", k, 1)]
        u1, _ = _union_size_formula(fields)
        u2, _ = _union_size_tape(fields)
        val = cnt * u1
        chk = cnt * u2
        decl = f"union U {{\n    int x;\n    char a[{k}];\n}};\nunion U arr[{cnt}];"
        stem = (f"{ALIGN_RULES_LINE} A union's size is padded to a multiple of its largest member alignment.\n"
                f"What is `sizeof(arr)` for:\n```c\n{decl}\n```\nGive an exact integer (in bytes).")
        sol = (f"`sizeof(union U)` rounds `{k}` up to a multiple of `4`, giving `{u1}` bytes.\n"
               f"`sizeof(arr) = {cnt} * {u1} = {val}` bytes.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="union-array formula and byte-tape simulation")

    if level == 1:
        if variant == 0:
            # sizeof(struct) - sizeof(union) with identical fields
            k = rng.choice([5, 7, 9])
            fields = [("c", 1, 1), ("d", 8, 8), ("buf", k, 1), ("i", 4, 4)]
            s_sz, _ = _struct_size_formula(fields)
            u_sz, _ = _union_size_formula(fields)
            s_t, _ = _struct_size_tape(fields)
            u_t, _ = _union_size_tape(fields)
            val = s_sz - u_sz
            chk = s_t - u_t
            body = f"    char c;\n    double d;\n    char buf[{k}];\n    int i;"
            stem = (f"{ALIGN_RULES_LINE}\nConsider a struct and a union with the same members:\n"
                    f"```c\nstruct S {{\n{body}\n}};\nunion U {{\n{body}\n}};\n```\n"
                    f"Compute `sizeof(struct S) - sizeof(union U)`. Give an exact integer (in bytes).")
            sol = (f"`struct S` lays fields sequentially with padding (`{s_sz}` bytes).\n"
                   f"`union U` overlaps them (`max({k}, 8)` padded to multiple of 8 = `{u_sz}` bytes); difference = `{val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="struct-vs-union formulas and byte-tape simulations")
        if variant == 1:
            # Union containing a struct and an array
            sk = rng.choice([3, 5])
            uk = rng.choice([10, 14, 18])
            s_fields = [("t", 1, 1), ("x", 4, 4), ("b", sk, 1)]
            s_sz, s_al = _struct_size_formula(s_fields)
            s_sz2, s_al2 = _struct_size_tape(s_fields)
            u_fields = [("st", s_sz, s_al), ("raw", uk, 1), ("d", 8, 8)]
            val, _ = _union_size_formula(u_fields)
            chk, _ = _union_size_tape([("st", s_sz2, s_al2), ("raw", uk, 1), ("d", 8, 8)])
            mistakes = [
                (uk, "forgot to pad union size to a multiple of max alignment 8"),
                (s_sz + uk + 8, "summed union members instead of overlapping them"),
                (max(s_sz, uk, 8) - 4 if max(s_sz, uk, 8) % 8 == 0 else ((max(s_sz, uk, 8) + 3) // 4) * 4,
                 "aligned union to 4 bytes instead of 8 (from double d)"),
            ]
            decl = (
                f"struct S {{ char t; int x; char b[{sk}]; }};\n"
                f"union U {{\n    struct S st;\n    char raw[{uk}];\n    double d;\n}};"
            )
            stem = (f"{ALIGN_RULES_LINE}\nWhat is `sizeof(union U)` for:\n```c\n{decl}\n```")
            sol = (f"`struct S` has size `{s_sz}` and alignment `4`; `double d` raises max alignment of `U` to `8`.\n"
                   f"Max member size is `{max(s_sz, uk, 8)}`, which pads to `{val}` bytes (multiple of 8).")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="nested union formula and byte-tape simulation")
        # variant == 2: little-endian byte overlay in union
        b0, b1, b2, b3 = rng.sample(range(0x12, 0x7E), 4)
        u_val = (b3 << 24) | (b2 << 16) | (b1 << 8) | b0
        idx = rng.randint(0, 3)
        val = [b0, b1, b2, b3][idx]
        chk = u_val.to_bytes(4, "little")[idx]
        decl = f"union U {{\n    unsigned int x;\n    unsigned char b[4];\n}};\nunion U u;\nu.x = 0x{u_val:08X};"
        stem = (f"{TYPE_RULES_LINE} Assume a little-endian machine.\nWhat value is `u.b[{idx}]` after running:\n"
                f"```c\n{decl}\n```\nGive an exact integer (in decimal).")
        sol = (f"In little-endian order, the least significant byte (`0x{b0:02X}`) sits at `b[0]` and the MSB (`0x{b3:02X}`) at `b[3]`.\n"
               f"Thus `u.b[{idx}] = 0x{val:02X} = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="bit-shift extraction and to_bytes(little)")

    # level == 2 (hard): tagged union inside struct!
    if variant == 0:
        uk = rng.choice([9, 13, 17])
        u_fields = [("i", 4, 4), ("buf", uk, 1), ("d", 8, 8)]
        u_sz, u_al = _union_size_formula(u_fields)
        u_sz2, u_al2 = _union_size_tape(u_fields)
        s_fields = [("tag", 1, 1), ("val", u_sz, u_al), ("ok", 1, 1)]
        val, _ = _struct_size_formula(s_fields)
        chk, _ = _struct_size_tape([("tag", 1, 1), ("val", u_sz2, u_al2), ("ok", 1, 1)])
        decl = (
            f"struct Tagged {{\n    char tag;\n    union {{\n        int i;\n"
            f"        char buf[{uk}];\n        double d;\n    }} val;\n    char ok;\n}};"
        )
        stem = (f"{ALIGN_RULES_LINE}\nWhat is `sizeof(struct Tagged)` for:\n```c\n{decl}\n```\n"
                f"Give an exact integer (in bytes).")
        sol = (f"The anonymous union has max size `{uk}` and max alignment `8`, giving union size `{u_sz}` (align `8`).\n"
               f"`tag` takes byte 0, `val` sits at `8..{8 + u_sz - 1}`, `ok` at `{8 + u_sz}`, and trailing padding gives `{val}` bytes.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="tagged-union formula and byte-tape simulation")
    if variant == 1:
        uk = rng.choice([5, 7, 10])
        u_fields = [("s", 2, 2), ("buf", uk, 1), ("l", 8, 8)]
        u_sz, u_al = _union_size_formula(u_fields)
        u_sz2, u_al2 = _union_size_tape(u_fields)
        s_fields = [("hdr", 4, 4), ("u", u_sz, u_al), ("tail", 2, 2)]
        val, _ = _struct_size_formula(s_fields)
        chk, _ = _struct_size_tape([("hdr", 4, 4), ("u", u_sz2, u_al2), ("tail", 2, 2)])
        no_u_pad = ((8 + uk + 2 + 7) // 8) * 8
        no_tail = 8 + u_sz + 2
        sum_all = 4 + (2 + uk + 8) + 2
        mistakes = [
            (no_u_pad, "did not pad the inner union to a multiple of its 8-byte alignment"),
            (no_tail, "omitted trailing struct padding to a multiple of 8"),
            (sum_all, "summed all inner union fields instead of overlapping them"),
        ]
        decl = (
            f"struct Packet {{\n    int hdr;\n    union {{\n        short s;\n"
            f"        char buf[{uk}];\n        long l;\n    }} u;\n    short tail;\n}};"
        )
        stem = (f"{ALIGN_RULES_LINE}\nWhat is `sizeof(struct Packet)` for:\n```c\n{decl}\n```")
        sol = (f"The inner union has size `{u_sz}` (multiple of `8`) and alignment `8`.\n"
               f"`hdr` takes `0..3`, `u` aligns at `8..{8 + u_sz - 1}`, `tail` takes `{8 + u_sz}..{8 + u_sz + 1}`, padding to `{val}` bytes.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="tagged-union formula and byte-tape simulation")
    # variant == 2 (hard, paired c_unions + c_struct_basics)
    k = rng.choice([5, 7, 9])
    u_fields = [("c", k, 1), ("i", 4, 4)]
    u_sz, u_al = _union_size_formula(u_fields)
    u_sz2, u_al2 = _union_size_tape(u_fields)
    s_fields = [("kind", 1, 1), ("data", u_sz, u_al), ("d", 8, 8), ("end", 1, 1)]
    val, _ = _struct_size_formula(s_fields)
    chk, _ = _struct_size_tape([("kind", 1, 1), ("data", u_sz2, u_al2), ("d", 8, 8), ("end", 1, 1)])
    decl = (
        f"union Data {{ char c[{k}]; int i; }};\n"
        f"struct Node {{\n    char kind;\n    union Data data;\n    double d;\n    char end;\n}};"
    )
    stem = (f"{ALIGN_RULES_LINE}\nWhat is `sizeof(struct Node)` for:\n```c\n{decl}\n```\n"
            f"Give an exact integer (in bytes).")
    sol = (f"`union Data` has size `{u_sz}` and alignment `4`.\n"
           f"In `Node`, `kind` takes byte 0, `data` takes `4..{4 + u_sz - 1}`, `d` aligns to 8, and `end` + tail padding give `{val}` bytes.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="union+struct formula and byte-tape simulation",
                extra_skills=[{"skill": "c_unions", "w": 0.6}, {"skill": "c_struct_basics", "w": 0.4}])


# ---------- Skill 6: c_while_do_while ----------

def t_c_while_do_while(level, variant, rng):
    if level == 0:
        if variant == 0:
            # do-while vs while when initial condition is false
            x0 = rng.randint(10, 20)
            step = rng.randint(3, 7)
            code_lines = [
                f"int x = {x0}, c1 = 0, c2 = 0;",
                f"while (x < {x0}) {{ c1++; x += {step}; }}",
                f"do {{ c2++; x += {step}; }} while (x < {x0});",
                "int ans = c1 * 10 + c2;",
            ]
            val = 1
            chk = _eval_c_var(code_lines, "ans")
            stem = (f"What value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
            sol = (f"Since `x = {x0}`, `x < {x0}` is immediately false, so the `while` loop executes `0` times (`c1 = 0`).\n"
                   f"A `do-while` loop tests the condition after its body, so it executes once (`c2 = 1`), giving `ans = 1`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="loop entry semantics and _MiniC interpreter")
        if variant == 1:
            # Halving while loop count
            n0 = rng.choice([24, 30, 36, 48, 60, 80, 100])
            code_lines = [
                f"int n = {n0}, cnt = 0;",
                "while (n > 1) { n /= 2; cnt++; }",
            ]
            # Count exact halving steps
            cnt = 0
            t = n0
            while t > 1:
                t //= 2
                cnt += 1
            val = cnt
            chk = _eval_c_var(code_lines, "cnt")
            mistakes = [
                (cnt + 1, "off by one (included final n == 1 check as an extra iteration)"),
                (cnt - 1, "off by one (stopped at n == 2 instead of n == 1)"),
                (n0 // 2, "confused iteration count of halving with n / 2"),
            ]
            stem = (f"What value is stored in `cnt` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```")
            sol = (f"Each iteration replaces `n` by `floor(n / 2)` until `n <= 1`.\n"
                   f"Starting from `{n0}`, this takes `{val}` iterations (`floor(log2({n0}))`).")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="bit-length halving and _MiniC interpreter")
        # variant == 2: arithmetic progression while loop sum
        start = rng.randint(2, 5)
        step = rng.randint(3, 5)
        lim = start + step * rng.randint(4, 6)
        code_lines = [
            f"int i = {start}, sum = 0;",
            f"while (i <= {lim}) {{ sum += i; i += {step}; }}",
        ]
        terms = list(range(start, lim + 1, step))
        val = sum(terms)
        chk = _eval_c_var(code_lines, "sum")
        stem = (f"What value is stored in `sum` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"`i` takes values `{terms}` before exceeding `{lim}`.\n"
               f"Summing those `{len(terms)}` terms gives `sum = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="AP sum formula and _MiniC interpreter")

    if level == 1:
        if variant == 0:
            # do-while with --x vs x--
            x0 = rng.randint(5, 9)
            code_lines = [
                f"int x = {x0}, cnt = 0, sum = 0;",
                "do { sum += x; cnt++; } while (--x > 0);",
                "int ans = sum + cnt;",
            ]
            # Iterations: x = x0, x0-1, ..., 1 -> x0 iterations, sum = x0*(x0+1)//2
            val = x0 * (x0 + 1) // 2 + x0
            chk = _eval_c_var(code_lines, "ans")
            stem = (f"What value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
            sol = (f"Body runs for `x = {x0}, {x0 - 1}, ..., 1` because `--x` decrements before testing `> 0` (stopping when `x` hits 0).\n"
                   f"So `cnt = {x0}` and `sum = {x0 * (x0 + 1) // 2}`, giving `ans = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="triangular sum and _MiniC interpreter")
        if variant == 1:
            # while (x-- > 0) side effect on x + iteration count
            x0 = rng.randint(4, 7)
            code_lines = [
                f"int x = {x0}, sum = 0, cnt = 0;",
                "while (x-- > 0) { sum += x; cnt++; }",
                "int ans = sum + cnt;",
            ]
            # x=x0..1 -> cnt = x0, sum = (x0-1)*x0//2
            s_val = sum(range(x0))
            val = s_val + x0
            chk = _eval_c_var(code_lines, "ans")
            mistakes = [
                (sum(range(1, x0 + 1)) + x0, "added pre-decrement x (x0..1) instead of post-decrement x (x0-1..0)"),
                (s_val + (x0 - 1), "confused x-- > 0 with --x > 0 (ran x0 - 1 iterations instead of x0)"),
                (sum(range(1, x0 + 1)) + (x0 + 1), "included an extra iteration for x == 0"),
            ]
            stem = (f"What value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```")
            sol = (f"`x-- > 0` runs `{x0}` times (`cnt = {x0}`), decrementing `x` before the body so `sum = 0 + ... + {x0 - 1} = {s_val}`.\n"
                   f"Therefore `ans = {s_val} + {x0} = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="post-decrement loop sum and _MiniC interpreter")
        # variant == 2: multiplicative while loop
        k = rng.choice([2, 3])
        lim = rng.choice([80, 120, 200, 250])
        code_lines = [
            "int p = 1, s = 0;",
            f"while (p < {lim}) {{ s += p; p *= {k}; }}",
        ]
        s, p = 0, 1
        while p < lim:
            s += p
            p *= k
        val = s
        chk = _eval_c_var(code_lines, "s")
        stem = (f"What value is stored in `s` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"`p` visits powers of `{k}` strictly below `{lim}`.\n"
               f"Summing that geometric progression gives `s = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="geometric series and _MiniC interpreter")

    # level == 2 (hard)
    if variant == 0:
        # GCD subtraction loop in C while
        a0 = rng.randint(18, 45)
        b0 = rng.randint(12, 35)
        while math.gcd(a0, b0) == min(a0, b0):
            b0 += 3
        code_lines = [
            f"int a = {a0}, b = {b0}, steps = 0;",
            "while (a != b) { if (a > b) a -= b; else b -= a; steps++; }",
            "int ans = a + steps;",
        ]
        a, b, steps = a0, b0, 0
        while a != b:
            if a > b:
                a -= b
            else:
                b -= a
            steps += 1
        val = math.gcd(a0, b0) + steps
        chk = _eval_c_var(code_lines, "ans")
        stem = (f"What value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"The subtraction Euclidean loop converges to `a = b = gcd({a0}, {b0}) = {a}` after `{steps}` subtractions.\n"
               f"Hence `ans = {a} + {steps} = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="gcd + step trace and _MiniC interpreter")
    if variant == 1:
        # do-while with post-decrement in condition + inner modification
        x0 = rng.randint(10, 16)
        code_lines = [
            f"int x = {x0}, cnt = 0;",
            "do { x -= 2; cnt++; } while (x-- > 3);",
            "int ans = cnt * 10 + x;",
        ]
        x, cnt = x0, 0
        while True:
            x -= 2
            cnt += 1
            cond = x > 3
            x -= 1
            if not cond:
                break
        val = cnt * 10 + x
        chk = _eval_c_var(code_lines, "ans")
        # Distractors
        # 1) forgot post-decrement in while when false
        mistakes = [
            (cnt * 10 + (x + 1), "forgot that x-- still decrements x when the while condition evaluates to false"),
            ((cnt - 1) * 10 + x, "off by one on loop iteration count"),
            ((cnt + 1) * 10 + (x - 3), "continued one extra iteration past x <= 3"),
        ]
        stem = (f"What value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```")
        sol = (f"Each pass does `x -= 2`, checks `x > 3`, and always decrements `x` once more via `x--` (net `-3` per pass).\n"
               f"After `{cnt}` passes, `x` stops at `{x}`, giving `ans = {cnt}*10 + ({x}) = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="closed-form trace and _MiniC interpreter")
    # variant == 2 (hard, paired c_while_do_while + c_relational_logical_operators)
    a0 = rng.randint(2, 4)
    lim = rng.randint(4, 7)
    code_lines = [
        f"int a = {a0}, b = 0, cnt = 0;",
        f"while (a < {lim} && ++b < 10) {{ cnt++; if (b % 2 == 0) a++; }}",
        "int ans = a * 100 + b * 10 + cnt;",
    ]
    a, b, cnt = a0, 0, 0
    while a < lim:
        b += 1
        if not (b < 10):
            break
        cnt += 1
        if b % 2 == 0:
            a += 1
    val = a * 100 + b * 10 + cnt
    chk = _eval_c_var(code_lines, "ans")
    stem = (f"What value is stored in `ans` after running:\n"
            f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
    sol = (f"When `a < {lim}` is true, `++b < 10` runs and increments `b`; when `a` reaches `{lim}`, `&&` short-circuits so `b` stops incrementing.\n"
           f"Tracing gives `a = {a}`, `b = {b}`, `cnt = {cnt}`, so `ans = {val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="short-circuit trace and _MiniC interpreter",
                extra_skills=[{"skill": "c_while_do_while", "w": 0.6},
                              {"skill": "c_relational_logical_operators", "w": 0.4}])


# ---------- Skill 7: c_relational_logical_operators ----------

def t_c_relational_logical_operators(level, variant, rng):
    if level == 0:
        if variant == 0:
            # Chained relational: a > b > c
            a = rng.randint(6, 12)
            b = rng.randint(3, a - 1)
            c = rng.randint(2, b - 1)
            code_lines = [f"int a = {a}, b = {b}, c = {c};", "int ans = (a > b > c) + (c < b < a);"]
            # (a > b) -> 1; 1 > c -> 0 (since c >= 2). (c < b) -> 1; 1 < a -> 1!
            val = 0 + 1
            chk = _eval_c_var(code_lines, "ans")
            stem = (f"What value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
            sol = (f"Relational operators associate left-to-right and yield `0` or `1`: `(a > b) > c` is `1 > {c} = 0`.\n"
                   f"`(c < b) < a` is `1 < {a} = 1`, so `ans = 0 + 1 = 1`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="left-assoc relational rule and _MiniC interpreter")
        if variant == 1:
            a = rng.randint(7, 12)
            b = rng.randint(4, a - 1)
            c = rng.randint(2, b - 1)
            code_lines = [f"int a = {a}, b = {b}, c = {c};", "int ans = (a > b > c);"]
            val = 0
            chk = _eval_c_var(code_lines, "ans")
            mistakes = [
                (1, "read a > b > c as mathematical chained inequality instead of (a > b) > c"),
                (c, "returned operand c instead of boolean 0/1"),
                (-1, "assumed false relational expression returns -1 instead of 0"),
            ]
            stem = (f"What value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```")
            sol = (f"In C, `a > b > c` parses as `(a > b) > c`. Since `{a} > {b}` evaluates to `1`, it becomes `1 > {c}`.\n"
                   f"Because `1 > {c}` is false, `ans = 0`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="left-assoc relational rule and _MiniC interpreter")
        # variant == 2: short-circuit || with pre-increment
        x0 = rng.randint(2, 6)
        y0 = rng.randint(3, 7)
        code_lines = [
            f"int x = {x0}, y = {y0};",
            "int r = (x > 0) || (++y > 0);",
            "int ans = r * 10 + y;",
        ]
        val = 10 + y0
        chk = _eval_c_var(code_lines, "ans")
        stem = (f"What value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"Since `x > 0` is true (`1`), `||` short-circuits and `++y` is never evaluated (`y` stays {y0}).\n"
               f"Thus `r = 1` and `ans = 10 + {y0} = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="short-circuit || rule and _MiniC interpreter")

    if level == 1:
        if variant == 0:
            a0 = 0
            b0 = rng.randint(2, 5)
            c0 = rng.randint(3, 7)
            code_lines = [
                f"int a = {a0}, b = {b0}, c = {c0};",
                "int r = (a && ++b) || (++c && 0);",
                "int ans = r * 100 + b * 10 + c;",
            ]
            # a is 0 -> ++b skipped (b stays b0); RHS: ++c runs (c=c0+1), && 0 -> 0; r = 0
            val = 0 + b0 * 10 + (c0 + 1)
            chk = _eval_c_var(code_lines, "ans")
            stem = (f"What value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
            sol = (f"`a == 0` short-circuits `a && ++b` (`b` stays `{b0}`), yielding `0`, so the RHS of `||` must run.\n"
                   f"`++c` increments `c` to `{c0 + 1}`, then `&& 0` makes `r = 0`, giving `ans = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="short-circuit trace and _MiniC interpreter")
        if variant == 1:
            # Precedence: && binds tighter than || !
            x0 = rng.randint(1, 3)
            y0 = rng.randint(2, 5)
            z0 = rng.randint(3, 6)
            code_lines = [
                f"int x = {x0}, y = {y0}, z = {z0};",
                "int r = x || ++y && ++z;",
                "int ans = r * 100 + y * 10 + z;",
            ]
            # Parses as x || (++y && ++z). Since x!=0, RHS skipped!
            val = 100 + y0 * 10 + z0
            chk = _eval_c_var(code_lines, "ans")
            mistakes = [
                (100 + y0 * 10 + (z0 + 1), "evaluated left-to-right as (x || ++y) && ++z, incrementing z"),
                (100 + (y0 + 1) * 10 + (z0 + 1), "evaluated ++y and ++z without short-circuiting"),
                (y0 * 10 + z0, "confused boolean result r with 0"),
            ]
            stem = (f"What value is stored in `ans` after running:\n"
                    f"```c\n" + "\n".join(code_lines) + "\n```")
            sol = (f"Because `&&` has higher precedence than `||`, the expression parses as `x || (++y && ++z)`.\n"
                   f"Since `x = {x0}` is nonzero, `||` short-circuits the entire RHS: `y` and `z` stay `{y0}` and `{z0}`, giving `ans = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="&&-over-|| precedence and _MiniC interpreter")
        # variant == 2: ! and ++ side effect
        a0 = rng.randint(1, 3)
        b0 = rng.randint(2, 5)
        code_lines = [
            f"int a = {a0}, b = {b0};",
            "int r = (!a && ++b) || (b++ && ++a);",
            "int ans = r * 100 + a * 10 + b;",
        ]
        # !a is 0 -> ++b skipped; RHS: b++ is b0 (!=0), b becomes b0+1; ++a makes a=a0+1 (!=0) -> r=1
        val = 100 + (a0 + 1) * 10 + (b0 + 1)
        chk = _eval_c_var(code_lines, "ans")
        stem = (f"What value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"`!a` is `0`, so `++b` is short-circuited; then `(b++ && ++a)` runs `b++` (true, `b` becomes `{b0 + 1}`) and `++a` (`a = {a0 + 1}`).\n"
               f"Thus `r = 1` and `ans = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="short-circuit + negation trace and _MiniC interpreter")

    # level == 2 (hard)
    if variant == 0:
        a0 = rng.randint(1, 3)
        b0 = rng.randint(1, 3)
        c0 = rng.randint(2, 5)
        code_lines = [
            f"int a = {a0}, b = {b0}, c = {c0};",
            "int r = --a && ++b || ++c && b++;",
            "int ans = r * 1000 + a * 100 + b * 10 + c;",
        ]
        # (--a && ++b) || (++c && b++)
        a1 = a0 - 1
        if a1 != 0:
            b1 = b0 + 1
            c1 = c0
            r = 1
        else:
            # --a was 0, so ++b skipped; RHS ++c && b++ runs
            c1 = c0 + 1
            b1 = b0 + 1  # b++ returns b0 != 0, increments b
            r = 1
        val = r * 1000 + a1 * 100 + b1 * 10 + c1
        chk = _eval_c_var(code_lines, "ans")
        stem = (f"What value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
        sol = (f"`&&` binds tighter than `||`, so `(--a && ++b)` is evaluated before `|| (++c && b++)`.\n"
               f"Tracing short-circuits gives `r = {r}, a = {a1}, b = {b1}, c = {c1}`, hence `ans = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="precedence + short-circuit trace and _MiniC interpreter")
    if variant == 1:
        a0 = 1
        b0 = rng.randint(2, 4)
        c0 = rng.randint(3, 6)
        code_lines = [
            f"int a = {a0}, b = {b0}, c = {c0};",
            "int r = a-- && --b || ++c;",
            "int ans = r * 1000 + a * 100 + b * 10 + c;",
        ]
        # (a-- && --b) || ++c: a-- yields 1 (a becomes 0), --b yields b0-1 >= 1 (true), so ++c skipped!
        val = 1000 + 0 * 100 + (b0 - 1) * 10 + c0
        chk = _eval_c_var(code_lines, "ans")
        mistakes = [
            (1000 + 0 * 100 + (b0 - 1) * 10 + (c0 + 1), "evaluated ++c without short-circuiting after left side of || was true"),
            (0 * 1000 + 0 * 100 + b0 * 10 + (c0 + 1), "treated a-- as 0 (pre-decrement) and short-circuited --b"),
            (1000 + 1 * 100 + (b0 - 1) * 10 + c0, "forgot that a-- decrements a to 0"),
        ]
        stem = (f"What value is stored in `ans` after running:\n"
                f"```c\n" + "\n".join(code_lines) + "\n```")
        sol = (f"`a--` evaluates to `1` (true) while setting `a = 0`, so `--b` runs (`b = {b0 - 1}`, nonzero).\n"
               f"Because `(a-- && --b)` is `1`, `|| ++c` short-circuits (`c` stays `{c0}`), giving `ans = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="post-decrement + short-circuit and _MiniC interpreter")
    # variant == 2: equality vs relational + logical
    x0 = rng.randint(3, 6)
    y0 = rng.randint(2, 5)
    code_lines = [
        f"int x = {x0}, y = {y0}, z = 0;",
        "int r = (x > y == 1) && (++z || y--);",
        "int ans = r * 100 + z * 10 + y;",
    ]
    # x > y is 1; 1 == 1 is 1; ++z is 1 -> y-- skipped!
    val = 100 + 10 + y0
    chk = _eval_c_var(code_lines, "ans")
    stem = (f"What value is stored in `ans` after running:\n"
            f"```c\n" + "\n".join(code_lines) + "\n```\nGive an exact integer.")
    sol = (f"`>` binds tighter than `==`, so `(x > y) == 1` is `1 == 1` (true). Then `++z` makes `z = 1` (true), short-circuiting `y--`.\n"
           f"Thus `r = 1, z = 1, y = {y0}`, giving `ans = {val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="relational-equality precedence and _MiniC interpreter")


# ---------- Skill 8: case_analysis ----------

def t_case_analysis(level, variant, rng):
    if level == 0:
        if variant == 0:
            # Average-case linear search (target guaranteed present, uniform)
            n = rng.randrange(11, 41, 2)  # odd -> integer (n+1)/2
            val = F(n + 1, 2)
            chk = sum(F(k, n) for k in range(1, n + 1))
            stem = (f"Linear search scans an array of `n = {n}` distinct elements from index 0 to `{n - 1}`. "
                    f"The target is guaranteed to be in the array, equally likely at each position. "
                    f"What is the average-case number of key comparisons (`A[i] == key`)? Give an exact integer.")
            sol = (f"Position `k` (`1 <= k <= {n}`) takes `k` comparisons with probability `1/{n}`.\n"
                   f"The average is `(1 + 2 + ... + {n}) / {n} = ({n} + 1) / 2 = {fmt_num(val)}`.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                        checked_by="closed-form (n+1)/2 and uniform sum")
        if variant == 1:
            n = rng.randrange(10, 36, 2)  # even -> .5
            val = F(n + 1, 2)
            chk = sum(F(k, n) for k in range(1, n + 1))
            mistakes = [
                (fmt_num(F(n, 2)), "used n/2 instead of (n+1)/2 for uniform 1..n positions"),
                (fmt_num(F(n)), "gave worst-case comparisons n instead of average case"),
                (fmt_num(F(n - 1, 2)), "used (n-1)/2 (off by one from 0-indexing)"),
            ]
            stem = (f"Linear search scans an array of `n = {n}` distinct elements. "
                    f"If the target is guaranteed present and equally likely at every index, "
                    f"what is the average-case number of key comparisons (`A[i] == key`)?")
            sol = (f"With equal probability `1/{n}` at each of the `{n}` positions, expected comparisons equal `(n + 1) / 2`.\n"
                   f"Substituting `n = {n}` gives `({n} + 1) / 2 = {fmt_num(val)}`.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=mistakes,
                        checked_by="closed-form (n+1)/2 and uniform sum")
        # variant == 2: best + worst + total over all n positions
        n = rng.randint(8, 20)
        val = 1 + n + n * (n + 1) // 2
        chk = 1 + n + sum(range(1, n + 1))
        stem = (f"For linear search on an array of `n = {n}` distinct elements (counting `A[i] == key` comparisons), "
                f"let `B` be the best-case comparisons, `W` the worst-case comparisons, and `S` the sum of comparisons "
                f"across all `{n}` successful positions. Compute `B + W + S`. Give an exact integer.")
        sol = (f"Best case is `B = 1`, worst case is `W = {n}`, and `S = {n}*({n}+1)/2 = {n * (n + 1) // 2}`.\n"
               f"Thus `B + W + S = 1 + {n} + {n * (n + 1) // 2} = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="closed-form and explicit loop sum")

    if level == 1:
        if variant == 0:
            # Present with probability p, absent with 1-p
            p_num, p_den = rng.choice([(1, 2), (3, 4), (4, 5), (2, 5)])
            p = F(p_num, p_den)
            # Pick n so p*(n+1)/2 + (1-p)*n has denominator dividing 100
            n = rng.choice([19, 25, 39, 45]) if p_den == 5 else rng.choice([15, 23, 31, 39])
            val = p * F(n + 1, 2) + (1 - p) * n
            chk = sum((p / n) * k for k in range(1, n + 1)) + (1 - p) * n
            stem = (f"Linear search checks an array of `n = {n}` distinct elements. The target is present with probability "
                    f"`{fmt_num(p)}` (uniformly across all `{n}` positions) and absent with probability `{fmt_num(1 - p)}` "
                    f"(taking `{n}` comparisons). What is the expected number of key comparisons? "
                    f"Give the exact decimal value (to 2 decimal places).")
            sol = (f"Expected comparisons = `p * (n + 1) / 2 + (1 - p) * n`.\n"
                   f"With `p = {fmt_num(p)}` and `n = {n}`, this equals `{fmt_num(p)} * {fmt_num(F(n + 1, 2))} + {fmt_num(1 - p)} * {n} = {fmt_num(val)}`.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                        checked_by="weighted expectation formula and explicit sum", tol=0.005)
        if variant == 1:
            p = F(1, 2)
            n = rng.choice([11, 15, 19, 23, 27])
            val = p * F(n + 1, 2) + (1 - p) * n
            chk = sum((p / n) * k for k in range(1, n + 1)) + (1 - p) * n
            mistakes = [
                (fmt_num(F(n + 1, 2)), "ignored the 1/2 probability that the key is absent (taking n comparisons)"),
                (fmt_num(p * F(n + 1, 2)), "omitted the (1 - p) * n term when the key is not found"),
                (fmt_num(p * F(n, 2) + (1 - p) * n), "used n/2 instead of (n+1)/2 for successful search"),
            ]
            stem = (f"Linear search runs on `n = {n}` distinct elements. With probability `1/2`, the key is in the array "
                    f"(equally likely at any position); with probability `1/2`, it is absent (requiring `{n}` comparisons). "
                    f"What is the average number of key comparisons?")
            sol = (f"Expected comparisons = `(1/2) * ({n} + 1)/2 + (1/2) * {n}`.\n"
                   f"Evaluating gives `{fmt_num(p * F(n + 1, 2))} + {fmt_num((1 - p) * n)} = {fmt_num(val)}`.")
            return dict(stem=stem, value=fmt_num(val), check=chk, solution=sol, mistakes=mistakes,
                        checked_by="weighted expectation formula and explicit sum")
        # variant == 2: sorted array with early stop on A[i] >= x
        n = rng.choice([7, 12, 17, 22])  # 2n+1 = 15, 25, 35, 45? Wait: n*(n+2)/(2n+1)
        # Pick n so 2n+1 divides n+2 or 5: e.g. n=2->8/5=1.6; n=7->63/15=4.2; n=12->168/25=6.72; n=22->528/45
        n = rng.choice([2, 7, 12])  # 2n+1 in {5, 15, 25}, exact 2 dp!
        if n == 2:
            n = 7  # keep n nontrivial
        val = F(n * (n + 2), 2 * n + 1)
        # Explicit enumeration over x in 1..2n+1
        comps = []
        arr = [2 * i for i in range(1, n + 1)]
        for x in range(1, 2 * n + 2):
            c = 0
            for a in arr:
                c += 1
                if a >= x:
                    break
            comps.append(c)
        chk = F(sum(comps), len(comps))
        stem = (f"A sorted array holds `{n}` elements `[2, 4, ..., {2 * n}]`. A search key `x` is chosen uniformly from "
                f"`{{1, 2, ..., {2 * n + 1}}}`. Linear search compares `A[i]` with `x` from left to right and stops as soon as "
                f"`A[i] >= x` or the array ends. What is the expected number of element comparisons? "
                f"Give the exact decimal value (to 2 decimal places).")
        sol = (f"Keys `2k - 1` and `2k` (`1 <= k <= {n}`) each stop at index `k` (`k` comparisons), and `x = {2 * n + 1}` takes `{n}` comparisons.\n"
               f"Average = `(2 * {n}*({n}+1)/2 + {n}) / {2 * n + 1} = {fmt_num(val)}`.")
        return dict(stem=stem, value=fmt_num(val), check=chk, solution=sol, mistakes=[],
                    checked_by="closed-form and explicit key enumeration", tol=0.005)

    # level == 2 (hard): non-uniform access weights!
    if variant == 0:
        # Proportional weights 1, 2, ..., n (or reversed n, n-1, ..., 1)
        n = rng.choice([4, 5, 7, 9])
        # p_i = i / (n*(n+1)/2), cost_i = i -> E = sum(i^2) / sum(i) = (2n+1)/3
        # Choose n so (2n+1) % 3 == 0? No, 2n+1 is never mult of 3? Wait: n=4->9/3=3! n=7->15/3=5! n=10->21/3=7!
        n = rng.choice([4, 7, 10, 13])
        tot_w = n * (n + 1) // 2
        val = F(2 * n + 1, 3)
        chk = sum(F(i * i, tot_w) for i in range(1, n + 1))
        stem = (f"Linear search checks an array of `n = {n}` elements (`i = 1..{n}`) where element `i` is searched with "
                f"probability `i / {tot_w}` (guaranteed present). What is the expected number of comparisons (`A[i] == key`)? "
                f"Give an exact integer.")
        sol = (f"Expected comparisons = `sum(i^2 for i=1..{n}) / {tot_w} = [n(n+1)(2n+1)/6] / [n(n+1)/2] = (2n + 1) / 3`.\n"
               f"For `n = {n}`, this equals `(2*{n} + 1) / 3 = {fmt_num(val)}`.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                    checked_by="sum-of-squares identity and explicit weighted sum")
    if variant == 1:
        # Decreasing weights p_i proportional to (n + 1 - i) -> E = (n + 2) / 3
        n = rng.choice([4, 7, 10, 13])  # n+2 divisible by 3!
        tot_w = n * (n + 1) // 2
        val = F(n + 2, 3)
        chk = sum(F(i * (n + 1 - i), tot_w) for i in range(1, n + 1))
        mistakes = [
            (fmt_num(F(n + 1, 2)), "assumed uniform distribution (n+1)/2 instead of front-weighted probabilities"),
            (fmt_num(F(2 * n + 1, 3)), "used increasing weights i instead of decreasing weights (n + 1 - i)"),
            (fmt_num(F(n + 2, 3) + 1), "off by one from 0-indexed position count"),
        ]
        stem = (f"An array of `n = {n}` elements is ordered from most frequent to least frequent so that position `i` "
                f"(`1 <= i <= {n}`) is queried with probability `({n + 1} - i) / {tot_w}` (target always present). "
                f"What is the expected number of comparisons in linear search?")
        sol = (f"Expected comparisons = `sum(i * ({n + 1} - i)) / {tot_w} = (n + 2) / 3`.\n"
               f"Plugging in `n = {n}` gives `({n} + 2) / 3 = {fmt_num(val)}`.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=mistakes,
                    checked_by="weighted sum identity and explicit enumeration")
    # variant == 2: geometric weights 1/2, 1/4, ..., 1/2^(n-1), and remaining 1/2^(n-1) at position n
    n = rng.choice([4, 5, 6])
    # P(pos i) = 2^-i for i=1..n-1, P(pos n) = 2^-(n-1) -> E = 2 - 2^-(n-1)
    probs = [F(1, 1 << i) for i in range(1, n)] + [F(1, 1 << (n - 1))]
    val = sum(F(i + 1) * probs[i] for i in range(n))
    chk = F(2) - F(1, 1 << (n - 1))
    # Multiply by 2^(n-1) in stem or keep exact decimal (for n=4: 2 - 1/8 = 1.875; for n=3: 1.75)
    # Use n=3 or ask for 16 * E so integer or exact fraction/2dp! Wait: n=3 gives 1.75 (exact 2 dp!)
    # Better: ask for 2^(n-1) * E or keep n=3 -> 1.75, or for n=4,5,6 ask for `2^{n-1} * E` or `E` as exact fraction!
    # Wait: let's ask "Give an exact integer" for `16 * E`? No, better to give clean binary-power weights with n=3 or p_i = 1/2, 1/4, 1/8, 1/8 (n=4 -> 1.875 -> 3 dp, or express exact fraction `15/8`)!
    # Actually `bank/common.py` accepts `15/8` and `SPEC.md` shows `7/36` as an example of `answer`! Let's ask for exact fraction OR keep n=3 -> 1.75? For Hard, n=4..6 with exact fraction `p/q` (`tolerance=0`) or `p` in `{1/2, 1/4, ...}`!
    # Wait: if a student enters decimal or fraction, `tolerance=0` on `15/8` is exact if stem says "Give an exact fraction (e.g. 7/4)". Even better: use `p = 1/2, 1/4, 1/8, 1/8`? Wait, why not use weights `[4/10, 3/10, 2/10, 1/10]` or `n=3`? No, for Hard, geometric weights `[1/2, 1/4, ..., 1/2^n]` + absent prob `1/2^n` (taking `n` comparisons) gives `E = sum_{i=1}^n i/2^i + n/2^n = 2 - 2/2^n - n/2^n + n/2^n = 2 - 1/2^(n-1)`! Same clean identity! And if we ask "Give an exact fraction `p/q` in lowest terms" (with `tolerance=0`), `fmt_num` formats `15/8` or `31/16` cleanly! Wait: for `n=4`, `(v*100).denominator != 1` so `fmt_num` returns `"15/8"`!
    stem = (f"In a list of `n = {n}` items, position `i` (`1 <= i <= {n - 1}`) is queried with probability `1 / 2^i`, "
            f"and position `{n}` is queried with probability `1 / 2^{n - 1}` (target always present). "
            f"What is the expected number of comparisons? Give an exact reduced fraction `p/q`.")
    sol = (f"`E = sum(i / 2^i for i=1..{n - 1}) + {n} / 2^{n - 1}`.\n"
           f"Using `sum_{{i=1}}^m i / 2^i = 2 - (m + 2)/2^m` simplifies this to `2 - 1 / 2^{n - 1} = {fmt_num(val)}`.")
    return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                checked_by="geometric-weighted sum and closed-form 2 - 2^-(n-1)", tol=0)


# ---------- Skill 9: comparison_sort_lower_bound ----------

def _ceil_log2_doubling(leaves):
    h = 0
    p = 1
    while p < leaves:
        p <<= 1
        h += 1
    return h


def t_comparison_sort_lower_bound(level, variant, rng):
    if level == 0:
        if variant == 0:
            n = rng.choice([3, 4, 5])
            f = math.factorial(n)
            val = (f - 1).bit_length()
            chk = _ceil_log2_doubling(f)
            stem = (f"What is the decision-tree lower bound `ceil(log2(n!))` on the worst-case number of comparisons "
                    f"needed to sort `n = {n}` distinct elements? Give an exact integer.")
            sol = (f"There are `{n}! = {f}` permutations (decision-tree leaves), so height `h` must satisfy `2^h >= {f}`.\n"
                   f"Since `2^{val - 1} = {1 << (val - 1)} < {f} <= {1 << val} = 2^{val}`, the bound is `{val}` comparisons.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="bit_length and iterative doubling")
        if variant == 1:
            n = rng.choice([4, 5, 6])
            f = math.factorial(n)
            val = (f - 1).bit_length()
            chk = _ceil_log2_doubling(f)
            mistakes = [
                (val - 1, "took floor(log2(n!)) instead of ceil(log2(n!))"),
                (n * (n - 1) // 2, "used quadratic worst-case n(n-1)/2 of simple sorts instead of decision-tree bound"),
                (n * (n.bit_length() - 1), "approximated with n * floor(log2(n)) instead of ceil(log2(n!))"),
            ]
            stem = (f"By the binary decision-tree lower bound, what is the minimum number of comparisons required "
                    f"in the worst case by any comparison-based sort on `n = {n}` distinct elements?")
            sol = (f"A binary decision tree of height `h` has at most `2^h` leaves and needs at least `{n}! = {f}` leaves.\n"
                   f"The smallest `h` with `2^h >= {f}` is `ceil(log2({f})) = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="bit_length and iterative doubling")
        # variant == 2: minimum n! leaves vs height
        n = rng.choice([4, 5, 6])
        f = math.factorial(n)
        h = (f - 1).bit_length()
        val = (1 << h) - f  # unused leaves in a complete tree of height h
        chk = (1 << _ceil_log2_doubling(f)) - f
        stem = (f"A comparison-based sort of `n = {n}` distinct elements achieves the information-theoretic minimum "
                f"worst-case height `h = ceil(log2({n}!))`. How many leaf slots out of `2^h` remain unused "
                f"(i.e., `2^h - {n}!`)? Give an exact integer.")
        sol = (f"`{n}! = {f}`, so the minimum height is `h = {h}` with `2^{h} = {1 << h}` potential leaves.\n"
               f"Thus `{1 << h} - {f} = {val}` slots remain unused.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="bit_length and iterative doubling")

    if level == 1:
        if variant == 0:
            n = rng.choice([7, 8, 9])
            f = math.factorial(n)
            val = (f - 1).bit_length()
            chk = _ceil_log2_doubling(f)
            stem = (f"Compute the decision-tree lower bound `ceil(log2({n}!))` on worst-case comparisons for sorting "
                    f"`n = {n}` distinct elements. Give an exact integer.")
            sol = (f"`{n}! = {f}`, which lies strictly between `2^{val - 1} = {1 << (val - 1)}` and `2^{val} = {1 << val}`.\n"
                   f"Hence `ceil(log2({n}!)) = {val}` comparisons.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="bit_length and iterative doubling")
        if variant == 1:
            # Constrained: k elements already in known sorted order!
            n = rng.choice([6, 7, 8])
            k = rng.choice([3, 4])
            leaves = math.factorial(n) // math.factorial(k)
            val = (leaves - 1).bit_length()
            # Independent check: product (k+1)*...*n
            prod = 1
            for x in range(k + 1, n + 1):
                prod *= x
            chk = _ceil_log2_doubling(prod)
            mistakes = [
                ((math.factorial(n) - 1).bit_length(), "used n! leaves without dividing by k! for the pre-sorted subset"),
                (val - 1, "took floor(log2(n!/k!)) instead of ceil"),
                ((math.factorial(n - k) - 1).bit_length(), "counted (n - k)! instead of n! / k!"),
            ]
            order_str = " < ".join(f"a_{j}" for j in range(1, k + 1))
            stem = (f"We want to sort `n = {n}` distinct elements, where `{k}` specific elements are already known to be "
                    f"in sorted relative order (`{order_str}`). What is the decision-tree lower bound "
                    f"on worst-case comparisons?")
            sol = (f"Fixing the relative order of `{k}` elements leaves `{n}! / {k}! = {leaves}` valid permutations.\n"
                   f"Thus the lower bound is `ceil(log2({leaves})) = {val}` comparisons.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="factorial-quotient bit_length and iterative doubling")
        # variant == 2: merging two sorted arrays of sizes a and b
        a, b = rng.choice([(4, 4), (4, 5), (5, 5), (5, 6)])
        leaves = math.comb(a + b, a)
        val = (leaves - 1).bit_length()
        chk = _ceil_log2_doubling(math.factorial(a + b) // (math.factorial(a) * math.factorial(b)))
        stem = (f"Two sorted arrays of sizes `{a}` and `{b}` (with `{a + b}` distinct elements in total) are to be merged "
                f"using comparisons only. What is the decision-tree lower bound `ceil(log2(C({a + b}, {a})))` on worst-case "
                f"comparisons? Give an exact integer.")
        sol = (f"There are `C({a + b}, {a}) = {leaves}` valid interleaved orderings.\n"
               f"Since `2^{val - 1} = {1 << (val - 1)} < {leaves} <= {1 << val} = 2^{val}`, the lower bound is `{val}` comparisons.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="comb bit_length and factorial doubling")

    # level == 2 (hard)
    if variant == 0:
        n = rng.choice([10, 11, 12])
        f = math.factorial(n)
        val = (f - 1).bit_length()
        chk = _ceil_log2_doubling(f)
        stem = (f"Compute the exact decision-tree lower bound `ceil(log2({n}!))` for sorting `n = {n}` distinct elements. "
                f"Give an exact integer.")
        sol = (f"`{n}! = {f}`.\n"
               f"Comparing with powers of two (`2^{val - 1} = {1 << (val - 1)} < {f} <= {1 << val} = 2^{val}`) gives `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="bit_length and iterative doubling")
    if variant == 1:
        # Three disjoint already-sorted runs of sizes a, b, c
        a, b, c = rng.choice([(3, 3, 2), (3, 3, 3), (4, 3, 2), (4, 3, 3)])
        n = a + b + c
        leaves = math.factorial(n) // (math.factorial(a) * math.factorial(b) * math.factorial(c))
        val = (leaves - 1).bit_length()
        chk = _ceil_log2_doubling(math.comb(n, a) * math.comb(n - a, b))
        mistakes = [
            ((math.factorial(n) - 1).bit_length(), "used n! without dividing by a!b!c! for the three sorted runs"),
            (val - 1, "took floor(log2) instead of ceil(log2)"),
            ((math.comb(n, a) - 1).bit_length(), "only divided out one sorted run instead of all three"),
        ]
        stem = (f"An input of `{n}` distinct elements consists of three disjoint blocks of sizes `{a}`, `{b}`, and `{c}`, "
                f"each already sorted in increasing order. What is the decision-tree lower bound on the worst-case "
                f"number of comparisons to sort all `{n}` elements?")
        sol = (f"The number of consistent total orders is `{n}! / ({a}! * {b}! * {c}!) = {leaves}`.\n"
               f"Hence the lower bound is `ceil(log2({leaves})) = {val}` comparisons.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="multinomial bit_length and comb doubling")
    # variant == 2: maximum n sortable in at most H comparisons
    H = rng.choice([10, 13, 16, 19])
    # Find largest n with ceil(log2(n!)) <= H (i.e. n! <= 2^H)
    n = 1
    while math.factorial(n + 1) <= (1 << H):
        n += 1
    val = n
    # Independent check via bit_length
    chk = max(k for k in range(1, 15) if (math.factorial(k) - 1).bit_length() <= H)
    stem = (f"What is the largest number of distinct elements `n` for which a comparison-based sort can guarantee "
            f"sorting in at most `{H}` comparisons in the worst case (i.e., `n! <= 2^{H}`)? Give an exact integer.")
    sol = (f"We need `n! <= 2^{H} = {1 << H}`. Here `{n}! = {math.factorial(n)} <= {1 << H}`, while `{n + 1}! = {math.factorial(n + 1)} > {1 << H}`.\n"
           f"Thus the largest such `n` is `{val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="factorial threshold and bit_length search")


# ---------- Skill 10: connectives_truth_tables ----------

class _BoolParser:
    """Independent recursive-descent parser for LaTeX propositional formulas."""

    _TOK_RE = re.compile(r"\s*(\\leftrightarrow|\\to|\\land|\\lor|\\oplus|\\neg|[a-zA-Z]+|[()])")

    def __init__(self, expr):
        self.tokens = self._TOK_RE.findall(expr)
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def eat(self, exp=None):
        t = self.peek()
        if exp is not None and t != exp:
            raise ValueError(f"expected {exp}, got {t}")
        self.pos += 1
        return t

    def eval(self, env):
        self.pos = 0
        res = self.p_iff(env)
        if self.pos != len(self.tokens):
            raise ValueError(f"trailing tokens: {self.tokens[self.pos:]}")
        return res

    def p_iff(self, env):
        v = self.p_imp(env)
        while self.peek() == r"\leftrightarrow":
            self.eat()
            r = self.p_imp(env)
            v = (v == r)
        return v

    def p_imp(self, env):
        v = self.p_or(env)
        if self.peek() == r"\to":
            self.eat()
            r = self.p_imp(env)  # right-associative
            return (not v) or r
        return v

    def p_or(self, env):
        v = self.p_xor(env)
        while self.peek() == r"\lor":
            self.eat()
            rhs = self.p_xor(env)
            v = v or rhs
        return v

    def p_xor(self, env):
        v = self.p_and(env)
        while self.peek() == r"\oplus":
            self.eat()
            rhs = self.p_and(env)
            v = (v != rhs)
        return v

    def p_and(self, env):
        v = self.p_not(env)
        while self.peek() == r"\land":
            self.eat()
            rhs = self.p_not(env)
            v = v and rhs
        return v

    def p_not(self, env):
        if self.peek() == r"\neg":
            self.eat()
            return not self.p_not(env)
        if self.peek() == "(":
            self.eat("(")
            v = self.p_iff(env)
            self.eat(")")
            return v
        var = self.eat()
        return env[var]


def _count_truth_rows(vars_, fn, latex_expr):
    rows = 0
    parsed = _BoolParser(latex_expr)
    chk_rows = 0
    for vals in itertools.product((False, True), repeat=len(vars_)):
        env = dict(zip(vars_, vals))
        if fn(*vals):
            rows += 1
        if parsed.eval(env):
            chk_rows += 1
    return rows, chk_rows


def t_connectives_truth_tables(level, variant, rng):
    if level == 0:
        if variant == 0:
            # 2-var formulas (4 rows)
            bank = [
                (r"(p \to q) \land (\neg p \lor q)", lambda p, q: ((not p) or q) and ((not p) or q)),
                (r"(p \lor q) \land \neg (p \land q)", lambda p, q: (p or q) and not (p and q)),
                (r"(p \to q) \lor (q \to p)", lambda p, q: ((not p) or q) or ((not q) or p)),
                (r"(\neg p \to q) \land (p \to \neg q)", lambda p, q: (p or q) and ((not p) or (not q))),
                (r"(p \leftrightarrow q) \land (p \lor \neg q)", lambda p, q: (p == q) and (p or (not q))),
            ]
            expr, fn = rng.choice(bank)
            val, chk = _count_truth_rows(("p", "q"), fn, expr)
            stem = (f"Consider the 4-row truth table over propositions `p, q` for the formula `${expr}$`.\n"
                    f"In how many of the 4 rows is the formula true? Give an exact integer.")
            sol = (f"Evaluating `${expr}$` across `(p, q)` in `{{F, T}}^2` gives true on `{val}` of the 4 rows.")
            sol += f"\nHence the true-row count is `{val}`."
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="truth-table lambda and recursive-descent boolean parser")
        if variant == 1:
            # Tautology vs Contingency vs Contradiction (MCQ with 4 distinct classifications)
            bank = [
                (r"(p \to q) \leftrightarrow (\neg q \to \neg p)", lambda p, q: ((not p) or q) == (q or (not p))),
                (r"(p \land (p \to q)) \to q", lambda p, q: (not (p and ((not p) or q))) or q),
                (r"(p \to q) \land (q \to p)", lambda p, q: ((not p) or q) and ((not q) or p)),
                (r"(p \lor q) \land (\neg p \land \neg q)", lambda p, q: (p or q) and ((not p) and (not q))),
                (r"(p \to q) \land \neg q", lambda p, q: ((not p) or q) and (not q)),
            ]
            expr, fn = rng.choice(bank)
            rows, chk_rows = _count_truth_rows(("p", "q"), fn, expr)
            label = lambda r: ("Tautology (true in 4 of 4 rows)" if r == 4 else
                               "Contradiction (true in 0 of 4 rows)" if r == 0 else
                               f"Contingency (true in {r} of 4 rows)")
            val = label(rows)
            chk = label(chk_rows)
            pool = [
                ("Tautology (true in 4 of 4 rows)", "claimed it holds in all 4 rows"),
                ("Contradiction (true in 0 of 4 rows)", "claimed it is false in all 4 rows"),
                ("Contingency (true in 2 of 4 rows)", "counted 2 true rows instead of the actual count"),
                ("Contingency (true in 1 of 4 rows)", "counted only 1 true row"),
                ("Contingency (true in 3 of 4 rows)", "counted 3 true rows"),
            ]
            mistakes = [(opt, reason) for opt, reason in pool if opt != val][:3]
            stem = f"Classify the propositional formula `${expr}$` over `(p, q)` (4 truth-table rows):"
            sol = (f"Checking all 4 assignments `(p, q)` shows `${expr}$` is true in `{rows}` of 4 rows.\n"
                   f"Therefore it is a `{val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="truth-table lambda and recursive-descent boolean parser", force_mcq=True)
        # variant == 2: 3-var basic (8 rows)
        bank3 = [
            (r"(p \to q) \land (q \to r)", lambda p, q, r: ((not p) or q) and ((not q) or r)),
            (r"(p \lor q) \to r", lambda p, q, r: (not (p or q)) or r),
            (r"(p \land q) \leftrightarrow r", lambda p, q, r: (p and q) == r),
            (r"(p \oplus q) \lor r", lambda p, q, r: (p != q) or r),
        ]
        expr, fn = rng.choice(bank3)
        val, chk = _count_truth_rows(("p", "q", "r"), fn, expr)
        stem = (f"Consider the 8-row truth table over propositions `p, q, r` for `${expr}$`.\n"
                f"In how many of the 8 rows is the formula true? Give an exact integer.")
        sol = (f"Evaluating `${expr}$` on all `2^3 = 8` assignments to `(p, q, r)` gives `{val}` true rows.\n"
               f"Thus the count is `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="8-row enumeration and recursive-descent boolean parser")

    if level == 1:
        if variant == 0:
            bank3 = [
                (r"((p \to q) \land (q \to r)) \to (p \to r)",
                 lambda p, q, r: (not (((not p) or q) and ((not q) or r))) or ((not p) or r)),
                (r"(p \to (q \lor r)) \land \neg (p \land q)",
                 lambda p, q, r: ((not p) or (q or r)) and not (p and q)),
                (r"(p \oplus q) \leftrightarrow (q \oplus r)",
                 lambda p, q, r: (p != q) == (q != r)),
                (r"((p \lor q) \land \neg r) \to (p \land q)",
                 lambda p, q, r: (not ((p or q) and (not r))) or (p and q)),
            ]
            expr, fn = rng.choice(bank3)
            val, chk = _count_truth_rows(("p", "q", "r"), fn, expr)
            stem = (f"In an 8-row truth table over `(p, q, r)`, how many rows make `${expr}$` true? "
                    f"Give an exact integer.")
            sol = (f"Testing each of the 8 truth assignments for `(p, q, r)` evaluates `${expr}$` to true in `{val}` rows.\n"
                   f"So the answer is `{val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="8-row enumeration and recursive-descent boolean parser")
        if variant == 1:
            # Tautology vs non-tautology trap on 3 vars!
            bank_t = [
                (r"((p \to q) \land (q \to r)) \to (p \to r)",
                 lambda p, q, r: (not (((not p) or q) and ((not q) or r))) or ((not p) or r)),
                (r"(p \to (q \to r)) \leftrightarrow ((p \land q) \to r)",
                 lambda p, q, r: ((not p) or ((not q) or r)) == ((not (p and q)) or r)),
                (r"(p \to (q \land r)) \to ((p \to q) \land (p \to r))",
                 lambda p, q, r: (not ((not p) or (q and r))) or (((not p) or q) and ((not p) or r))),
                (r"((p \to q) \to p) \to p",
                 lambda p, q, r: (not ((not ((not p) or q)) or p)) or p),
                (r"((p \lor q) \land (\neg p \lor r)) \to (q \lor r)",
                 lambda p, q, r: (not ((p or q) and ((not p) or r))) or (q or r)),
                (r"(p \to q) \to (q \to r)",
                 lambda p, q, r: (not ((not p) or q)) or ((not q) or r)),
                (r"((p \land q) \to r) \to ((p \to r) \land (q \to r))",
                 lambda p, q, r: (not ((not (p and q)) or r)) or (((not p) or r) and ((not q) or r))),
            ]
            expr, fn = rng.choice(bank_t)
            rows, chk_rows = _count_truth_rows(("p", "q", "r"), fn, expr)
            lbl = lambda r: "Tautology (8 of 8 rows)" if r == 8 else f"Not a tautology ({r} of 8 rows)"
            val, chk = lbl(rows), lbl(chk_rows)
            pool = [
                ("Tautology (8 of 8 rows)", "misread the implication as holding in all 8 rows"),
                ("Not a tautology (7 of 8 rows)", "found a spurious single counterexample"),
                ("Not a tautology (6 of 8 rows)", "counted 6 true rows instead of the actual truth-table count"),
                ("Not a tautology (5 of 8 rows)", "counted 5 true rows instead of the actual truth-table count"),
                ("Not a tautology (4 of 8 rows)", "confused the count with 4 true rows"),
            ]
            mistakes = [(o, r) for o, r in pool if o != val][:3]
            stem = f"For propositions `p, q, r` (8 truth-table rows), classify `${expr}$`:"
            sol = (f"Evaluating `${expr}$` across all 8 `(p, q, r)` combinations yields `{rows}` true rows.\n"
                   f"Hence `{val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="8-row enumeration and recursive-descent boolean parser", force_mcq=True)
        # variant == 2: equivalence check via XOR row count (0 if equivalent) or biconditional count
        bank_eq = [
            (r"((p \to q) \to r) \leftrightarrow (p \to (q \to r))",
             lambda p, q, r: ((not ((not p) or q)) or r) == ((not p) or ((not q) or r))),
            (r"((p \oplus q) \oplus r) \leftrightarrow (p \oplus (q \oplus r))",
             lambda p, q, r: ((p != q) != r) == (p != (q != r))),
            (r"(\neg(p \land q) \lor r) \leftrightarrow ((p \land q) \to r)",
             lambda p, q, r: ((not (p and q)) or r) == ((not (p and q)) or r)),
        ]
        expr, fn = rng.choice(bank_eq)
        val, chk = _count_truth_rows(("p", "q", "r"), fn, expr)
        stem = (f"In an 8-row truth table over `(p, q, r)`, how many rows satisfy `${expr}$`? "
                f"Give an exact integer.")
        sol = (f"Evaluating both sides of `\\leftrightarrow` on all 8 assignments shows they agree on `{val}` rows.\n"
               f"Thus `{val}` rows make the formula true.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="8-row enumeration and recursive-descent boolean parser")

    # level == 2 (hard): 4-variable (16 rows) or 3-var nested Horn/CNF
    if variant == 0:
        bank4 = [
            (r"(p \to q) \land (q \to r) \land (r \to s)",
             lambda p, q, r, s: ((not p) or q) and ((not q) or r) and ((not r) or s)),
            (r"(p \oplus q) \land (r \oplus s)",
             lambda p, q, r, s: (p != q) and (r != s)),
            (r"((p \lor q) \to r) \land (r \to s)",
             lambda p, q, r, s: ((not (p or q)) or r) and ((not r) or s)),
            (r"(p \leftrightarrow q) \lor (r \leftrightarrow s)",
             lambda p, q, r, s: (p == q) or (r == s)),
        ]
        expr, fn = rng.choice(bank4)
        val, chk = _count_truth_rows(("p", "q", "r", "s"), fn, expr)
        stem = (f"Consider the 16-row truth table over `(p, q, r, s)` for `${expr}$`.\n"
                f"In how many of the 16 rows is the formula true? Give an exact integer.")
        sol = (f"Counting satisfying assignments among all `2^4 = 16` combinations of `(p, q, r, s)` yields `{val}`.\n"
               f"Thus `{val}` rows evaluate to true.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="16-row enumeration and recursive-descent boolean parser")
    if variant == 1:
        bank4_m = [
            (r"((p \to q) \land (r \to s) \land (p \lor r)) \to (q \lor s)",
             lambda p, q, r, s: (not (((not p) or q) and ((not r) or s) and (p or r))) or (q or s)),
            (r"((p \to q) \land (r \to s) \land (q \lor s)) \to (p \lor r)",
             lambda p, q, r, s: (not (((not p) or q) and ((not r) or s) and (q or s))) or (p or r)),
            (r"(p \oplus q \oplus r \oplus s) \leftrightarrow ((p \leftrightarrow q) \leftrightarrow (r \leftrightarrow s))",
             lambda p, q, r, s: (((p != q) != r) != s) == ((p == q) == (r == s))),
        ]
        expr, fn = rng.choice(bank4_m)
        rows, chk_rows = _count_truth_rows(("p", "q", "r", "s"), fn, expr)
        lbl = lambda r: "Tautology (16 of 16 rows)" if r == 16 else f"Not a tautology ({r} of 16 rows)"
        val, chk = lbl(rows), lbl(chk_rows)
        pool = [
            ("Tautology (16 of 16 rows)", "assumed the constructive-dilemma / parity equivalence holds in all 16 rows"),
            ("Not a tautology (15 of 16 rows)", "counted 15 true rows"),
            ("Not a tautology (13 of 16 rows)", "counted 13 true rows"),
            ("Not a tautology (12 of 16 rows)", "counted 12 true rows"),
            ("Not a tautology (8 of 16 rows)", "counted 8 true rows"),
        ]
        mistakes = [(o, r) for o, r in pool if o != val][:3]
        stem = f"Over 4 variables `(p, q, r, s)` (16 rows), classify `${expr}$`:"
        sol = (f"Checking all 16 truth assignments shows `${expr}$` is true in `{rows}` rows.\n"
               f"Hence `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="16-row enumeration and recursive-descent boolean parser", force_mcq=True)
    # variant == 2: exact count for implication-chain + XOR on 4 vars
    bank4_h = [
        (r"((p \to q) \land (q \to r)) \oplus (r \to s)",
         lambda p, q, r, s: (((not p) or q) and ((not q) or r)) != ((not r) or s)),
        (r"(p \land q \to r) \land (r \land s \to p)",
         lambda p, q, r, s: ((not (p and q)) or r) and ((not (r and s)) or p)),
        (r"((p \lor q) \leftrightarrow (r \land s)) \land (p \to s)",
         lambda p, q, r, s: ((p or q) == (r and s)) and ((not p) or s)),
    ]
    expr, fn = rng.choice(bank4_h)
    val, chk = _count_truth_rows(("p", "q", "r", "s"), fn, expr)
    stem = (f"How many of the 16 rows of `(p, q, r, s)` make `${expr}$` true? Give an exact integer.")
    sol = (f"Evaluating `${expr}$` across all 16 assignments `(p, q, r, s)` produces `{val}` true rows.\n"
           f"So the answer is `{val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="16-row enumeration and recursive-descent boolean parser")


# ---------- Skill 11: cyclic_groups ----------

def _euler_phi_factor(n):
    res = n
    x = n
    p = 2
    while p * p <= x:
        if x % p == 0:
            while x % p == 0:
                x //= p
            res -= res // p
        p += 1
    if x > 1:
        res -= res // x
    return res


def _order_zn_sim(a, n):
    if a % n == 0:
        return 1
    k = 1
    cur = a % n
    while cur != 0:
        cur = (cur + a) % n
        k += 1
    return k


def t_cyclic_groups(level, variant, rng):
    if level == 0:
        if variant == 0:
            n = rng.choice([12, 15, 18, 20, 24])
            a = rng.randint(2, n - 2)
            val = n // math.gcd(a, n)
            chk = _order_zn_sim(a, n)
            stem = (f"In the additive cyclic group `(Z_{{{n}}}, +_{{{n}}})`, what is the order of element `{a}`? "
                    f"Give an exact integer.")
            sol = (f"The order of `a` in `(Z_n, +_n)` is `n / gcd(a, n)`.\n"
                   f"Here `gcd({a}, {n}) = {math.gcd(a, n)}`, so the order is `{n} / {math.gcd(a, n)} = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="n/gcd formula and additive simulation")
        if variant == 1:
            n = rng.choice([12, 14, 15, 18, 20, 21])
            val = _euler_phi_factor(n)
            chk = sum(1 for x in range(n) if _order_zn_sim(x, n) == n)
            mistakes = [
                (n - 1, "counted all nonzero elements instead of elements coprime to n"),
                (n // 2, "approximated generators as n/2"),
                (val + 1, "included identity 0 or miscounted Euler's totient"),
            ]
            stem = f"How many generators does the additive cyclic group `(Z_{{{n}}}, +_{{{n}}})` have?"
            sol = (f"An element `a` generates `Z_{n}` iff `gcd(a, {n}) = 1`, so the count is Euler's totient `phi({n})`.\n"
                   f"Evaluating `phi({n})` gives `{val}` generators.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="Euler phi factorization and brute-force generator count")
        # variant == 2: order of a in Z_n + number of generators of Z_n
        n = rng.choice([16, 18, 24, 28, 30])
        a = rng.randint(3, n - 2)
        ord_a = n // math.gcd(a, n)
        gens = _euler_phi_factor(n)
        val = ord_a + gens
        chk = _order_zn_sim(a, n) + sum(1 for x in range(n) if math.gcd(x, n) == 1)
        stem = (f"In `(Z_{{{n}}}, +_{{{n}}})`, let `m` be the order of element `{a}` and `g` be the total number of "
                f"generators of `Z_{{{n}}}`. Compute `m + g`. Give an exact integer.")
        sol = (f"`m = {n} / gcd({a}, {n}) = {ord_a}`, and `g = phi({n}) = {gens}`.\n"
               f"Thus `m + g = {ord_a} + {gens} = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="gcd + phi formulas and brute-force Z_n scan")

    if level == 1:
        if variant == 0:
            # Number of elements of exact order d in Z_n (d | n)
            n, d = rng.choice([(24, 6), (24, 8), (30, 10), (36, 12), (40, 8), (45, 15)])
            val = _euler_phi_factor(d)
            chk = sum(1 for x in range(n) if _order_zn_sim(x, n) == d)
            stem = (f"How many elements of exact order `{d}` exist in the additive cyclic group `(Z_{{{n}}}, +_{{{n}}})`? "
                    f"Give an exact integer.")
            sol = (f"A cyclic group of order `n` has a unique subgroup of order `d` for `d | n`, which has `phi(d)` generators.\n"
                   f"Since `{d} | {n}`, there are `phi({d}) = {val}` elements of order `{d}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="phi(d) theorem and brute-force order scan")
        if variant == 1:
            # Generators of subgroup <a > in Z_n
            n, a = rng.choice([(24, 4), (30, 5), (36, 6), (42, 6), (48, 8)])
            sub_ord = n // math.gcd(a, n)
            val = _euler_phi_factor(sub_ord)
            # Independent: generate <a>, count elements in <a> with order == sub_ord
            sub = {(k * a) % n for k in range(n)}
            chk = sum(1 for x in sub if _order_zn_sim(x, n) == sub_ord)
            mistakes = [
                (sub_ord, "gave the subgroup size instead of the number of generators of that subgroup"),
                (_euler_phi_factor(n), "gave phi(n) for the whole group instead of phi(|<a>|)"),
                (max(1, val - 1), "excluded a itself or off by one in phi"),
            ]
            stem = (f"Consider the subgroup `H = <{a}>` generated by `{a}` in `(Z_{{{n}}}, +_{{{n}}})`. "
                    f"How many elements of `H` are generators of `H`?")
            sol = (f"`|{a}| = {n} / gcd({a}, {n}) = {sub_ord}`, so `H` is cyclic of order `{sub_ord}`.\n"
                   f"Therefore `H` has `phi({sub_ord}) = {val}` generators.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="phi(order) and subgroup enumeration")
        # variant == 2: number of generators of Z_n for larger composite n
        n = rng.choice([60, 72, 84, 90, 100, 120])
        val = _euler_phi_factor(n)
        chk = sum(1 for x in range(n) if math.gcd(x, n) == 1)
        stem = (f"How many generators does the cyclic group `(Z_{{{n}}}, +_{{{n}}})` have? "
                f"Give an exact integer.")
        sol = (f"The generators of `Z_{n}` are the integers in `0..{n - 1}` coprime to `{n}`, counted by `phi({n})`.\n"
               f"Factoring `{n}` and applying Euler's product formula yields `phi({n}) = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="Euler phi product and gcd scan")

    # level == 2 (hard)
    if variant == 0:
        # Elements in Z_n of order >= threshold (or sum of counts for two orders d1, d2)
        n, d1, d2 = rng.choice([(60, 12, 15), (72, 12, 18), (84, 14, 21), (90, 15, 18), (120, 20, 24)])
        val = _euler_phi_factor(d1) + _euler_phi_factor(d2)
        chk = sum(1 for x in range(n) if _order_zn_sim(x, n) in (d1, d2))
        stem = (f"In `(Z_{{{n}}}, +_{{{n}}})`, how many elements have order equal to either `{d1}` or `{d2}`? "
                f"Give an exact integer.")
        sol = (f"In `Z_{n}`, there are `phi({d1}) = {_euler_phi_factor(d1)}` elements of order `{d1}` and "
               f"`phi({d2}) = {_euler_phi_factor(d2)}` elements of order `{d2}`.\n"
               f"Since these sets are disjoint, the total is `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="phi sum and full Z_n order scan")
    if variant == 1:
        # Order of (a, b) in Z_m x Z_n where gcd(m, n) = 1 (cyclic Z_{mn})
        m, n = rng.choice([(4, 9), (5, 8), (7, 6), (8, 9), (5, 12)])
        a = rng.randint(1, m - 1)
        b = rng.randint(1, n - 1)
        om = m // math.gcd(a, m)
        on = n // math.gcd(b, n)
        val = math.lcm(om, on)
        # Direct simulation in Z_m x Z_n
        k = 1
        ca, cb = a % m, b % n
        while (ca, cb) != (0, 0):
            ca = (ca + a) % m
            cb = (cb + b) % n
            k += 1
        chk = k
        mistakes = [
            (om * on, "multiplied component orders instead of taking lcm (unless coprime)"),
            (math.gcd(om, on), "took gcd of component orders instead of lcm"),
            (m * n // math.gcd(a * b, m * n), "used wrong single-modulus gcd formula"),
        ]
        if len({val, om * on, math.gcd(om, on), om + on}) < 4:
            # Ensure 3 distinct distractors
            mistakes = [
                (om * on if om * on != val else val + 2, "multiplied component orders instead of taking lcm"),
                (math.gcd(om, on), "took gcd of component orders instead of lcm"),
                (om + on, "added component orders instead of taking lcm"),
            ]
        stem = (f"Since `gcd({m}, {n}) = 1`, the direct product `(Z_{{{m}}} x Z_{{{n}}}, +)` is a cyclic group. "
                f"What is the order of the element `({a}, {b})` in `Z_{{{m}}} x Z_{{{n}}}`?")
        sol = (f"In `Z_{m}`, `ord({a}) = {m}/gcd({a}, {m}) = {om}`; in `Z_{n}`, `ord({b}) = {n}/gcd({b}, {n}) = {on}`.\n"
               f"The order of `({a}, {b})` is `lcm({om}, {on}) = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="lcm of component orders and pair simulation")
    # variant == 2: number of subgroups + generators of Z_n
    n = rng.choice([36, 48, 60, 72])
    divs = [d for d in range(1, n + 1) if n % d == 0]
    val = len(divs) + _euler_phi_factor(n)
    chk = len(divs) + sum(1 for x in range(n) if _order_zn_sim(x, n) == n)
    stem = (f"For the additive cyclic group `(Z_{{{n}}}, +_{{{n}}})`, let `s` be the total number of distinct "
            f"subgroups of `Z_{{{n}}}` and `g` be the number of generators of `Z_{{{n}}}`. "
            f"Compute `s + g`. Give an exact integer.")
    sol = (f"A cyclic group of order `{n}` has exactly one subgroup per positive divisor of `{n}`, so `s = {len(divs)}`.\n"
           f"The number of generators is `g = phi({n}) = {_euler_phi_factor(n)}`, giving `s + g = {val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="divisor count + phi and brute-force scan")


# ---------- Skill 12: deque ----------

def _gen_deque_ops(n_ops, rng):
    """Generate n_ops valid deque operations ensuring non-empty pops and >= 3 final elements."""
    dq = deque()
    ops = []
    for i in range(n_ops):
        need_len = 3 - (n_ops - 1 - i)
        can_pop = len(dq) > max(1, need_len)
        if can_pop and rng.random() < 0.35:
            op = rng.choice(["pop_front", "pop_back"])
            ops.append((op, None))
            if op == "pop_front":
                dq.popleft()
            else:
                dq.pop()
        else:
            op = rng.choice(["push_front", "push_back"])
            v = rng.randint(1, 25)
            ops.append((op, v))
            if op == "push_front":
                dq.appendleft(v)
            else:
                dq.append(v)
    return ops, list(dq)


def _sim_deque_list(ops):
    arr = []
    for op, v in ops:
        if op == "push_front":
            arr.insert(0, v)
        elif op == "push_back":
            arr.append(v)
        elif op == "pop_front":
            arr.pop(0)
        elif op == "pop_back":
            arr.pop()
    return arr


def _fmt_ops(ops):
    return ", ".join(f"`{op}({v})`" if v is not None else f"`{op}()`" for op, v in ops)


def t_deque(level, variant, rng):
    n_ops = 5 if level == 0 else (7 if level == 1 else 9)
    ops, dq = _gen_deque_ops(n_ops, rng)
    chk_dq = _sim_deque_list(ops)
    assert dq == chk_dq

    if variant == 1:
        # MCQ: exact contents from front to back
        val = str(dq)
        chk = str(chk_dq)
        # Generate realistic mistake traces
        # Mistake 1: swap push_front and push_back (reversed deque)
        rev = str(list(reversed(dq)))
        # Mistake 2: treat pop_front as pop_back (or vice versa)
        swapped_pops = []
        for op, v in ops:
            if op == "pop_front":
                swapped_pops.append(("pop_back", None))
            elif op == "pop_back":
                swapped_pops.append(("pop_front", None))
            else:
                swapped_pops.append((op, v))
        m_pop = str(_sim_deque_list(swapped_pops))
        # Mistake 3: stack-only push_front as push_back
        all_back = [(("push_back", v) if op == "push_front" else (op, v)) for op, v in ops]
        m_stack = str(_sim_deque_list(all_back))
        cand_mistakes = [
            (rev, "reversed front and back ends"),
            (m_pop, "confused pop_front with pop_back"),
            (m_stack, "treated push_front as push_back"),
            (str(dq[1:] + [dq[0]]) if len(dq) >= 2 else str(dq + [0]), "rotated front element to back"),
            (str(dq[:-1]), "applied an extra pop_back"),
        ]
        mistakes = []
        seen = {val}
        for mv, mr in cand_mistakes:
            if mv not in seen:
                seen.add(mv)
                mistakes.append((mv, mr))
            if len(mistakes) == 3:
                break
        stem = (f"Start with an empty double-ended queue (deque), ordered `[front, ..., back]`. "
                f"Execute in order: {_fmt_ops(ops)}.\nWhat are the final contents of the deque?")
        sol = (f"Applying each `push_front`/`push_back`/`pop_front`/`pop_back` step by step leaves `{val}`.\n"
               f"Front is `{dq[0]}` and back is `{dq[-1]}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="collections.deque and list simulation", force_mcq=True)

    # Numeric variants (0 and 2)
    if variant == 0:
        # Sum of remaining elements + front - back? Or weighted position sum!
        val = sum((i + 1) * x for i, x in enumerate(dq))
        chk = sum((i + 1) * x for i, x in enumerate(chk_dq))
        stem = (f"Start with an empty double-ended queue (deque) ordered `[front, ..., back]` (1-indexed from front). "
                f"Execute in order: {_fmt_ops(ops)}.\n"
                f"If the final deque has elements `[d_1, d_2, ..., d_m]` from front to back, compute "
                f"`sum(i * d_i for i = 1..m)`. Give an exact integer.")
        sol = (f"Tracing the operations leaves `{dq}` from front to back.\n"
               f"The weighted sum `1*{dq[0]} + 2*{dq[1]} + ...` equals `{val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="collections.deque and list simulation")

    # variant == 2: front * 100 + back * 10 + len(dq) (or sum of popped elements + front + back)
    popped = []
    sim = []
    for op, v in ops:
        if op == "push_front":
            sim.insert(0, v)
        elif op == "push_back":
            sim.append(v)
        elif op == "pop_front":
            popped.append(sim.pop(0))
        elif op == "pop_back":
            popped.append(sim.pop())
    val = dq[0] + dq[-1] + sum(popped)
    chk = chk_dq[0] + chk_dq[-1] + sum(popped)
    stem = (f"Start with an empty double-ended queue (deque). Execute in order: {_fmt_ops(ops)}.\n"
            f"Let `f` be the final front element, `b` the final back element, and `P` the sum of all popped elements "
            f"(0 if no pops). Compute `f + b + P`. Give an exact integer.")
    sol = (f"After all operations, the deque is `{dq}` (`f = {dq[0]}`, `b = {dq[-1]}`), and popped values `{popped}` sum to `{sum(popped)}`.\n"
           f"Thus `f + b + P = {dq[0]} + {dq[-1]} + {sum(popped)} = {val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="collections.deque and list simulation")


# ---------- Skill 13: dma ----------

def t_dma(level, variant, rng):
    if level == 0:
        if variant == 0:
            # Cycle-stealing DMA: device rate R (MB/s, 1 MB = 10^6 B), W-byte word, bus cycle t ns
            # % = 100 * (R * 10^6 / W) * (t * 10^-9) = 0.1 * R * t / W
            r_mb, w, t_ns = rng.choice([(4, 4, 50), (8, 4, 50), (10, 4, 40), (5, 2, 50), (12, 4, 50), (6, 4, 50)])
            val = F(r_mb * 10**6, w) * F(t_ns, 10**9) * 100
            # Independent: 1-second integer ns check
            xfers_per_sec = (r_mb * 10**6) // w
            stolen_ns = xfers_per_sec * t_ns
            chk = F(stolen_ns * 100, 10**9)
            stem = (f"A peripheral transfers data at `{r_mb} MB/s` (`1 MB = 10^6 bytes`) using cycle-stealing DMA. "
                    f"Each DMA transfer moves a `{w}`-byte word over the memory bus in `{t_ns} ns`, stalling the CPU for `{t_ns} ns`. "
                    f"What percentage of CPU time is stolen by DMA? Give the exact percentage (to 2 decimal places if not an integer).")
            sol = (f"DMA performs `({r_mb} * 10^6) / {w} = {xfers_per_sec:,}` transfers per second.\n"
                   f"Stolen time per second is `{xfers_per_sec:,} * {t_ns} ns = {stolen_ns:,} ns`, which is `{fmt_num(val)}%` of 1 second.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                        checked_by="rate-ratio Fraction and 1-second ns simulation", tol=0.005)
        if variant == 1:
            r_mb, w, t_ns = rng.choice([(8, 4, 25), (10, 4, 50), (12, 4, 50), (16, 4, 25)])
            val = F(r_mb * 10**6, w) * F(t_ns, 10**9) * 100
            stolen_ns = ((r_mb * 10**6) // w) * t_ns
            chk = F(stolen_ns * 100, 10**9)
            mistakes = [
                (fmt_num(val * w), "forgot to divide device byte rate by word width W bytes"),
                (fmt_num(val / 10), "misconverted nanoseconds to seconds (factor of 10 error)"),
                (fmt_num(val * 2), "doubled the stall duration per DMA cycle"),
            ]
            stem = (f"A device sends data at `{r_mb} MB/s` (`1 MB = 10^6 bytes`) via cycle-stealing DMA. "
                    f"Each `{w}`-byte transfer holds the memory bus for `{t_ns} ns`, blocking the CPU. "
                    f"What percentage of CPU time is stolen by DMA?")
            sol = (f"Transfers per second = `({r_mb} * 10^6) / {w} = {(r_mb * 10**6) // w:,}`.\n"
                   f"Fraction of CPU time stolen = `{stolen_ns:,} ns / 10^9 ns = {fmt_num(val)}%`.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=mistakes,
                        checked_by="rate-ratio Fraction and 1-second ns simulation")
        # variant == 2: Burst-mode DMA buffer-and-burst cycle
        b_kb = rng.choice([4, 8, 16])
        r_dev, r_bus = rng.choice([(2, 18), (4, 36), (5, 45), (10, 40), (10, 90), (5, 20)])
        # T_fill = B / R_dev, T_burst = B / R_bus -> % = 100 * R_dev / (R_dev + R_bus)
        val = F(100 * r_dev, r_dev + r_bus)
        t_fill_ns = F(b_kb * 1000, r_dev) * 1000  # B / (R_dev MB/s) in ns
        t_burst_ns = F(b_kb * 1000, r_bus) * 1000
        chk = F(100) * t_burst_ns / (t_fill_ns + t_burst_ns)
        stem = (f"In burst-mode DMA, a controller buffers a `{b_kb} KB` (`{b_kb * 1000}`-byte) block from a device at "
                f"`{r_dev} MB/s` while the CPU runs normally, then transfers the block to memory in a single burst at "
                f"`{r_bus} MB/s` (`1 MB = 10^6 bytes`) during which the CPU is blocked. Over one buffer-and-burst cycle, "
                f"what percentage of time is the CPU blocked? Give the exact percentage (to 2 decimal places if not an integer).")
        sol = (f"Fill time is `T_fill = B / {r_dev}` and burst time is `T_burst = B / {r_bus}`.\n"
               f"Blocked share = `T_burst / (T_fill + T_burst) = {r_dev} / ({r_dev} + {r_bus}) * 100% = {fmt_num(val)}%`.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                    checked_by="rate-ratio and block-duration ns ratio", tol=0.005)

    if level == 1:
        if variant == 0:
            # Cycle-stealing given CPU clock (MHz) + cycles stolen per block/word
            clk_mhz = rng.choice([100, 200, 250])
            r_mb = rng.choice([10, 20, 25])
            w = 4
            stall_cycles = rng.choice([2, 3, 4])
            # t_clk = 1 / (clk_mhz * 10^6) s; xf/s = r_mb*10^6/w; stolen frac = xf * stall_cycles / (clk_mhz * 10^6)
            val = F(r_mb * stall_cycles * 100, w * clk_mhz)
            cycle_ns = F(1000, clk_mhz)
            xfers = (r_mb * 10**6) // w
            chk = F(xfers) * stall_cycles * cycle_ns / F(10**9) * 100
            stem = (f"A `{clk_mhz} MHz` CPU (`1 MHz = 10^6 cycles/s`) is attached to a device transferring at "
                    f"`{r_mb} MB/s` (`1 MB = 10^6 bytes`) via cycle-stealing DMA. Each `{w}`-byte transfer steals "
                    f"`{stall_cycles}` CPU clock cycles. What percentage of CPU time is stolen? "
                    f"Give the exact percentage (to 2 decimal places if not an integer).")
            sol = (f"Transfer rate is `{r_mb}*10^6 / {w} = {xfers:,}` transfers/s, stealing `{xfers * stall_cycles:,}` cycles/s.\n"
                   f"Dividing by `{clk_mhz}*10^6` cycles/s gives `{fmt_num(val)}%`.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                        checked_by="cycle-ratio and ns simulation", tol=0.005)
        if variant == 1:
            # Burst-mode DMA with bus word-width and memory cycle time
            b_kb = rng.choice([8, 16, 32])
            r_dev = rng.choice([2, 4, 5])  # MB/s
            w = 4
            t_mem = rng.choice([25, 50])  # ns per 4-byte word -> R_bus = 160 or 80 MB/s
            # Wait: make R_dev / (R_dev + R_bus) clean!
            # If w=4, t_mem=50 ns -> R_bus = 4 / 50e-9 = 80 MB/s. With r_dev = 20 -> 20/100 = 20%! With r_dev = 5 -> 5/85 (ugly).
            r_dev, t_mem = rng.choice([(20, 50), (20, 25), (40, 25), (10, 100)])
            # R_bus = 4e9 / t_mem bytes/s = 4000 / t_mem MB/s
            r_bus = 4000 // t_mem
            val = F(100 * r_dev, r_dev + r_bus)
            t_fill_ns = F(b_kb * 1000, r_dev) * 1000
            t_burst_ns = F(b_kb * 1000, w) * t_mem
            chk = F(100) * t_burst_ns / (t_fill_ns + t_burst_ns)
            mistakes = [
                (fmt_num(F(100 * r_dev, r_bus)), "divided T_burst by T_fill instead of (T_fill + T_burst)"),
                (fmt_num(F(100 * r_bus, r_dev + r_bus)), "computed CPU active percentage instead of blocked percentage"),
                (fmt_num(val / w), "forgot to divide block size by word width W when finding burst duration"),
            ]
            stem = (f"In burst-mode DMA, a `{b_kb} KB` (`{b_kb * 1000}`-byte) block is buffered from a device at "
                    f"`{r_dev} MB/s` (`1 MB = 10^6 bytes`) while the CPU runs freely, then written to memory in a burst "
                    f"of `{w}`-byte words taking `{t_mem} ns` per word (blocking the CPU). Over one buffer-and-burst cycle, "
                    f"what percentage of time is the CPU blocked?")
            sol = (f"The memory bus rate during burst is `{w} bytes / {t_mem} ns = {r_bus} MB/s`.\n"
                   f"Blocked share = `{r_dev} / ({r_dev} + {r_bus}) * 100% = {fmt_num(val)}%`.")
            return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=mistakes,
                        checked_by="effective bus-rate ratio and ns simulation")
        # variant == 2: difference between cycle-stealing and burst-mode blocked %? Or two-device cycle stealing
        r1, r2 = rng.choice([(4, 6), (8, 12), (5, 10), (6, 9)])
        w = 4
        t_ns = rng.choice([25, 40, 50])
        val = F((r1 + r2) * 10**6, w) * F(t_ns, 10**9) * 100
        xf1 = (r1 * 10**6) // w
        xf2 = (r2 * 10**6) // w
        chk = F((xf1 + xf2) * t_ns * 100, 10**9)
        stem = (f"Two peripherals share a memory bus via cycle-stealing DMA, transferring at `{r1} MB/s` and `{r2} MB/s` "
                f"(`1 MB = 10^6 bytes`). Each `{w}`-byte DMA transfer stalls the CPU for `{t_ns} ns` (assume transfers do not overlap). "
                f"What total percentage of CPU time is stolen? Give the exact percentage (to 2 decimal places if not an integer).")
        sol = (f"Combined transfer rate is `{r1 + r2} MB/s`, giving `{(xf1 + xf2):,}` `{w}`-byte transfers/s.\n"
               f"Total stolen time per second is `{(xf1 + xf2) * t_ns:,} ns`, or `{fmt_num(val)}%`.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                    checked_by="combined rate Fraction and ns simulation", tol=0.005)

    # level == 2 (hard): memory-access fraction vs CPU stall, or comparing cycle-stealing with burst/interrupt
    if variant == 0:
        # Cycle-stealing when CPU uses memory only f% of cycles!
        # Wait: standard model: if DMA steals k% of total bus cycles and CPU needs memory on m% of cycles,
        # OR classic GATE: CPU executes at 100% unless DMA steals a memory cycle (state clearly: "every CPU instruction cycle accesses memory" vs "DMA blocks the CPU on each transfer for t ns, plus overhead")
        # Better: Burst DMA with DMA setup/interrupt overhead!
        # Block B bytes, device rate R_dev, burst bus rate R_bus, plus fixed DMA init+interrupt time T_ovh during which CPU is blocked!
        b_kb = rng.choice([10, 20, 40])
        r_dev = rng.choice([5, 10])  # MB/s
        r_bus = rng.choice([40, 90]) if r_dev == 10 else rng.choice([20, 45])
        # T_fill = B / R_dev (in us), T_burst = B / R_bus (in us), T_ovh in us
        t_fill_us = (b_kb * 1000) // r_dev  # since 1 MB/s = 1 byte/us
        t_burst_us = F(b_kb * 1000, r_bus)
        # Pick t_ovh so total = t_fill + t_burst + t_ovh divides nicely!
        # For b_kb=10, r_dev=10 -> t_fill=1000 us; r_bus=40 -> t_burst=250 us; set t_ovh=750? No, realistic ovh=250 us -> total=1500, blocked=500/1500 (1/3).
        # Set t_ovh = 750? Better: b_kb=20, r_dev=10 -> t_fill=2000 us; r_bus=40 -> t_burst=500 us; t_ovh=1500? Wait: t_ovh=500 us -> blocked=1000/3000?
        # Let's pick r_dev=10, r_bus=40, b_kb=16 -> t_fill=1600, t_burst=400, t_ovh=500 -> total=2500, blocked=900 -> 900/2500 = 36%!
        b_kb, r_dev, r_bus, t_ovh = rng.choice([(16, 10, 40, 500), (20, 10, 50, 100), (8, 5, 20, 500), (12, 10, 40, 100)])
        t_fill = F(b_kb * 1000, r_dev)
        t_burst = F(b_kb * 1000, r_bus)
        val = F(100) * (t_burst + t_ovh) / (t_fill + t_burst + t_ovh)
        chk = F(100) * ((F(b_kb * 1000, r_bus) + t_ovh) * 1000) / ((F(b_kb * 1000, r_dev) + F(b_kb * 1000, r_bus) + t_ovh) * 1000)
        stem = (f"A burst-mode DMA controller buffers a `{b_kb * 1000}`-byte block from a `{r_dev} MB/s` peripheral "
                f"(`1 MB = 10^6 bytes`) while the CPU runs normally, then stalls the CPU for `{t_ovh} us` of setup/interrupt "
                f"handling plus the memory burst at `{r_bus} MB/s`. Over one complete cycle, what percentage of time is the CPU "
                f"blocked? Give the exact percentage (to 2 decimal places if not an integer).")
        sol = (f"`T_fill = {b_kb * 1000} / {r_dev} = {fmt_num(t_fill)} us`, `T_burst = {b_kb * 1000} / {r_bus} = {fmt_num(t_burst)} us`, "
               f"and `T_ovh = {t_ovh} us`.\n"
               f"Blocked share = `({fmt_num(t_burst)} + {t_ovh}) / ({fmt_num(t_fill)} + {fmt_num(t_burst)} + {t_ovh}) * 100% = {fmt_num(val)}%`.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                    checked_by="microsecond block sum and nanosecond ratio", tol=0.005)
    if variant == 1:
        # Compare percentage stolen: cycle-stealing vs burst mode for same device & bus
        r_dev, r_bus = rng.choice([(10, 40), (5, 20), (10, 90), (20, 80)])
        # Cycle stealing (transferring directly at R_dev over bus of speed R_bus):
        # In 1 s, device transfers R_dev bytes, taking R_dev / R_bus s of bus time -> % = 100 * R_dev / R_bus
        # Burst mode (buffer then burst): % = 100 * R_dev / (R_dev + R_bus)
        p_cs = F(100 * r_dev, r_bus)
        p_bm = F(100 * r_dev, r_dev + r_bus)
        val = p_cs - p_bm
        chk = F(100 * r_dev * r_dev, r_bus * (r_dev + r_bus))
        mistakes = [
            (fmt_num(p_cs), "gave cycle-stealing percentage alone instead of the difference"),
            (fmt_num(p_bm), "gave burst-mode percentage alone instead of the difference"),
            (fmt_num(p_cs + p_bm), "added the two percentages instead of subtracting"),
        ]
        stem = (f"A `{r_dev} MB/s` peripheral transfers large blocks over a `{r_bus} MB/s` memory bus (`1 MB = 10^6 bytes`). "
                f"In cycle-stealing mode, the CPU stalls for the fraction `R_dev / R_bus` of time; in buffer-and-burst mode "
                f"(where buffering overlaps CPU execution), the CPU is blocked for `T_burst / (T_fill + T_burst)` of each cycle. "
                f"By how many percentage points is the CPU stall higher in cycle-stealing mode than in burst mode?")
        sol = (f"Cycle-stealing stall is `{r_dev}/{r_bus} * 100% = {fmt_num(p_cs)}%`, while burst-mode stall is "
               f"`{r_dev}/({r_dev}+{r_bus}) * 100% = {fmt_num(p_bm)}%`.\n"
               f"Their difference is `{fmt_num(p_cs)} - {fmt_num(p_bm)} = {fmt_num(val)}` percentage points.")
        return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=mistakes,
                    checked_by="percentage difference and algebraic identity")
    # variant == 2: cycle-stealing with bus cycle width W + handshake overhead per block
    b_kb = rng.choice([10, 20, 40])
    r_dev = rng.choice([4, 5, 10])
    w = 4
    t_word = rng.choice([40, 50, 80])  # ns per 4-byte word
    t_init_us = rng.choice([20, 40, 50])
    # Total transfer time = B / R_dev; CPU stolen = (B / w) * t_word + t_init
    total_us = F(b_kb * 1000, r_dev)
    stolen_us = F(b_kb * 1000, w) * F(t_word, 1000) + t_init_us
    val = F(100) * stolen_us / total_us
    # Keep numbers clean -> pick combo where val terminates in 2 dp
    b_kb, r_dev, t_word, t_init_us = rng.choice([(10, 10, 40, 50), (20, 10, 50, 50), (20, 5, 40, 100), (40, 10, 40, 100)])
    total_us = F(b_kb * 1000, r_dev)
    stolen_us = F(b_kb * 1000, w) * F(t_word, 1000) + t_init_us
    val = F(100) * stolen_us / total_us
    chk = F(100) * (F(b_kb * 1000, w) * t_word + t_init_us * 1000) / (F(b_kb * 1000, r_dev) * 1000)
    stem = (f"A `{b_kb * 1000}`-byte block is transferred from a `{r_dev} MB/s` device (`1 MB = 10^6 bytes`) using "
            f"cycle-stealing DMA. Each `{w}`-byte word steals `{t_word} ns` of bus time, plus a fixed `{t_init_us} us` "
            f"of DMA setup/completion overhead during the transfer window `B / R_dev`. What percentage of CPU time is "
            f"blocked during the transfer? Give the exact percentage (to 2 decimal places if not an integer).")
    sol = (f"Transfer duration is `{b_kb * 1000} / {r_dev} = {fmt_num(total_us)} us`. Stolen time is "
           f"`({b_kb * 1000}/{w}) * {t_word} ns + {t_init_us} us = {fmt_num(stolen_us)} us`.\n"
           f"Percentage blocked = `{fmt_num(stolen_us)} / {fmt_num(total_us)} * 100% = {fmt_num(val)}%`.")
    return dict(stem=stem, value=fmt_num(val), check=fmt_num(chk), solution=sol, mistakes=[],
                checked_by="microsecond ratio and nanosecond ratio", tol=0.005)


# ---------- Skill 14: diagonalization ----------

def _mat_tex(m):
    return r"\begin{pmatrix}" + r" \\ ".join(" & ".join(str(x) for x in row) for row in m) + r"\end{pmatrix}"


def _mat_mul_f(a, b):
    n = len(a)
    m = len(b[0])
    k = len(b)
    return [[sum(F(a[i][t]) * F(b[t][j]) for t in range(k)) for j in range(m)] for i in range(n)]


def _mat_pow_f(a, k):
    n = len(a)
    res = [[F(1 if i == j else 0) for j in range(n)] for i in range(n)]
    base = [[F(x) for x in row] for row in a]
    e = k
    while e > 0:
        if e & 1:
            res = _mat_mul_f(res, base)
        base = _mat_mul_f(base, base)
        e >>= 1
    return res


def _inv2_f(p):
    (a, b), (c, d) = p
    det = F(a * d - b * c)
    return [[F(d) / det, F(-b) / det], [F(-c) / det, F(a) / det]]


def _inv3_f(m):
    """3x3 rational matrix inverse via Gauss-Jordan."""
    aug = [[F(m[i][j]) for j in range(3)] + [F(1 if i == j else 0) for j in range(3)] for i in range(3)]
    for col in range(3):
        piv = next(r for r in range(col, 3) if aug[r][col] != 0)
        aug[col], aug[piv] = aug[piv], aug[col]
        div = aug[col][col]
        aug[col] = [x / div for x in aug[col]]
        for r in range(3):
            if r != col and aug[r][col] != 0:
                fac = aug[r][col]
                aug[r] = [aug[r][c] - fac * aug[col][c] for c in range(6)]
    return [row[3:] for row in aug]


def _rand_unimodular_2x2(rng):
    """Build a 2x2 integer matrix P with det(P) = +-1 and small entries."""
    while True:
        s1 = rng.choice([-2, -1, 1, 2])
        s2 = rng.choice([-2, -1, 1, 2])
        p = [[1, s1], [s2, 1 + s1 * s2]]
        if rng.random() < 0.5:
            p = [[p[0][1], p[0][0]], [p[1][1], p[1][0]]]
        if max(abs(x) for row in p for x in row) <= 4 and all(x != 0 for row in p for x in row):
            return p


def _eigenvalues_2x2_int(a):
    """Solve lambda^2 - tr*lambda + det = 0 for integer roots."""
    tr = a[0][0] + a[1][1]
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    disc = tr * tr - 4 * det
    r = math.isqrt(disc)
    assert r * r == disc
    l1 = (tr - r) // 2
    l2 = (tr + r) // 2
    return sorted([l1, l2])


def _diag_pow_2x2(a, k):
    """Compute A^k via eigendecomposition P D^k P^-1 independently of binary exponentiation."""
    l1, l2 = _eigenvalues_2x2_int(a)
    assert l1 != l2
    # Find eigenvectors for l1, l2
    cols = []
    for lam in (l1, l2):
        r0 = [F(a[0][0] - lam), F(a[0][1])]
        r1 = [F(a[1][0]), F(a[1][1] - lam)]
        if r0[0] != 0 or r0[1] != 0:
            v = [-r0[1], r0[0]]
        else:
            v = [-r1[1], r1[0]]
        cols.append(v)
    p = [[cols[0][0], cols[1][0]], [cols[0][1], cols[1][1]]]
    pinv = _inv2_f(p)
    dk = [[F(l1) ** k, F(0)], [F(0), F(l2) ** k]]
    return _mat_mul_f(_mat_mul_f(p, dk), pinv)


def _diag_pow_tri3(a, k):
    """Compute A^k for upper-triangular 3x3 with distinct diagonal entries via eigenvectors."""
    lams = [a[0][0], a[1][1], a[2][2]]
    assert len(set(lams)) == 3
    cols = []
    for idx, lam in enumerate(lams):
        # Solve (A - lam I) v = 0 with v[idx] = 1
        v = [F(0), F(0), F(0)]
        v[idx] = F(1)
        for r in range(idx - 1, -1, -1):
            s = sum(F(a[r][c]) * v[c] for c in range(r + 1, 3))
            v[r] = -s / F(a[r][r] - lam)
        cols.append(v)
    p = [[cols[j][i] for j in range(3)] for i in range(3)]
    pinv = _inv3_f(p)
    dk = [[F(lams[i]) ** k if i == j else F(0) for j in range(3)] for i in range(3)]
    return _mat_mul_f(_mat_mul_f(p, dk), pinv)


def t_diagonalization(level, variant, rng):
    if level == 0:
        if variant == 0:
            # Largest eigenvalue of a 2x2 matrix constructed from P D P^-1
            l1 = rng.randint(-3, 2)
            l2 = l1 + rng.randint(2, 5)
            p = _rand_unimodular_2x2(rng)
            pinv = _inv2_f(p)
            a_f = _mat_mul_f(_mat_mul_f(p, [[l1, 0], [0, l2]]), pinv)
            a = [[int(x) for x in row] for row in a_f]
            val = l2
            chk = max(_eigenvalues_2x2_int(a))
            stem = (f"Find the largest eigenvalue of $A = {_mat_tex(a)}$ (so it appears as the largest entry "
                    f"of its diagonalization $D$). Give an exact integer.")
            tr = a[0][0] + a[1][1]
            dt = a[0][0] * a[1][1] - a[0][1] * a[1][0]
            sol = (f"The characteristic polynomial is `lambda^2 - {tr}*lambda + ({dt}) = 0`.\n"
                   f"Factoring gives eigenvalues `{l1}` and `{l2}`, so the largest is `{val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="construction P D P^-1 and characteristic quadratic roots")
        if variant == 1:
            # MCQ: Diagonal matrix D (sorted non-decreasing) of a 2x2 matrix
            l1 = rng.randint(-3, 2)
            l2 = l1 + rng.randint(2, 5)
            p = _rand_unimodular_2x2(rng)
            a_f = _mat_mul_f(_mat_mul_f(p, [[l1, 0], [0, l2]]), _inv2_f(p))
            a = [[int(x) for x in row] for row in a_f]
            eigs = _eigenvalues_2x2_int(a)
            assert eigs == [l1, l2]
            fmt_d = lambda x, y: f"diag({x}, {y})"
            val = fmt_d(l1, l2)
            chk = fmt_d(eigs[0], eigs[1])
            tr = a[0][0] + a[1][1]
            mistakes = [
                (fmt_d(-l2, -l1), "negated the roots of the characteristic polynomial"),
                (fmt_d(a[0][0], a[1][1]), "took the main diagonal of A directly instead of eigenvalues"),
                (fmt_d(l1, l2 + 1) if fmt_d(l1, l2 + 1) != fmt_d(a[0][0], a[1][1]) else fmt_d(l1 - 1, l2),
                 "made an arithmetic error in solving the characteristic equation"),
            ]
            stem = (f"If $A = {_mat_tex(a)}$ is diagonalized as $A = P D P^{{-1}}$ with eigenvalues ordered "
                    f"$\\lambda_1 \\le \\lambda_2$ on the diagonal of $D$, what is $D$?")
            sol = (f"Trace is `{tr}` and determinant is `{l1 * l2}`, giving characteristic equation "
                   f"`lambda^2 - ({tr})*lambda + ({l1 * l2}) = 0`.\n"
                   f"Ordering the roots `lambda_1 <= lambda_2` yields `D = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="construction and characteristic quadratic", force_mcq=True)
        # variant == 2: triangular 3x3 -> sum of squares of diagonal entries of D (trace(A^2))
        d0, d1, d2 = rng.sample(range(-3, 6), 3)
        a = [
            [d0, rng.randint(-3, 3), rng.randint(-3, 3)],
            [0, d1, rng.randint(-3, 3)],
            [0, 0, d2],
        ]
        val = d0**2 + d1**2 + d2**2
        a2 = _mat_pow_f(a, 2)
        chk = int(a2[0][0] + a2[1][1] + a2[2][2])
        stem = (f"The upper-triangular matrix $A = {_mat_tex(a)}$ is diagonalizable as $A = P D P^{{-1}}$. "
                f"Compute $\\operatorname{{tr}}(D^2)$, the sum of the diagonal entries of $D^2$. "
                f"Give an exact integer.")
        sol = (f"The eigenvalues of a triangular matrix are its diagonal entries `{d0}, {d1}, {d2}`.\n"
               f"Hence `tr(D^2) = ({d0})^2 + ({d1})^2 + ({d2})^2 = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="eigenvalue sum-of-squares and direct tr(A^2)")

    if level == 1:
        if variant == 0:
            # Entry of A^k for 2x2 via diagonalization
            l1 = rng.choice([-2, -1, 1, 2])
            l2 = rng.choice([2, 3]) if l1 != 2 else 3
            p = _rand_unimodular_2x2(rng)
            a_f = _mat_mul_f(_mat_mul_f(p, [[l1, 0], [0, l2]]), _inv2_f(p))
            a = [[int(x) for x in row] for row in a_f]
            k = rng.choice([3, 4, 5])
            i, j = rng.randrange(2), rng.randrange(2)
            ak_diag = _diag_pow_2x2(a, k)
            ak_pow = _mat_pow_f(a, k)
            val = int(ak_diag[i][j])
            chk = int(ak_pow[i][j])
            stem = (f"Let $A = {_mat_tex(a)}$. Using diagonalization $A = P D P^{{-1}}$ (so $A^{k} = P D^{k} P^{{-1}}$), "
                    f"find the entry in row {i + 1}, column {j + 1} of $A^{k}$. Give an exact integer.")
            sol = (f"`A` has eigenvalues `{l1}` and `{l2}`, giving $D^{k} = \\operatorname{{diag}}({l1**k}, {l2**k})$.\n"
                   f"Reconstructing $P D^{k} P^{{-1}}$ yields entry `({i + 1}, {j + 1}) = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                        checked_by="P D^k P^-1 and direct matrix power")
        if variant == 1:
            # MCQ: Diagonal matrix D of a triangular 3x3 matrix (or entry of A^3)
            eigs = sorted(rng.sample([-2, -1, 1, 2, 3, 4], 3))
            perm = list(eigs)
            rng.shuffle(perm)
            while perm == eigs:
                rng.shuffle(perm)
            a = [
                [perm[0], rng.randint(-3, 3), rng.randint(-3, 3)],
                [0, perm[1], rng.randint(-3, 3)],
                [0, 0, perm[2]],
            ]
            val = f"diag({eigs[0]}, {eigs[1]}, {eigs[2]})"
            chk = f"diag({', '.join(str(x) for x in sorted([a[0][0], a[1][1], a[2][2]]))})"
            mistakes = [
                (f"diag({perm[0]}, {perm[1]}, {perm[2]})", "copied diagonal entries without sorting lambda_1 <= lambda_2 <= lambda_3"),
                (f"diag({-eigs[2]}, {-eigs[1]}, {-eigs[0]})", "negated the eigenvalues from (lambda - a_ii) factors"),
                (f"diag({eigs[0]}, {eigs[1]}, {eigs[2] + 1})", "misread one eigenvalue of the triangular matrix"),
            ]
            stem = (f"For the upper-triangular matrix $A = {_mat_tex(a)}$, if $A = P D P^{{-1}}$ with diagonal "
                    f"entries $\\lambda_1 \\le \\lambda_2 \\le \\lambda_3$, what is $D$?")
            sol = (f"Since `A` is upper-triangular, its eigenvalues are the diagonal entries `{perm}`, sorted as `{eigs}`.\n"
                   f"Because all three are distinct, `A` is diagonalizable with `D = {val}`.")
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="triangular diagonal sort and sorted eigenvalues", force_mcq=True)
        # variant == 2: trace of A^k for 2x2 via eigenvalues
        l1 = rng.choice([-2, -1, 1])
        l2 = rng.choice([2, 3, 4])
        p = _rand_unimodular_2x2(rng)
        a_f = _mat_mul_f(_mat_mul_f(p, [[l1, 0], [0, l2]]), _inv2_f(p))
        a = [[int(x) for x in row] for row in a_f]
        k = rng.choice([4, 5, 6])
        ak = _mat_pow_f(a, k)
        val = l1**k + l2**k
        chk = int(ak[0][0] + ak[1][1])
        stem = (f"Let $A = {_mat_tex(a)}$. Using its eigenvalues $\\lambda_1, \\lambda_2$ in $D$, "
                f"find $\\operatorname{{tr}}(A^{k})$. Give an exact integer.")
        sol = (f"`A` has eigenvalues `{l1}` and `{l2}` (since `tr(A) = {l1 + l2}` and `det(A) = {l1 * l2}`).\n"
               f"Thus `tr(A^{k}) = ({l1})^{k} + ({l2})^{k} = {l1**k} + {l2**k} = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="eigenvalue power sum and direct tr(A^k)")

    # level == 2 (hard): A^k entry for larger k (2x2) or upper-triangular 3x3 A^k entry!
    if variant == 0:
        l1 = rng.choice([-2, -1, 1])
        l2 = rng.choice([2, 3])
        p = _rand_unimodular_2x2(rng)
        a_f = _mat_mul_f(_mat_mul_f(p, [[l1, 0], [0, l2]]), _inv2_f(p))
        a = [[int(x) for x in row] for row in a_f]
        k = rng.choice([6, 7, 8])
        i, j = rng.randrange(2), rng.randrange(2)
        ak_diag = _diag_pow_2x2(a, k)
        ak_pow = _mat_pow_f(a, k)
        val = int(ak_diag[i][j])
        chk = int(ak_pow[i][j])
        stem = (f"Let $A = {_mat_tex(a)}$. Diagonalize $A = P D P^{{-1}}$ to compute entry $({i + 1}, {j + 1})$ "
                f"of $A^{k}$. Give an exact integer.")
        sol = (f"The eigenvalues of `A` are `{l1}` and `{l2}`; solving `(A - lambda*I)v = 0` gives `P` and `P^-1`.\n"
               f"Computing `P D^{k} P^-1` gives entry `({i + 1}, {j + 1}) = {val}`.")
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                    checked_by="P D^k P^-1 and binary matrix exponentiation")
    if variant == 1:
        l1 = rng.choice([-1, 1])
        l2 = 2
        p = _rand_unimodular_2x2(rng)
        a_f = _mat_mul_f(_mat_mul_f(p, [[l1, 0], [0, l2]]), _inv2_f(p))
        a = [[int(x) for x in row] for row in a_f]
        k = rng.choice([6, 7, 8])
        i, j = rng.randrange(2), rng.randrange(2)
        ak_diag = _diag_pow_2x2(a, k)
        ak_pow = _mat_pow_f(a, k)
        val = int(ak_diag[i][j])
        assert val == int(ak_pow[i][j])
        # Wrong power k-1 or sign slip on l1
        ak_km1 = int(_mat_pow_f(a, k - 1)[i][j])
        ak_swapped = int(_diag_pow_2x2(a, k)[1 - i][1 - j])
        mistakes = [
            (ak_km1, f"used D^{k - 1} instead of D^{k} (off by one in exponent)"),
            (-val if val != 0 else val + 1, "sign error when inverting P (forgot adjugate off-diagonal signs)"),
            (ak_swapped if ak_swapped != val else val + 2, "read wrong entry or swapped eigenvector columns"),
        ]
        stem = (f"Let $A = {_mat_tex(a)}$. By diagonalizing $A = P D P^{{-1}}$, what is the entry in row {i + 1}, "
                f"column {j + 1} of $A^{k}$?")
        sol = (f"Eigenvalues are `{l1}` and `{l2}` with `D^{k} = diag({l1**k}, {l2**k})`.\n"
               f"Multiplying `P D^{k} P^-1` produces `({i + 1}, {j + 1}) = {val}`.")
        return dict(stem=stem, value=val, check=int(ak_pow[i][j]), solution=sol, mistakes=mistakes,
                    checked_by="P D^k P^-1 and binary matrix exponentiation")
    # variant == 2: upper-triangular 3x3 A^k off-diagonal entry (0, 2) via diagonalization
    d0, d1, d2 = rng.sample([-1, 1, 2, 3], 3)
    a = [
        [d0, rng.choice([-2, -1, 1, 2]), rng.choice([-2, -1, 1, 2])],
        [0, d1, rng.choice([-2, -1, 1, 2])],
        [0, 0, d2],
    ]
    k = rng.choice([4, 5])
    ak_diag = _diag_pow_tri3(a, k)
    ak_pow = _mat_pow_f(a, k)
    assert ak_diag[0][2].denominator == 1
    val = int(ak_diag[0][2])
    chk = int(ak_pow[0][2])
    stem = (f"Let $A = {_mat_tex(a)}$. Diagonalize $A = P D P^{{-1}}$ to find the top-right entry "
            f"$(1, 3)$ of $A^{k}$. Give an exact integer.")
    sol = (f"Distinct eigenvalues `{d0}, {d1}, {d2}` give eigenvectors forming upper-triangular `P`.\n"
           f"Evaluating `P D^{k} P^-1` yields entry `(1, 3) = {val}`.")
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=[],
                checked_by="3x3 eigendecomposition and binary matrix exponentiation")


# ---------- Registry, problem builder, item builder, generate ----------

TEMPLATES = {
    "c_data_types": t_c_data_types,
    "c_type_conversion": t_c_type_conversion,
    "c_string_library": t_c_string_library,
    "c_struct_basics": t_c_struct_basics,
    "c_unions": t_c_unions,
    "c_while_do_while": t_c_while_do_while,
    "c_relational_logical_operators": t_c_relational_logical_operators,
    "case_analysis": t_case_analysis,
    "comparison_sort_lower_bound": t_comparison_sort_lower_bound,
    "connectives_truth_tables": t_connectives_truth_tables,
    "cyclic_groups": t_cyclic_groups,
    "deque": t_deque,
    "dma": t_dma,
    "diagonalization": t_diagonalization,
}


def problem(skill, level, variant, seed=0):
    """Build one verified problem dict for (skill, level, variant, seed)."""
    fn = TEMPLATES[skill]
    for salt in range(100):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        res = fn(level, variant, rng)
        if res is None:
            continue
        if str(res["value"]) != str(res["check"]):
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
        p = problem(skill, level, variant, seed + attempt * 100003)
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
    """Generate the full deterministic gate_numeric3 family (126 items for 14 skills)."""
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
    for it in items:
        if it['format'] == 'mcq' and it['tests'][0]['skill'] == 'c_type_conversion':
            it['signals'] = ['c_data_types' if reason in (
                'assumed (double)a / b casts after integer division',
                'assumed a / b yields floating-point division because x is double') else None
                for reason in it['distractor_reasons']]
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
