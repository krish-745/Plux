"""Logic and sets (T047): logical equivalence and set operations (rules_of_inference is not here yet: four argument
shapes cannot reach all three difficulty bands; build_infer below is kept, unused, for a version with scenario stems). Shares the harness in cs_automata.

Keys are computed two ways and a draw where they disagree is dropped:
  logical_equivalence  truth table by walking the formula tree  vs  Python `eval` of the rendered formula
  set_operations       Python sets  vs  integer bitmasks and popcount
  rules_of_inference   entailment by truth table over the atoms  vs  refutation search: assignments making all premises
                       true and the conclusion false, found by bitmask enumeration
Difficulty parts are each builder's rule, 1 to 4. Own wording only (bank/SPEC.md).
"""
from itertools import product

from bank.families.cs_automata.gen import clamp, run_family

FAMILY = "cs_logic"
ATOMS = "pqr"


# ---- formulas: ("v","p"), ("not",x), ("and",x,y), ("or",x,y), ("imp",x,y), ("iff",x,y)
def f_gen(rng, depth):
    if depth == 0 or rng.random() < 0.2:
        return ("v", rng.choice(ATOMS))
    op = rng.choice(["not", "and", "or", "imp", "imp", "and", "or", "iff"])
    return (op, f_gen(rng, depth - 1)) if op == "not" else (op, f_gen(rng, depth - 1), f_gen(rng, depth - 1))


def f_show(f, top=True):
    k = f[0]
    if k == "v":
        return f[1]
    if k == "not":
        return "¬" + f_show(f[1], False)
    sym = {"and": "∧", "or": "∨", "imp": "→", "iff": "↔"}[k]
    s = f"{f_show(f[1], False)} {sym} {f_show(f[2], False)}"
    return s if top else f"({s})"


def f_py(f):
    k = f[0]
    if k == "v":
        return f[1]
    if k == "not":
        return f"(not {f_py(f[1])})"
    a, b = f_py(f[1]), f_py(f[2])
    return {"and": f"({a} and {b})", "or": f"({a} or {b})", "imp": f"((not {a}) or {b})", "iff": f"({a} == {b})"}[k]


def f_eval(f, env):
    k = f[0]
    if k == "v":
        return env[f[1]]
    if k == "not":
        return not f_eval(f[1], env)
    a, b = f_eval(f[1], env), f_eval(f[2], env)
    return {"and": a and b, "or": a or b, "imp": (not a) or b, "iff": a == b}[k]


def envs():
    return [dict(zip(ATOMS, bits)) for bits in product([True, False], repeat=3)]


def table_tree(f):
    return tuple(f_eval(f, e) for e in envs())


def table_eval(f):
    code = f_py(f)
    return tuple(bool(eval(code, {}, dict(e))) for e in envs())  # noqa: S307  our own rendered formula, no outside input


def size(f):
    return 1 if f[0] == "v" else 1 + sum(size(x) for x in f[1:])


def rewrites(f):
    """(good, bad): rewrites of the top connective that are equivalences, and common slips that may not be."""
    k = f[0]

    def N(x):
        return ("not", x)
    if k == "imp":
        a, b = f[1], f[2]
        return ([("or", N(a), b), ("imp", N(b), N(a))], [("or", a, N(b)), ("imp", b, a), ("imp", N(a), N(b)), ("and", N(a), b)])
    if k == "not" and f[1][0] in ("and", "or"):
        a, b = f[1][1], f[1][2]
        flip = "or" if f[1][0] == "and" else "and"
        return ([(flip, N(a), N(b))], [(f[1][0], N(a), N(b)), (flip, a, N(b)), (flip, N(a), b)])
    if k == "iff":
        a, b = f[1], f[2]
        return ([("and", ("imp", a, b), ("imp", b, a)), ("or", ("and", a, b), ("and", N(a), N(b)))],
                [("and", ("imp", a, b), ("imp", N(b), a)), ("or", ("and", a, b), ("and", a, N(b))), ("imp", a, b)])
    if k in ("and", "or"):
        a, b = f[1], f[2]
        flip = "or" if k == "and" else "and"
        return ([(k, b, a), N((flip, N(a), N(b)))], [(flip, a, b), (k, a, N(b)), N((k, N(a), N(b)))])
    return ([], [])


