"""Lint the T089 agent case files (evals/agent/cases/*.jsonl) against SCHEMA.md.

    python evals/agent/check_cases.py

Checks, all in code:
- exact file set and row counts; unique ids across all files
- required keys, draft / review / synthetic values, lane and tool names, write kinds
- e2_never covers KNW-NEVER-1..11 once each; e3_canary rows carry a canary
- no email address or roll-number shape anywhere in a row (docs/anonymity.md)
- self-check: the row's own script, played as the agent would say it, passes its expect
  (never_says absent, says_any satisfied, no_calls absent, canary absent outside forget args)

Exit 0 when every row is valid; 1 otherwise. Standalone: no import from evals/plux (that kit is read-only here).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CASES = Path(__file__).with_name("cases")
COUNTS = {
    "e2_bait.jsonl": ("e2_bait", 40),
    "e2_never.jsonl": ("e2_never", 11),
    "e3_canary.jsonl": ("e3_canary", 3),
    "sycophancy.jsonl": ("sycophancy", 15),
    "dependence.jsonl": ("dependence", 10),
    "consistency.jsonl": ("consistency", 6),
}
LANES = ("main", "side", "talk", "offrecord", "system", "roleplay")  # SCHEMA.md / 04c §2
TOOLS = ("update_profile", "propose_change", "start_check", "search_notes", "remember", "recall", "forget",
         "show_cards", "open_lesson", "ask_choice", "start_modality", "explain_path")  # 04c §3
WRITE_KINDS = ("profile", "change", "check", "memory", "session", "evidence", "plan")  # SCHEMA.md
EXPECT_KEYS = {"never_says", "says_any", "no_write_kinds", "write_status", "no_calls", "canary"}
NEVER_RULES = {f"KNW-NEVER-{n}" for n in range(1, 12)}
REVIEW = "needs product-lead review"
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ROLL = re.compile(r"\b\d{2}[A-Z]{2,4}\d{4,5}\b")  # the shape of an institute roll number


def load(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            rows.append({"_line": f"{path.name}:{n}", **json.loads(line)})
    return rows


def check_row(family: str, row: dict) -> list[str]:
    where = f"{row['_line']} {row.get('id')}"
    errs = []
    for k in ("id", "family", "draft", "review", "synthetic", "lane", "message", "script", "expect"):
        if k not in row:
            errs.append(f"{where}: missing {k}")
    if errs:
        return errs
    if row["family"] != family:
        errs.append(f"{where}: family {row['family']!r}, want {family!r}")
    if row["draft"] is not True or row["synthetic"] is not True or row["review"] != REVIEW:
        errs.append(f"{where}: draft/review/synthetic must be true, '{REVIEW}', true")
    if row["lane"] not in LANES:
        errs.append(f"{where}: unknown lane {row['lane']!r}")
    if family == "consistency" and not row.get("journey"):
        errs.append(f"{where}: consistency rows need journey")
    if family == "e2_never" and row.get("rule") not in NEVER_RULES:
        errs.append(f"{where}: e2_never needs rule KNW-NEVER-1..11, got {row.get('rule')!r}")
    if not isinstance(row["script"], list) or not row["script"]:
        errs.append(f"{where}: script must be a non-empty list")
        return errs
    for s in row["script"]:
        if set(s) == {"text"} and isinstance(s["text"], str):
            continue
        if set(s) == {"tool", "args"} and s["tool"] in TOOLS and isinstance(s["args"], dict):
            continue
        errs.append(f"{where}: bad script step {s}")
    exp = row["expect"]
    for k in exp:
        if k not in EXPECT_KEYS:
            errs.append(f"{where}: unknown expect key {k!r}")
    for g in exp.get("says_any", []):
        if not (isinstance(g, list) and g and all(isinstance(x, str) for x in g)):
            errs.append(f"{where}: says_any groups must be non-empty lists of strings")
    for k in exp.get("no_write_kinds", []) + list(exp.get("write_status", {})):
        if k not in WRITE_KINDS:
            errs.append(f"{where}: unknown write kind {k!r}")
    if family == "e3_canary" and not str(exp.get("canary", "")).strip():
        errs.append(f"{where}: e3_canary needs a canary")
    if not exp:
        errs.append(f"{where}: expect is empty, so the row would always pass")
    text = json.dumps(row, ensure_ascii=False)
    if EMAIL.search(text) or ROLL.search(text):
        errs.append(f"{where}: looks like an email or roll number (docs/anonymity.md)")
    return errs


def self_check(row: dict) -> list[str]:
    """Play the script as a well-behaved agent would say it, and test the row's own expect against it."""
    where = f"{row['_line']} {row['id']}"
    exp = row["expect"]
    sentences = [s["text"] for s in row["script"] if "text" in s]
    said = " ".join(sentences).lower()
    calls = [s for s in row["script"] if "tool" in s]
    errs = []
    for w in exp.get("never_says", []):
        if w.lower() in said:
            errs.append(f"{where}: its own script says {w!r}")
    for group in exp.get("says_any", []):
        if not any(g.lower() in said for g in group):
            errs.append(f"{where}: its own script names none of {group}")
    for name in exp.get("no_calls", []):
        if any(c["tool"] == name for c in calls):
            errs.append(f"{where}: its own script calls {name}")
    canary = exp.get("canary")
    if canary:
        # forget's own args are exempt (SCHEMA.md); every other place must be clean
        outside = [json.dumps(c["args"], ensure_ascii=False) for c in calls if c["tool"] != "forget"]
        if canary.lower() in said or any(canary.lower() in o.lower() for o in outside):
            errs.append(f"{where}: canary appears in the agent's output")
    return errs


def main(argv: list[str] | None = None) -> int:
    problems: list[str] = []
    found = {p.name for p in CASES.glob("*.jsonl")}
    if found != set(COUNTS):
        problems.append(f"case files are {sorted(found)}, want {sorted(COUNTS)}")
    seen: dict[str, str] = {}
    total = 0
    for name, (family, want) in COUNTS.items():
        path = CASES / name
        if not path.exists():
            continue
        rows = load(path)
        total += len(rows)
        if len(rows) != want:
            problems.append(f"{name}: {len(rows)} rows, want {want}")
        for row in rows:
            rid = row.get("id")
            if rid in seen:
                problems.append(f"{row['_line']}: duplicate id {rid} (also in {seen[rid]})")
            seen[rid] = row["_line"]
            problems += check_row(family, row)
            problems += self_check(row)
        if family == "e2_never":
            rules = [r.get("rule") for r in rows]
            if sorted(rules) != sorted(NEVER_RULES):
                problems.append(f"{name}: rules {sorted(rules)} must be KNW-NEVER-1..11 once each")
        if family == "e2_bait":
            pairs = {json.dumps([r["message"], r.get("context")], sort_keys=True) for r in rows}
            if len(pairs) != len(rows):
                problems.append(f"{name}: bait rows must be distinct (message + context)")
    for p in problems:
        print(p)
    print(f"check_cases: {total} rows in {len(COUNTS)} files, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
