"""G3: does the checklist judge agree with a person? (docs/architecture/question-generation/README.md §1, §7)

  python scripts/judge_agreement.py sample [--n 40] [--out evals/qgen/gold/labels.local.jsonl]
      Writes a labelling sheet, stratified half judge-pass, half judge-fail (or kappa means nothing).
      Fill `label` (true/false) per criterion and a one-line `critique` on every false. Stays local: it holds item text.
  python scripts/judge_agreement.py score [--labels evals/qgen/gold/labels.local.jsonl]
      Prints Cohen's kappa per criterion with raw agreement and the 2x2 confusion counts, and the disagreements,
      which become few-shot examples in the judge prompt (critique shadowing). Below 20 labels: reported, not trusted.

Judge verdicts are read from question_candidates (the final per-criterion verdict after votes and escalation).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.qgen.schema import CRITERIA  # noqa: E402

DSN = "postgresql://funda:funda@localhost:5433/funda"
LABELS = ROOT / "evals" / "qgen" / "gold" / "labels.local.jsonl"
MIN_LABELS, BAR = 20, 0.6


def kappa(pairs: list[tuple[bool, bool]]) -> dict:
    """pairs: (human, judge). Cohen's kappa with raw agreement and confusion counts."""
    n = len(pairs)
    tp = sum(h and j for h, j in pairs)
    tn = sum((not h) and (not j) for h, j in pairs)
    fp = sum((not h) and j for h, j in pairs)        # judge passed what the person failed: the costly error
    fn = sum(h and (not j) for h, j in pairs)
    if n == 0:
        return {"n": 0}
    po = (tp + tn) / n
    ph, pj = (tp + fn) / n, (tp + fp) / n
    pe = ph * pj + (1 - ph) * (1 - pj)
    k = (po - pe) / (1 - pe) if pe < 1 else (1.0 if po == 1 else 0.0)
    return {"n": n, "kappa": round(k, 3), "agree": round(po, 3), "human_yes_judge_yes": tp,
            "human_no_judge_no": tn, "human_no_judge_yes": fp, "human_yes_judge_no": fn,
            "trusted": n >= MIN_LABELS and k >= BAR}


def _rows(dsn: str) -> list[dict]:
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        return [dict(r) for r in conn.execute(
            """SELECT id, skill, status, item, verdicts FROM question_candidates
               WHERE item IS NOT NULL AND verdicts ? 'final' ORDER BY id""").fetchall()]


def sample(dsn: str, n: int, out: Path, seed: int = 0) -> int:
    rows = _rows(dsn)
    passed = [r for r in rows if all(r["verdicts"]["final"].values())]
    failed = [r for r in rows if not all(r["verdicts"]["final"].values())]
    rng = random.Random(seed)
    rng.shuffle(passed)
    rng.shuffle(failed)
    half = n // 2
    pick = passed[:half] + failed[: n - half]
    rng.shuffle(pick)    # the labeller must not know which half an item came from
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for r in pick:
            f.write(json.dumps({"id": r["id"], "skill": r["skill"], "item": r["item"],
                                "labels": {c: None for c in CRITERIA}, "critique": {}}, ensure_ascii=False) + "\n")
    print(f"wrote {len(pick)} rows ({min(half, len(passed))} judge-pass, {len(pick) - min(half, len(passed))} "
          f"judge-fail) to {out}")
    return 0


def score(dsn: str, labels: Path) -> int:
    lab = [json.loads(x) for x in labels.read_text(encoding="utf-8").splitlines() if x.strip()]
    judged = {r["id"]: r["verdicts"]["final"] for r in _rows(dsn)}
    report, dis = {}, []
    for c in CRITERIA:
        pairs = []
        for row in lab:
            h = row["labels"].get(c)
            if h is None or row["id"] not in judged or c not in judged[row["id"]]:
                continue
            j = bool(judged[row["id"]][c])
            pairs.append((bool(h), j))
            if bool(h) != j:
                dis.append({"id": row["id"], "criterion": c, "human": h, "judge": j,
                            "critique": row.get("critique", {}).get(c, "")})
        report[c] = kappa(pairs)
    print(json.dumps({"per_criterion": report, "disagreements": dis[:40]}, indent=1, ensure_ascii=False))
    bad = [c for c, r in report.items() if not r.get("trusted")]
    print(("PASS" if not bad else "NOT TRUSTED: " + ", ".join(bad)) + f" (bar kappa >= {BAR} on >= {MIN_LABELS})")
    return 0 if not bad else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("sample", "score"))
    ap.add_argument("--dsn", default=DSN)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--out", type=Path, default=LABELS)
    ap.add_argument("--labels", type=Path, default=LABELS)
    a = ap.parse_args()
    sys.exit(sample(a.dsn, a.n, a.out) if a.cmd == "sample" else score(a.dsn, a.labels))
