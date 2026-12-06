"""Mastery rules against an independent, per-skill final exam: FORGET-SE (MASTERY_DATA_SEARCH_BRIEF.md).

DBE-KT22 can only judge a proof by the next few practice answers. FORGET-SE (186 university software-engineering
students, 10 skills, weekly multiple-choice quizzes over a semester, CC BY 4.0) adds a final exam with a pass/fail per
student and skill. So here a proof can be checked against something the rule never saw:
- false proof: the rule proved the skill, the student failed that skill in the final exam;
- missed master: the student passed it in the exam, the rule never proved it.

What the data is, as read from the files (README section 12 has the numbers):
- log_id counts seconds (weekly gaps are ~604,800); gaps within one quiz sitting are seconds to minutes. So `at` is a
  real time line with an arbitrary start, and the gap to the student's previous answer (if under 10 minutes) stands in
  for time on the question.
- Week 1 is a pre-test with one question per skill; each later quiz introduces one skill and revisits earlier ones.
  Skills 6-10 get only 2 questions per student, too few for any rule, so the main table is skills 1-5 (7-11 answers).
- `correct` is a score in 0..1 (multi-select partial credit). Right = 1.0. The 70% rule uses the score itself.
- A student may answer the same question again (a quiz retake). Only the first answer to each question is used.
- The exam gives one pass/fail per skill (it looks like one question per skill: the overall score is the mean of the
  ten), so it is a noisy check, and the pass rate differs a lot between skills (10% to 77%). Lift is therefore also
  reported within skill.
- No hints, attempts or reveals exist, so S2 runs on right/wrong, time, difficulty and repeat misses only.

Item difficulty, expected time and the BKT fit come from the other folds' students (5 folds by student).

The raw files stay outside the repo (~/Downloads/MasteryData/forget_se, a clone of github.com/alyssa-sha/FORGET-SE).
Results hold aggregates only.

Run: .venv/bin/python -m experiments.kt_real_data.forget_se
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

from experiments.knowledge_tracing_study.proof_gates_v2 import gates as G

from . import data as D
from . import mastery_rules as MR
from . import mastery_signals as MS
from .predict import fit_bkt

DEFAULT_DIR = Path.home() / "Downloads" / "MasteryData" / "forget_se"
OUT = Path(__file__).parent / "results"
T0 = datetime(2024, 1, 1, tzinfo=UTC)  # arbitrary start: only gaps matter
SESSION_GAP_S = 600
MAIN_SKILLS = ("1", "2", "3", "4", "5")
N_FOLDS = 5


# ---------------------------------------------------------------- data
def load(root: Path = DEFAULT_DIR) -> dict:
    rows = list(csv.DictReader((root / "forget_se.csv").read_text(encoding="utf-8-sig").splitlines()))
    exam = {r["user_id"]: r for r in csv.DictReader((root / "exam.csv").read_text(encoding="utf-8-sig").splitlines())}
    by_student = defaultdict(list)
    for r in rows:
        by_student[r["user_id"]].append(r)
    answers = []  # (student, skill, qid, t_seconds, score, gap_seconds or None, is_first_on_question)
    retakes = 0
    for sid, rs in by_student.items():
        rs.sort(key=lambda r: int(r["log_id"]))
        seen, prev = set(), None
        for r in rs:
            t = int(r["log_id"])
            gap = t - prev if prev is not None and t - prev <= SESSION_GAP_S else None
            prev = t
            if r["qid"] in seen:
                retakes += 1
                continue
            seen.add(r["qid"])
            answers.append((sid, r["sequence_id"], r["qid"], t, float(r["correct"]), gap))
    sha = hashlib.sha256((root / "forget_se.csv").read_bytes() + (root / "exam.csv").read_bytes()).hexdigest()
    return {"answers": answers, "exam": exam, "rows": len(rows), "retakes": retakes, "sha256": sha,
            "students": len(by_student)}


def fold_of(sid: str) -> int:
    return int(hashlib.sha256(f"forget-se:{sid}".encode()).hexdigest(), 16) % N_FOLDS


def item_stats(answers, students: set[str]):
    p, secs = defaultdict(list), defaultdict(list)
    for sid, _, q, _, sc, gap in answers:
        if sid in students:
            p[q].append(1.0 if sc >= 1.0 else 0.0)
            if gap is not None and sc >= 1.0:
                secs[q].append(gap)
    pc = {q: sum(v) / len(v) for q, v in p.items()}
    med = {q: statistics.median(v) for q, v in secs.items() if len(v) >= 5}
    return pc, med


def band(pc: float | None) -> int:
    """Easy / medium / hard from the other folds' share right (DBE's authored 1-3 scale)."""
    if pc is None:
        return 2
    return 1 if pc >= 0.70 else (2 if pc >= 0.45 else 3)


def events(answers, students, pc, multi: set[str]) -> dict[tuple[str, str], list]:
    out = defaultdict(list)
    for sid, sk, q, t, sc, gap in answers:
        if sid not in students:
            continue
        e = D.Event(student=sid, skill=sk, question=q, at=T0 + timedelta(seconds=t), y=int(sc >= 1.0), hint=False,
                    seconds=float(gap) if gap is not None else None, changed=False,
                    n_options=4, authored=band(pc.get(q)), n_skills=1)
        out[(sid, sk)].append((e, sc))
    return out


# ---------------------------------------------------------------- rules
class MeanScore:
    """The PS's example bar: 70%+ on the problem sets (mean score so far, at least `n` answers)."""

    def __init__(self, cut=0.70, n=3):
        self.cut, self.n, self.s = cut, n, []

    def step_score(self, sc: float) -> bool:
        self.s.append(sc)
        return len(self.s) >= self.n and sum(self.s) / len(self.s) >= self.cut


