"""Export the T303 review verdicts. Writes only under evals/t303/out/; never touches seed files or kg_answer_grading.

    python -m evals.t303.export [--ref origin/v2-final] [--out evals/t303/out]
Rows: {question_id, verdict: checked|wrong|retired, checked_by: "tech-pm (human)", note, corrected_key?}.
Verdict 1 = checked, 2 = wrong (key must be fixed, then it counts as checked after the fix), 3 = retired.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from evals.labels.review.sources import resolve
from evals.labels.review.t303 import GRAPHS, course_info, load_bank, unchecked

REPO = Path(__file__).resolve().parents[2]
RATINGS = REPO / "evals" / "labels" / "ratings" / "t303-keys" / "tech-pm.jsonl"
VERDICT = {"1": "checked", "2": "wrong", "3": "retired"}
BY = "tech-pm (human)"


def read_verdicts(path: Path = RATINGS) -> list[dict]:
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                row = {"question_id": r["key"], "verdict": VERDICT[r["label"]], "checked_by": BY, "note": r.get("note", "")}
                if r.get("corrected_key"):
                    row["corrected_key"] = r["corrected_key"]
                rows.append(row)
    return sorted(rows, key=lambda r: r["question_id"])


def share(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.1f}%)" if d else "0/0"


def summary(bank: dict, rows: list[dict], sha: str) -> str:
    todo = set(unchecked(bank))
    verdict = {r["question_id"]: r for r in rows if r["question_id"] in todo}
    left = len(todo) - len(verdict)
    counts = Counter(r["verdict"] for r in verdict.values())
    qs = [i for i, q in bank["questions"].items() if q.get("kind") == "question"]
    now = lambda i: i in bank["checked"] or (i in verdict and verdict[i]["verdict"] == "checked")
    gone = lambda i: i in verdict and verdict[i]["verdict"] == "retired"
    lines = [f"# T303 summary (v2-final {sha[:8]})", "",
             f"Unchecked at start: {len(todo)}. Reviewed by {BY}: {len(verdict)} (checked {counts['checked']}, "
             f"wrong {counts['wrong']}, retired {counts['retired']}). Left: {left}.",
             "Wrong keys are not counted as checked until the key is fixed in the bank. Retired questions leave the denominator.", "",
             "## Checked share by graph (same definition as the insight file; retired removed from the total)",
             "| Graph | Questions | Checked before | Checked now |", "|---|---|---|---|"]
    for g in GRAPHS:
        ids = [i for i in qs if bank["graph"][i] == g and not gone(i)]
        lines.append(f"| {g} | {len(ids)} | {share(sum(i in bank['checked'] for i in ids), len(ids))} | {share(sum(now(i) for i in ids), len(ids))} |")
    prog = defaultdict(list)
    for i in qs:
        c = bank["courses"].get((bank["graph"][i], bank["course_of"].get(i)))
        for p in (c or {}).get("programmes", []):
            prog[p].append(i)
    lines += ["", "## Checked share by programme (approximate: by the programmes of each question's course; the insight file counts through skill graphs, so numbers differ a little)",
              "| Programme | Questions | Checked before | Checked now |", "|---|---|---|---|"]
    for p, ids in sorted(prog.items()):
        ids = [i for i in ids if not gone(i)]
        lines.append(f"| {p} | {len(ids)} | {share(sum(i in bank['checked'] for i in ids), len(ids))} | {share(sum(now(i) for i in ids), len(ids))} |")
    lines += ["", "## Retired (cannot be answered as written)"]
    retired = [r for r in rows if r["verdict"] == "retired"]
    lines += [f"- {r['question_id']}: {r['note'] or '(no reason given)'}" for r in retired] or ["- none yet"]
    lines += ["", "## Wrong keys to fix", *([f"- {r['question_id']}: {r.get('corrected_key', '(no correction typed)')}" for r in rows if r["verdict"] == "wrong"] or ["- none yet"])]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="origin/v2-final")
    ap.add_argument("--out", default=str(REPO / "evals" / "t303" / "out"))
    ap.add_argument("--ratings", default=str(RATINGS))
    a = ap.parse_args(argv)
    sha = resolve(REPO, a.ref)
    rows = read_verdicts(Path(a.ratings))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "verdicts.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8", newline="\n")
    text = summary(load_bank(REPO, sha), rows, sha)
    (out / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    print(text.split("\n\n")[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
