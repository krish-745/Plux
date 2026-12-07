"""The two key gates (PRD v2 04f §4).

G3, blind-solve agreement: two solvers answer without the key; an item passes when both match the stored key (numeric
within 1e-6 relative, fractions parsed; MCQ and MSQ compare choices). Both agreeing against the key is a dispute for a
person (kg/<graph>/keys_disputed.json); solvers disagreeing with each other is no verdict.

G4, the family's own check: a generated item's stored key, prompt and options must agree with the independently
recomputed result. The production loader verifies compact receipts without importing the family generators.

    uv run --project kb python kg/gates/keygates.py
    uv run --project kb python kg/gates/keygates.py --write-receipts
"""
from argparse import ArgumentParser
import hashlib
import importlib
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
G4_RECEIPTS = Path(__file__).with_name("g4_receipts.json")
RELATIVE_TOLERANCE = Fraction(1, 1_000_000)
NUMBER = re.compile(
    r"[+-]?(?:(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[+-]?[0-9]{1,3})?|[0-9]+\s*/\s*[0-9]+)",
    re.I,
)
MSQ_CHOICES = re.compile(r"[A-D]+|[A-D](?:\s*,\s*[A-D])+")


def _num(s):
    s = str(s).strip()
    if len(s) > 128 or NUMBER.fullmatch(s) is None:
        return None
    try:
        return Fraction(re.sub(r"\s+", "", s))
    except (ValueError, ZeroDivisionError):
        return None


def _choices(fmt, answer):
    if isinstance(answer, str):
        answer = answer.strip().upper()
        if fmt == "mcq":
            return answer if answer in ("A", "B", "C", "D") else None
        if answer.startswith("{") and answer.endswith("}"):
            answer = answer[1:-1].strip()
        if MSQ_CHOICES.fullmatch(answer) is None:
            return None
        answer = re.findall(r"[A-D]", answer)
    elif fmt == "msq" and isinstance(answer, (list, tuple)):
        answer = [choice.strip().upper() if isinstance(choice, str) else None for choice in answer]
    else:
        return None
    if not answer or any(choice not in ("A", "B", "C", "D") for choice in answer):
        return None
    choices = frozenset(answer)
    return choices if len(choices) == len(answer) else None


def same(fmt, a, b):
    if fmt == "numeric":
        x, y = _num(a), _num(b)
        return x is not None and y is not None and abs(x - y) <= RELATIVE_TOLERANCE * max(abs(x), abs(y))
    if fmt in ("mcq", "msq"):
        choice = _choices(fmt, a)
        return choice is not None and choice == _choices(fmt, b)
    return False


def g3_verdict(fmt, stored, solve_a, solve_b):
    """'pass', 'against key' (both solvers agree on another answer) or 'no verdict'."""
    if same(fmt, solve_a, stored) and same(fmt, solve_b, stored):
        return "pass"
    if same(fmt, solve_a, solve_b):
        return "against key"
    return "no verdict"



def prompt_fingerprint(question, answer, stem):
    """Fingerprint the recorded prompt, options and key, without relying on question ID alone."""
    inputs = [
        question["format"], question["question_text"], (stem or {}).get("question_text"),
        answer.get("options"), answer.get("answer"),
    ]
    text = json.dumps(inputs, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def legacy_receipt_matches(fmt, stored, receipt):
    """Match the recorded agreed answer to the current key. Legacy receipts carry no prompt fingerprint."""
    if not isinstance(receipt, dict) or receipt.get("gate") != "G3" or receipt.get("format", fmt) != fmt:
        return False
    solvers = receipt.get("solvers")
    if not isinstance(solvers, list) or len(solvers) != 2:
        return False
    if any(not isinstance(label, str) or not label.strip() for label in solvers):
        return False
    return len({label.strip().casefold() for label in solvers}) == 2 and same(fmt, receipt.get("answer"), stored)



def receipt_matches(question, answer, stem, receipt, historical_digest):
    """Validate a current receipt or reconcile a legacy receipt against its historical package."""
    fmt, stored = question["format"], answer.get("answer")
    if not legacy_receipt_matches(fmt, stored, receipt):
        return False
    fingerprint = prompt_fingerprint(question, answer, stem)
    if "prompt_sha256" not in receipt:
        return fingerprint == historical_digest
    responses = receipt.get("blind_answers")
    return (
        receipt["prompt_sha256"] == fingerprint
        and isinstance(responses, list) and len(responses) == 2
        and g3_verdict(fmt, stored, *responses) == "pass"
    )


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
    if family == "mental_maths_sprint":
        from bank.mocks.quant import build_sprint_items

        return build_sprint_items()[0]
    d = ROOT / "bank" / "families" / family
    mod = next(m for m in ("gen", "generate") if (d / f"{m}.py").exists())
    # Seeded families default to the published seed; fixed quick families accept no arguments.
    module = importlib.import_module(f"bank.families.{family}.{mod}")
    builders = {"quick_v41_c15": "generate_items", "quick_v41_c28": "make_items", "quick_v42_c01": "build"}
    return getattr(module, builders.get(family, "generate"))()


def can_recompute(family):
    folder = ROOT / "bank" / "families" / family
    return family == "mental_maths_sprint" or any((folder / name).is_file() for name in ("gen.py", "generate.py"))


def g4_receipts():
    return json.loads(G4_RECEIPTS.read_text(encoding="utf-8"))


def stored(family):
    p = ROOT / "bank" / "out" / f"{family}.jsonl"
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write-receipts", action="store_true", help="write receipts from recomputed, code-checked keys")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    bad = {}
    receipts = {}
    for p in sorted((ROOT / "bank" / "out").glob("*.jsonl")):
        fam = p.stem
        if not can_recompute(fam):
            continue
        computed = family_items(fam)
        w = g4_wrong(stored(fam), computed)
        if w:
            bad[fam] = w
        for item in computed:
            if item.get("checked_by") not in (None, "anchor"):
                item_id = item["id"]
                if item_id in receipts:
                    raise ValueError(f"duplicate G4 receipt ID: {item_id}")
                receipts[item_id] = prompt_fingerprint(item, item, None)
    if bad:
        print(f"G4 fails: {bad}")
        return 1
    if args.write_receipts:
        G4_RECEIPTS.write_bytes((json.dumps(receipts, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    elif receipts != g4_receipts():
        print("G4 fails: committed receipts differ from recomputed evidence")
        return 1
    print(f"G4: family keys agree and {len(receipts)} code receipts verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