def rule_factories(bkt):
    s2 = lambda bar, off=(): (lambda: MS.S2(bar, off))  # noqa: E731
    return {
        "completed": ("Completed: answered every quiz question on the skill (the 'completed the course' signal)", None),
        "mean_70": ("70%+ average quiz score, 3+ answers (the PS's example bar)", lambda: MeanScore()),
        "three_in_a_row": ("3 right in a row", lambda: MR.Streak(3)),
        "structural_3of3": ("3 clean right on 3 different questions",
                            lambda: MR.Gate(G.StructuralGate(3, 3, require_distinct_families=True, n_max=10_000))),
        "bkt_095": ("BKT P(known) >= 0.95 (fitted on the other folds)", lambda: MR.BktRule(bkt)),
        "s1_beta": ("S1 Signal-Beta + 2 clean + confirm", lambda: MR.Wrapped("signal_beta")),
        "s4_grid": ("S4 Signal-Grid 1PL + 2 clean + confirm", lambda: MR.Wrapped("signal_grid")),
        "s2_bar0.75_rw": ("S2, bar 0.75, right/wrong only", s2(0.75, MS.SIGNALS)),
        "s2_bar0.80_rw": ("S2, bar 0.80, right/wrong only", s2(0.80, MS.SIGNALS)),
        "s2_bar0.75": ("S2, bar 0.75, time + difficulty + repeat misses (core loop today)", s2(0.75)),
        "s2_bar0.80": ("S2, bar 0.80, time + difficulty + repeat misses (proposed)", s2(0.80)),
        "s2_bar0.85": ("S2, bar 0.85, time + difficulty + repeat misses", s2(0.85)),
        "s2_bar0.80_no_time": ("S2, bar 0.80, time off", s2(0.80, ("use_time",))),
        "s2_bar0.80_no_difficulty": ("S2, bar 0.80, difficulty off", s2(0.80, ("use_difficulty",))),
    }


