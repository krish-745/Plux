"""Why the memory models score as they do: model-free looks at the review targets (README.md section 8).

    .venv/bin/python -m experiments.fsrs_real_data.diagnostics [--zip PATH]

Writes results/DIAGNOSTICS.md and results/diagnostics.json.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from . import data as D
from .fit import log_loss
from .run import OUT, splits

GAPS = [
    (0, 1.5, "1 day"),
    (1.5, 3.5, "2-3 days"),
    (3.5, 7.5, "4-7 days"),
    (7.5, 14.5, "8-14 days"),
    (14.5, 30.5, "15-30 days"),
    (30.5, 1e9, "31+ days"),
]


def wilson(k, n):
    if n == 0:
        return (float("nan"),) * 2
    p, z = k / n, 1.96
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def target_rows(ds, students, single_kc_only=False):
    """One row per review target: gap days, previous day's first answer right, prior days, question, outcome."""
    cards = defaultdict(list)
    for a in ds.answers:
        if a.student in students:
            kcs = ds.q_kcs.get(a.question, [])
            if single_kc_only and len(kcs) != 1:
                continue
            for kc in kcs:
                cards[(a.student, kc)].append(a)
    rows = []
    for (stu, _kc), ans in cards.items():
        ans.sort(key=lambda a: a.at)
        firsts, last = [], None
        for a in ans:
            if a.at.date() != last:
                firsts.append(a)
            last = a.at.date()
        for j in range(1, len(firsts)):
            gap = (firsts[j].at - firsts[j - 1].at).total_seconds() / 86400
            rows.append(
                {
                    "student": stu,
                    "q": firsts[j].question,
                    "gap": gap,
                    "prev_ok": firsts[j - 1].correct,
                    "prior_days": j,
                    "y": int(firsts[j].correct),
                    "same_q": firsts[j].question == firsts[j - 1].question,
                }
            )
    return rows


def table(rows, key, labels):
    out = []
    for lab, f in labels:
        sel = [r["y"] for r in rows if f(r)]
        k, n = sum(sel), len(sel)
        lo, hi = wilson(k, n)
        out.append({"group": lab, "n": n, "correct": k / n if n else float("nan"), "ci": [lo, hi]})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, default=D.DEFAULT_ZIP)
    a = ap.parse_args(argv)
    ds = D.load(a.zip)
    sp = splits(ds)
    everyone = sp["all"][0]
    rows = target_rows(ds, everyone)
    single = target_rows(ds, everyone, single_kc_only=True)
    gap_labels = [(lab, lambda r, lo=lo, hi=hi: lo <= r["gap"] < hi) for lo, hi, lab in GAPS]
    out = {
        "n_targets": len(rows),
        "by_gap": table(rows, "gap", gap_labels),
        "by_gap_prev_right": table([r for r in rows if r["prev_ok"]], "gap", gap_labels),
        "by_gap_prev_wrong": table([r for r in rows if not r["prev_ok"]], "gap", gap_labels),
        "by_gap_single_kc": table(single, "gap", gap_labels),
        "by_prev": table(
            rows,
            "prev",
            [("previous day right", lambda r: r["prev_ok"]), ("previous day wrong", lambda r: not r["prev_ok"])],
        ),
        "by_prior_days": table(
            rows,
            "k",
            [
                ("2nd day", lambda r: r["prior_days"] == 1),
                ("3rd day", lambda r: r["prior_days"] == 2),
                ("4th-5th day", lambda r: r["prior_days"] in (3, 4)),
                ("6th+ day", lambda r: r["prior_days"] >= 5),
            ],
        ),
        "same_question_share": float(np.mean([r["same_q"] for r in rows])),
    }
    # Question difficulty alone, same 5 folds: each target predicted by its question's mean first-day accuracy
    # in the training students (all answers), shrunk 10 answers towards the training mean.
    cv_rows = {"constant": [], "question_difficulty": [], "y": []}
    for k in range(5):
        tr, te = sp[f"cv{k}"]
        ok, n = defaultdict(int), defaultdict(int)
        for x in ds.answers:
            if x.student in tr:
                ok[x.question] += x.correct
                n[x.question] += 1
        trt = [r["y"] for r in rows if r["student"] in tr]
        base = float(np.mean(trt))
        overall = sum(ok.values()) / sum(n.values())
        for r in rows:
            if r["student"] in te:
                qd = (ok[r["q"]] + 10 * overall) / (n[r["q"]] + 10)
                cv_rows["constant"].append(base)
                cv_rows["question_difficulty"].append(qd)
                cv_rows["y"].append(r["y"])
    y = np.array(cv_rows["y"])
    out["cv_log_loss_reference"] = {
        k: log_loss(np.clip(np.array(v), 1e-4, 1 - 1e-4), y) for k, v in cv_rows.items() if k != "y"
    }
    qacc = defaultdict(list)
    for x in ds.answers:
        qacc[x.question].append(x.correct)
    accs = sorted(np.mean(v) for v in qacc.values() if len(v) >= 30)
    out["question_accuracy_spread"] = {
        "p10": float(np.percentile(accs, 10)),
        "median": float(np.median(accs)),
        "p90": float(np.percentile(accs, 90)),
        "n_questions": len(accs),
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "diagnostics.json").write_text(json.dumps(out, indent=1))
    L = [
        "# Diagnostics: what the review targets look like without any model (generated by diagnostics.py)\n",
        f"Review targets: {out['n_targets']} (first answer on a later day). Share where the review question is the "
        f"same question as last time: {out['same_question_share']:.1%}.\n",
    ]
    for key, title in (
        ("by_gap", "Right on review, by days since the last day on this skill"),
        ("by_gap_prev_right", "… when the previous day's first answer was right"),
        ("by_gap_prev_wrong", "… when the previous day's first answer was wrong"),
        ("by_gap_single_kc", "… counting only questions tagged with one skill"),
        ("by_prev", "Right on review, by the previous day's first answer"),
        ("by_prior_days", "Right on review, by how many days the skill was practised before"),
    ):
        L += [f"\n## {title}\n", "| group | n | right | 95% CI |", "|---|---|---|---|"]
        for r in out[key]:
            L.append(f"| {r['group']} | {r['n']} | {r['correct']:.3f} | {r['ci'][0]:.3f}–{r['ci'][1]:.3f} |")
    q = out["question_accuracy_spread"]
    L += [
        "\n## How much the question matters\n",
        f"Accuracy per question (questions with 30+ answers, n={q['n_questions']}): 10th percentile {q['p10']:.2f}, "
        f"median {q['median']:.2f}, 90th percentile {q['p90']:.2f}.\n",
        "Same 5 folds, log loss on the review targets:\n",
        f"- constant (training base rate): {out['cv_log_loss_reference']['constant']:.4f}",
        f"- question difficulty only, no memory at all: {out['cv_log_loss_reference']['question_difficulty']:.4f}",
    ]
    (OUT / "DIAGNOSTICS.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