def build_equiv(rng, kind, _):
    f = f_gen(rng, rng.choice([2, 2, 3]))
    if size(f) < 4:
        return None
    t1, t2 = table_tree(f), table_eval(f)
    if t1 != t2:
        return None
    text_f = f_show(f)
    arrows = text_f.count("↔") + text_f.count("→")
    if kind == "count":
        c = sum(t1)
        if c in (0, 8):
            return None
        parts = {"concepts": 2, "length": clamp(size(f) // 3), "insight": clamp(1 + (arrows >= 2)),
                 "calculation": clamp(1 + (size(f) >= 6) + (size(f) >= 8) + (size(f) >= 10))}
        wrongs = [(8 - c, "Counts the assignments that make it false."), (c + 1, "One row too many."), (c - 1, "One row too few."),
                  (2 * c, "Doubles the count."), (4, "Assumes half of the 8 rows.")]
        return dict(text=f"How many of the 8 truth assignments to p, q, r make `{text_f}` true?", answer=c, parts=parts,
                    wrongs=wrongs, by="tree truth table vs eval", solution=f"Fill the 8-row truth table for `{text_f}`; {c} rows are true.")
    good, bad = rewrites(f)
    if not good:
        return None
    key = rng.choice(good)
    slips = [b for b in bad if table_tree(b) != t1]
    if table_tree(key) != t1 or table_eval(key) != t1 or any(table_eval(b) == t1 for b in slips):
        return None
    wrongs = [(f_show(b), "A common slip: this is not equivalent to the original.") for b in slips]
    parts = {"concepts": 3, "length": clamp(size(f) // 3), "insight": clamp(2 + (f[0] in ("iff", "not"))),
             "calculation": clamp(1 + (size(f) >= 5) + (size(f) >= 8))}
    return dict(text=f"Which formula is logically equivalent to `{text_f}`?", answer=f_show(key), parts=parts, wrongs=wrongs,
                by="tree truth table vs eval", mcq_only=True,
                solution=f"Compare truth tables, or rewrite with the matching law; only `{f_show(key)}` agrees on all 8 rows.")


# ---- set_operations
def s_show(s):
    return "{" + ", ".join(map(str, sorted(s))) + "}"


def mask(s):
    return sum(1 << x for x in s)


def build_sets(rng, kind, _):
    top = rng.choice([8, 10, 12])
    U = set(range(1, top + 1))
    A, B, C = (set(rng.sample(sorted(U), rng.randint(3, 6))) for _ in range(3))
    full = ((1 << (top + 1)) - 2)
    exprs = [("A ∪ B", lambda a, b, c: a | b, 1), ("A ∩ B", lambda a, b, c: a & b, 1), ("A − B", lambda a, b, c: a - b, 1),
             ("(A ∪ B) − C", lambda a, b, c: (a | b) - c, 2), ("A ∩ (B ∪ C)", lambda a, b, c: a & (b | c), 2),
             ("(A − B) ∪ (B − C)", lambda a, b, c: (a - b) | (b - c), 3), ("(A △ B) ∩ C", lambda a, b, c: (a ^ b) & c, 3),
             ("U − (A ∪ B ∪ C)", lambda a, b, c: U - (a | b | c), 2)]
    name, fn, lvl = rng.choice(exprs)
    res = fn(A, B, C)
    # second way: the same expression on bitmasks; bit i is element i, and U is the full mask
    ma, mb, mc, mu = mask(A), mask(B), mask(C), full
    bit_fns = {"A ∪ B": ma | mb, "A ∩ B": ma & mb, "A − B": ma & ~mb, "(A ∪ B) − C": (ma | mb) & ~mc, "A ∩ (B ∪ C)": ma & (mb | mc),
               "(A − B) ∪ (B − C)": (ma & ~mb) | (mb & ~mc), "(A △ B) ∩ C": (ma ^ mb) & mc, "U − (A ∪ B ∪ C)": mu & ~(ma | mb | mc)}
    mres = bit_fns[name] & full
    if bin(mres).count("1") != len(res) or {i for i in U if mres >> i & 1} != res or not 1 <= len(res) < len(U):
        return None
    base = f"Let U = {s_show(U)}, A = {s_show(A)}, B = {s_show(B)} and C = {s_show(C)}.\n\n"
    parts = {"concepts": clamp(lvl), "length": clamp(lvl), "insight": clamp(1 + (lvl >= 3) + name.startswith("U")),
             "calculation": clamp(1 + (top >= 10) + (lvl >= 3) + (len(A | B | C) >= 9))}
    if kind == "size":
        a = len(res)
        wrongs = [(a + 1, "Counts one element too many."), (max(a - 1, 0), "Misses one element."), (len(U) - a, "Counts the complement."),
                  (len(A) + len(B), "Adds |A| and |B| without using the operation.")]
        return dict(text=base + f"How many elements does {name} have?", answer=a, parts=parts, wrongs=wrongs, by="sets vs bitmasks",
                    solution=f"Evaluate {name} step by step: the result is {s_show(res)}, so {a} elements.")
    outs = sorted(U - res)
    if len(outs) < 3:
        return None
    key = rng.choice(sorted(res))
    wrongs = [(x, f"{x} is not in the result of {name}.") for x in rng.sample(outs, 3)]
    return dict(text=base + f"Which element belongs to {name}?", answer=key, parts=parts, wrongs=wrongs, by="sets vs bitmasks",
                solution=f"{name} = {s_show(res)}, so {key} belongs and the other options do not.")


# ---- rules_of_inference
def entails(premises, concl):
    return all(f_eval(concl, e) for e in envs() if all(f_eval(p, e) for p in premises))


def entails_bits(premises, concl):
    for bits in range(8):
        e = {c: bool(bits >> i & 1) for i, c in enumerate(ATOMS)}
        if all(f_eval(p, e) for p in premises) and not f_eval(concl, e):
            return False
    return True


def schemas(a, b, c):
    """Valid forms and common fallacies, each (premises, conclusion, name)."""
    def imp(x, y):
        return ("imp", x, y)

    def N(x):
        return ("not", x)
    valid = [([imp(a, b), a], b, "modus ponens"), ([imp(a, b), N(b)], N(a), "modus tollens"),
             ([imp(a, b), imp(b, c)], imp(a, c), "hypothetical syllogism"), ([("or", a, b), N(a)], b, "disjunctive syllogism")]
    invalid = [([imp(a, b), b], a, "affirming the consequent"), ([imp(a, b), N(a)], N(b), "denying the antecedent"),
               ([("or", a, b), a], N(b), "treating 'or' as exclusive"), ([imp(a, b), imp(c, b)], imp(a, c), "a false chain of implications")]
    return valid, invalid


def build_infer(rng, kind, _):
    a, b, c = (("v", x) for x in rng.sample(ATOMS, 3))
    valid, invalid = schemas(a, b, c)
    key = rng.choice(valid)
    wrongs = rng.sample(invalid, 3)
    if not (entails(key[0], key[1]) and entails_bits(key[0], key[1])):
        return None
    if any(entails(p, q) or entails_bits(p, q) for p, q, _ in wrongs):
        return None

    def arg(s):
        return " ; ".join(f_show(p) for p in s[0]) + "  ⊢  " + f_show(s[1])
    parts = {"concepts": 3, "length": clamp(len(key[0])), "insight": clamp(2 + (key[2] in ("modus tollens", "disjunctive syllogism"))),
             "calculation": clamp(1 + (key[2] == "hypothetical syllogism"))}
    return dict(text="An argument is written premises ⊢ conclusion. Which of these arguments is valid (the conclusion is true "
                "whenever all the premises are)?", answer=arg(key), parts=parts,
                wrongs=[(arg(w), f"Invalid: this is {w[2]}.") for w in wrongs], by="truth table vs refutation search", mcq_only=True,
                solution=f"`{arg(key)}` is {key[2]}: no assignment makes its premises true and its conclusion false. Each other option has one.")


SKILLS = {
    "logical_equivalence": (build_equiv, ["count", "equiv"]),
    "set_operations": (build_sets, ["size", "member"]),
}


HINTS = {
    ("logical_equivalence", "count"): ("Build the 8-row truth table, one column per sub-formula.",
                                       "Fill the columns for the inner parts first, working outward to the main connective. "
                                       "Then count the rows in which the last column is true."),
    ("logical_equivalence", "equiv"): ("Look for a law that turns the main connective into another form.",
                                       "Rewrite the formula with the matching law (implication as or, De Morgan, or splitting a biconditional), "
                                       "or compare truth tables row by row. Reject every option that differs from the formula in at least one row."),
    ("set_operations", "size"): ("Evaluate the set expression one operation at a time, inner brackets first.",
                                 "Write each intermediate set. Apply the last operation to them to get the result set, "
                                 "then count its elements."),
    ("set_operations", "member"): ("Find the whole result set first, then see which option lies inside it.",
                                   "Evaluate the expression step by step, inner brackets first, and write the result set. "
                                   "Check each option against that set; exactly one belongs."),
}


def build(seed=0):
    return run_family(FAMILY, SKILLS, seed, HINTS)


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    from bank.common import write_items
    write_items(FAMILY, generate())