def replay(stream, factory, med, n_offered: int) -> tuple[int, int]:
    """(answer index of the proof or -1, answers in the stream)."""
    if factory is None:  # completed
        return (len(stream) - 1 if len(stream) >= n_offered else -1), len(stream)
    r = factory()
    for i, (e, sc) in enumerate(stream):
        ok = r.step_score(sc) if isinstance(r, MeanScore) else r.step(e, med)
        if ok:
            return i, len(stream)
    return -1, len(stream)


def final_scores(stream, med) -> dict[str, float]:
    """Continuous end-of-semester measures, for AUC against the exam."""
    out = {"mean_score": float(np.mean([sc for _, sc in stream])),
           "last3_mean": float(np.mean([sc for _, sc in stream[-3:]]))}
    for name, off in (("s2_score", ()), ("s2_score_rw", MS.SIGNALS)):
        r = MS.S2(0.80, off)
        for e, _ in stream:
            r.m.update(MR._sig(MR.CM.Signal, e, "practice", med))
        out[name] = r.m.score()
    return out


# ---------------------------------------------------------------- run
def run(root: Path = DEFAULT_DIR) -> dict:
    d = load(root)
    answers, exam = d["answers"], d["exam"]
    students = sorted({a[0] for a in answers})
    multi = {q for _, _, q, _, sc, _ in answers if 0 < sc < 1}
    per = defaultdict(set)  # questions offered per skill
    for _sid, sk, q, *_ in answers:
        per[sk].add(q)
    n_offered = {sk: len(v) for sk, v in per.items()}
    rows, conts = [], []
    names = None
    for f in range(N_FOLDS):
        test = {s for s in students if fold_of(s) == f}
        train = set(students) - test
        pc, med = item_stats(answers, train)
        med_ev = {q: v for q, v in med.items()}
        tr_streams = events(answers, train, pc, multi)
        bkt = fit_bkt([[e.y for e, _ in v] for v in tr_streams.values()])
        facs = rule_factories(bkt)
        names = list(facs)
        for (sid, sk), stream in events(answers, test, pc, multi).items():
            if sid not in exam:
                continue
            passed = int(exam[sid][f"KC{sk}"])
            for name, (_, fac) in facs.items():
                i, n = replay(stream, fac, med_ev, n_offered[sk])
                rows.append((name, sid, sk, i, n, passed))
            conts.append((sid, sk, passed, final_scores(stream, med_ev)))
    return {"data": d, "rows": rows, "conts": conts, "names": names, "descr": {n: v[0] for n, v in rule_factories(
        None).items()}, "n_offered": n_offered}


def _stats(rs):
    proven = [r for r in rs if r[3] >= 0]
    unproven = [r for r in rs if r[3] < 0]
    passers = [r for r in rs if r[5] == 1]
    prec = np.mean([r[5] for r in proven]) if proven else float("nan")
    base = np.mean([r[5] for r in unproven]) if unproven else float("nan")
    recall = np.mean([r[3] >= 0 for r in passers]) if passers else float("nan")
    # within-skill lift, weighted by proofs per skill
    num = den = 0.0
    for sk in {r[2] for r in rs}:
        a = [r[5] for r in proven if r[2] == sk]
        b = [r[5] for r in unproven if r[2] == sk]
        if a and b:
            num += len(a) * (np.mean(a) - np.mean(b))
            den += len(a)
    return {"pairs": len(rs), "proven": len(proven), "coverage": len(proven) / len(rs) if rs else float("nan"),
            "pass_if_proven": float(prec), "pass_if_unproven": float(base),
            "false_proof": float(1 - prec) if proven else float("nan"),
            "missed_masters": float(1 - recall) if passers else float("nan"),
            "lift_within_skill": num / den if den else float("nan"),
            "answers_to_proof_median": float(np.median([r[3] + 1 for r in proven])) if proven else float("nan")}


