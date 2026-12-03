"""R-034 / T048: rungs 1 and 2 never state the key. Run `python kg/hint_check.py` for every stored hint.

Rung 3 ("just show me") is the stored solution, so it is not checked here.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _options(options):
    """The option texts in letter order, whether stored as a list or as {letter: text}."""
    if isinstance(options, dict):
        return dict(options)
    return dict(zip("ABCDEFGH", options or []))


def leaks(fmt, answer, options, text):
    """Why this hint text gives the key away, or an empty list."""
    ans = str(answer if answer is not None else "").strip()
    if not ans:
        return []
    out = []
    opts = _options(options)
    # keys are stored as "B", "A,C" or "{A,B,C}"
    letters = [a for a in re.split(r"[\s,;{}]+", ans) if a in opts]
    if opts and letters:
        for a in letters:
            key = str(opts[a]).strip()
            if len(key) >= 4 and key.lower() in text.lower():
                out.append("contains the correct option text")
            if re.search(rf"\b(?i:answer|option|choice) (?:(?i:is) )?\(?{a}\b", text):
                out.append("names the key letter")
    elif fmt == "numeric" and len(ans) >= 2:
        if re.search(rf"(?<![\d.]){re.escape(ans)}(?!\d|\.\d)", text):
            out.append("states the numeric answer")
    return out


def sources():
    """{question id: {nudge, step}}: the batches in kg/hints, plus the `hint` a family item carries (bank/SPEC.md),
    which wins."""
    hints = {}
    for p in sorted((ROOT / "kg" / "hints").glob("batch_*.json")):
        hints.update(json.loads(p.read_text(encoding="utf-8")))
    for p in sorted((ROOT / "bank" / "out").glob("*.jsonl")):
        items = map(json.loads, p.read_text(encoding="utf-8").splitlines())
        hints.update({it["id"]: it["hint"] for it in items if "hint" in it})
    return hints


def stored():
    """(question id, format, answer, options, {rung: text}) for every seed question that has a hint."""
    hints = sources()
    for folder in sorted((ROOT / "seed_data" / "kg").iterdir()):
        if not folder.is_dir():
            continue
        read = lambda name: json.loads((folder / f"kg_{name}.json").read_text(encoding="utf-8"))
        answers = {a["question_id"]: a for a in read("answers")}
        for q in read("questions"):
            if q["id"] in hints:
                a = answers.get(q["id"], {})
                yield q["id"], q["format"], a.get("answer"), a.get("options"), hints[q["id"]]


if __name__ == "__main__":
    n = bad = 0
    for qid, fmt, answer, options, hint in stored():
        n += 1
        for rung in ("nudge", "step"):
            for why in leaks(fmt, answer, options, hint[rung]):
                bad += 1
                print(f"{qid}: {rung} {why}")
    print(f"{n} hinted questions, {bad} leaks")
