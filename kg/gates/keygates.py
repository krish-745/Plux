"""The two key gates (PRD v2 04f §4).

G3, blind-solve agreement: two solvers answer without the key; an item passes when both match the stored key (numeric
within 1e-3 relative, fractions parsed; MCQ and MSQ compare letters). Both agreeing against the key is a dispute for a
person (kg/<graph>/keys_disputed.json); solvers disagreeing with each other is no verdict.

G4, the family's own check: a generated item's stored key must equal the key its family computes again for the same seed
(each family computes the key two ways and keeps only draws where they agree, bank/test_families.py).

    uv run --project kb python kg/gates/keygates.py     # G4 over every family in bank/out
"""
import importlib
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _num(s):
    s = re.sub(r"[,\s]", "", str(s))
    try:
        return float(Fraction(s))
    except (ValueError, ZeroDivisionError):
        try:
            return float(s)
        except ValueError:
            return None


def same(fmt, a, b):
    a, b = str(a).strip().upper(), str(b).strip().upper()
    if fmt == "numeric":
        x, y = _num(a), _num(b)
        return x is not None and y is not None and (x == y or abs(x - y) <= 1e-3 * max(abs(x), abs(y)))
    la, lb = re.sub(r"[^A-D]", "", a), re.sub(r"[^A-D]", "", b)
    return la != "" and sorted(la) == sorted(lb)


def g3_verdict(fmt, stored, solve_a, solve_b):
    """'pass', 'against key' (both solvers agree on another answer) or 'no verdict'."""
    if same(fmt, solve_a, stored) and same(fmt, solve_b, stored):
        return "pass"
    if same(fmt, solve_a, solve_b):
        return "against key"
    return "no verdict"


def g4_wrong(stored_items, computed_items):
    """Ids whose stored key differs from the family's recomputed key (or that the family no longer makes)."""
    computed = {i["id"]: i for i in computed_items}
    wrong = []
    for it in stored_items:
        c = computed.get(it["id"])
        if c is None or str(c["answer"]) != str(it["answer"]) or c.get("options") != it.get("options"):
            wrong.append(it["id"])
    return wrong


def family_items(family):
    d = ROOT / "bank" / "families" / family
    mod = next(m for m in ("gen", "generate") if (d / f"{m}.py").exists())
    return importlib.import_module(f"bank.families.{family}.{mod}").generate(0)


def stored(family):
    p = ROOT / "bank" / "out" / f"{family}.jsonl"
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    sys.path.insert(0, str(ROOT))
    bad = {}
    for p in sorted((ROOT / "bank" / "out").glob("*.jsonl")):
        fam = p.stem
        if not any((ROOT / "bank" / "families" / fam / f"{m}.py").exists() for m in ("gen", "generate")):
            continue
        w = g4_wrong(stored(fam), family_items(fam))
        if w:
            bad[fam] = w
    print("G4: every stored key equals its family's recomputed key" if not bad else f"G4 fails: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