def summarise(rows, skills, seed=20261206, B=2000):
    rng = np.random.default_rng(seed)
    out = {}
    by = defaultdict(list)
    for r in rows:
        if r[2] in skills:
            by[r[0]].append(r)
    for name, rs in by.items():
        s = _stats(rs)
        studs = sorted({r[1] for r in rs})
        bys = defaultdict(list)
        for r in rs:
            bys[r[1]].append(r)
        fp, lift = [], []
        for _ in range(B):
            pick = rng.integers(0, len(studs), len(studs))
            sample = [r for j in pick for r in bys[studs[j]]]
            t = _stats(sample)
            fp.append(t["false_proof"])
            lift.append(t["lift_within_skill"])
        s["false_proof_ci"] = [float(np.nanpercentile(fp, 2.5)), float(np.nanpercentile(fp, 97.5))]
        s["lift_ci"] = [float(np.nanpercentile(lift, 2.5)), float(np.nanpercentile(lift, 97.5))]
        out[name] = s
    return out


def auc_within_skill(conts, key, skills):
    tot = w = 0.0
    for sk in skills:
        pos = [c[3][key] for c in conts if c[1] == sk and c[2] == 1]
        neg = [c[3][key] for c in conts if c[1] == sk and c[2] == 0]
        if not pos or not neg:
            continue
        gt = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
        tot += gt
        w += len(pos) * len(neg)
    return tot / w if w else float("nan")


def sanity(d) -> dict:
    """Does the exam relate to the quizzes at all? (If not, no rule can be judged against it.)"""
    st, sm = defaultdict(list), defaultdict(list)
    for sid, sk, _, _, sc, _ in d["answers"]:
        st[(sid, sk)].append(sc)
        sm[sid].append(sc)
    ex = d["exam"]
    ids = [s for s in ex if s in sm]
    r_student = float(np.corrcoef([np.mean(sm[s]) for s in ids],
                                  [float(ex[s]["OverallScorePercentage"]) for s in ids])[0, 1])
    r_skill = {}
    for sk in MAIN_SKILLS:
        ids_k = [s for s in ex if (s, sk) in st]
        r_skill[sk] = float(np.corrcoef([np.mean(st[(s, sk)]) for s in ids_k],
                                        [int(ex[s][f"KC{sk}"]) for s in ids_k])[0, 1])
    M = np.array([[int(ex[s][f"KC{k}"]) for k in range(1, 11)] for s in ex])
    C = np.corrcoef(M.T)
    return {"r_student_quiz_vs_exam": r_student, "r_skill_quiz_vs_exam": r_skill,
            "mean_r_between_exam_skills": float((C.sum() - 10) / 90)}


