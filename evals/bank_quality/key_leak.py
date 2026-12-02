"""Can an MCQ's answer key be recovered from the options alone? Ported from DATA's options-only predictor
(scratch D-S2/quality.py: `theoretical_options` blind guess), plus the longest-option and per-template rank checks.

Threshold: chance (1 of 4 = 0.25) plus a 0.10 margin, since DATA's script sets none.
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANCE = 0.25
THRESHOLD = CHANCE + 0.10
MIN_TEMPLATE, RANK_SHARE = 8, 0.5


def _number(text):
    try:
        return Fraction(str(text).strip().replace(",", ""))
    except (ValueError, ZeroDivisionError):
        return None


def template(qid: str) -> str:
    return re.sub(r"_\d+$", "", qid)


def _blind_guess(options):
    """DATA's check: the options match a fixed distractor recipe around exactly one value."""
    values = [_number(o) for o in options]
    if None in values:
        return None
    s = set(values)
    hits = [v for v in s if set(list(dict.fromkeys([v, v + 1, v - 1, v * 2, v + 2]))[:4]) == s]
    return options[values.index(hits[0])] if len(hits) == 1 else None


def _longest(options):
    lengths = [len(str(o)) for o in options]
    top = max(lengths)
    return lengths.index(top) if lengths.count(top) == 1 else None


def _rank(options):
    values = [_number(o) for o in options]
    if None in values or len(set(values)) < len(values):
        return None
    order = sorted(values)
    return [order.index(v) for v in values]


def recoverable(items: list[dict]) -> list[dict]:
    """items: {id, options, key_index}. Adds `leaked` (bool) and `by` (predictor names) to each."""
    ranks = defaultdict(Counter)
    for item in items:
        if (r := _rank(item["options"])) is not None:
            ranks[template(item["id"])][r[item["key_index"]]] += 1
    modal = {}
    for t, counts in ranks.items():
        rank, n = counts.most_common(1)[0]
        if sum(counts.values()) >= MIN_TEMPLATE and n / sum(counts.values()) >= RANK_SHARE:
            modal[t] = rank
    out = []
    for item in items:
        options, key, by = item["options"], item["key_index"], []
        guess = _blind_guess(options)
        if guess is not None and options.index(guess) == key:
            by.append("distractor_recipe")
        if _longest(options) == key:
            by.append("longest_option")
        if (r := _rank(options)) is not None and modal.get(template(item["id"])) == r[key]:
            by.append("rank_pattern")
        out.append({**item, "leaked": bool(by), "by": by})
    return out


def load_items(release: Path, seed: Path) -> list[dict]:
    manifest = json.loads(Path(release).read_text())
    graphs = list(manifest["counts"])
    items = []
    for graph in graphs:
        for row in json.loads((seed / graph / "kg_answers.json").read_text()):
            options, answer = row.get("options"), row.get("answer")
            if options and len(options) == 4 and answer in "ABCD" and len(answer) == 1:
                items.append({"id": row["question_id"], "options": options, "key_index": "ABCD".index(answer)})
    return items


def run(release: Path | None = None, seed: Path | None = None) -> dict:
    def fail(reason):
        return {"status": "FAIL", "summary": f"FAIL bank_key_leak: {reason}"}

    release = Path(release or os.environ.get("KEY_LEAK_RELEASE") or "")
    seed = Path(seed or os.environ.get("KEY_LEAK_SEED_DIR") or ROOT / "seed_data/kg")
    if not release.is_file():
        return fail(f"release manifest not found ({release}); set KEY_LEAK_RELEASE")
    try:
        items = load_items(release, seed)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return fail(f"cannot read bank ({type(exc).__name__}: {exc})")
    if not items:
        return fail("no MCQ items found")
    rows = recoverable(items)
    by_template = defaultdict(lambda: [0, 0])
    for row in rows:
        counts = by_template[template(row["id"])]
        counts[0] += row["leaked"]
        counts[1] += 1
    leaked = sum(row["leaked"] for row in rows)
    fraction = leaked / len(rows)
    detail = {
        "mcq": len(rows), "recoverable": leaked, "fraction": round(fraction, 4), "threshold": THRESHOLD,
        "by_predictor": dict(Counter(p for row in rows for p in row["by"])),
        "by_template": {t: {"recoverable": a, "mcq": n, "fraction": round(a / n, 4)}
                        for t, (a, n) in sorted(by_template.items())},
    }
    status = "FAIL" if fraction > THRESHOLD else "PASS"
    return {"status": status, "summary": f"{status} bank_key_leak: {leaked}/{len(rows)} keys recoverable "
            f"({fraction:.1%}; threshold {THRESHOLD:.0%})", "detail": detail}