def write(res, path: Path):
    d = res["data"]
    f = lambda v, fmt: format(v, fmt) if isinstance(v, float) and np.isfinite(v) else "n/a"  # noqa: E731
    L = ["# Mastery rules against an independent final exam, FORGET-SE (generated by forget_se.py)", "",
         f"{d['students']} students, {d['rows']} quiz answers ({d['retakes']} retakes of a question dropped), "
         f"{len(res['data']['exam'])} students with the final exam. Data sha256 {d['sha256'][:12]}.", "",
         "Each (student, skill) is replayed through the semester's quizzes; the rule either proves it or not. "
         "The final exam (pass/fail per skill, never seen by the rule) is the check. "
         "False proof = proven but failed the exam on that skill. "
         "Missed masters = passed the exam, never proven. Lift = exam pass rate of proven minus unproven, "
         "within each skill, weighted by proofs. 95% CIs bootstrap students.", ""]
    for title, skills in (("Skills 1-5 (7 to 11 quiz answers each): the main test", MAIN_SKILLS),
                          ("All 10 skills (skills 6-10 have 2 answers, so most rules cannot prove them)",
                           tuple(str(k) for k in range(1, 11)))):
        s = summarise(res["rows"], skills)
        L += [f"## {title}", "",
              "| rule | pairs | proven | answers to proof (median) | exam pass if proven | exam pass if not proven "
              "| false proofs [95% CI] | missed masters | lift within skill [95% CI] |",
              "|---|---|---|---|---|---|---|---|---|"]
        for n in res["names"]:
            r = s[n]
            L.append(f"| {res['descr'][n]} | {r['pairs']} | {f(r['coverage'], '.1%')} | "
                     f"{f(r['answers_to_proof_median'], '.0f')} | {f(r['pass_if_proven'], '.3f')} | "
                     f"{f(r['pass_if_unproven'], '.3f')} | {f(r['false_proof'], '.1%')} "
                     f"[{f(r['false_proof_ci'][0], '.1%')}, {f(r['false_proof_ci'][1], '.1%')}] | "
                     f"{f(r['missed_masters'], '.1%')} | {f(r['lift_within_skill'], '+.3f')} "
                     f"[{f(r['lift_ci'][0], '+.3f')}, {f(r['lift_ci'][1], '+.3f')}] |")
        L.append("")
        res.setdefault("summary", {})[title] = s
    L += ["## How well end-of-semester scores rank the exam result (AUC within skill, skills 1-5)", "",
          "| measure | AUC |", "|---|---|"]
    aucs = {}
    for key, lab in (("mean_score", "mean quiz score"), ("last3_mean", "mean of the last 3 quiz scores"),
                     ("s2_score", "S2 score, time + difficulty + repeat misses"),
                     ("s2_score_rw", "S2 score, right/wrong only")):
        aucs[key] = auc_within_skill(res["conts"], key, MAIN_SKILLS)
        L.append(f"| {lab} | {f(aucs[key], '.3f')} |")
    L.append("")
    pass_rates = {sk: float(np.mean([c[2] for c in res["conts"] if c[1] == sk])) for sk in sorted(
        {c[1] for c in res["conts"]}, key=int)}
    L += ["## Exam pass rate per skill (students with quiz answers on it)", "",
          "| skill | " + " | ".join(pass_rates) + " |", "|---|" + "---|" * len(pass_rates),
          "| pass | " + " | ".join(f"{v:.2f}" for v in pass_rates.values()) + " |", ""]
    sn = sanity(d)
    L += ["## Is the exam a usable check? No", "",
          "- A student's mean over all quizzes against their overall exam score: "
          f"r = {sn['r_student_quiz_vs_exam']:.2f} ({len(d['exam'])} students). "
          "In most courses this is well above 0.3.",
          "- Per skill, quiz mean against that skill's exam result: "
          + ", ".join(f"skill {k} r = {v:.2f}" for k, v in sn["r_skill_quiz_vs_exam"].items()) + ".",
          f"- Exam results on different skills barely agree with each other: mean r = "
          f"{sn['mean_r_between_exam_skills']:.2f}. Each skill seems to be one exam question.",
          "- Every end-of-semester score ranks the exam result at AUC 0.55 to 0.57, close to chance.", "",
          "So the exam is mostly noise relative to the quizzes, or the quiz and exam files do not identify the same "
          "students (the files cannot show which). Either way, no rule can be judged against it: every rule's "
          "false-proof rate is 33% to 50% with wide, overlapping intervals, and \"completed\" looks as good as any "
          "rule. These tables must not be used to choose a mastery rule or bar.", ""]
    path.write_text("\n".join(L) + "\n")
    return {"summary": res["summary"], "auc": aucs, "pass_rates": pass_rates, "sha256": d["sha256"], "sanity": sn}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_DIR)
    a = ap.parse_args(argv)
    res = run(a.root)
    OUT.mkdir(exist_ok=True)
    js = write(res, OUT / "FORGET_SE.md")
    (OUT / "forget_se.json").write_text(json.dumps(js, indent=1, default=lambda x: None))
    print((OUT / "FORGET_SE.md").read_text())


if __name__ == "__main__":
    main()
