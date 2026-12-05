# XES3G5M cold start: summary (5 Dec 2026)

Real learners. Lower Brier is better. Full tables: [results/RESULTS.md](results/RESULTS.md); numbers: [results/results.json](results/results.json).

## Data and set-up

- **XES3G5M** question level (NeurIPS 2023 datasets track): primary-school maths, 5,549,184 first answers,
  18,066 learners, 7,651 questions, 798 knowledge concepts (kc). Raw archive outside the repo (sha256 `62d145bd…`).
- **Splits.** Fit learners: 80% of the train file (item calibration, pooled weights). Development: the other 20% (one
  tuning choice). Test: the dataset's own test file, 3,613 learners never used for fitting. 20% of questions are
  held out of calibration as "new items".
- **Scored:** each (learner, kc)'s first 21 answers, every model predicting before it sees the answer.
  Item difficulty from a joint 1PL fit with guess floors (1/options for MCQ, 0.02 open), as `core_loop/fastk.py`.
- **Models:** item difficulty only; Fast-K (the core loop's, matched by test); Laplace and 41-point grid 1PL
  Bayesian IRT; both with a learner prior (a new skill starts at the learner's ability on other skills);
  Fast-K with the same learner prior; pooled BKT; pooled PFA; pooled LKT (PFA plus recency and learner-wide counts).
  Pooled weights are fitted once on 3,000 fit learners and then frozen.

## Results

**A. Known questions, 877,365 test answers** (Brier; difference vs Fast-K with 95% learner-bootstrap interval)

| Model | 1st answer on skill | 2nd | 5th | 6th-10th | All (k 0-20) | vs Fast-K | AUC |
|---|---:|---:|---:|---:|---:|---|---:|
| **LKT, pooled** | 0.1374 | **0.1263** | **0.1181** | **0.1146** | **0.1284** | −0.0132 [−0.0139, −0.0126] | **0.801** |
| Grid 1PL + learner prior | **0.1367** | 0.1269 | 0.1200 | 0.1176 | 0.1290 | −0.0126 [−0.0132, −0.0120] | 0.799 |
| Laplace 1PL + learner prior | 0.1367 | 0.1269 | 0.1200 | 0.1175 | 0.1290 | −0.0126 [−0.0133, −0.0120] | 0.799 |
| Fast-K + learner prior | 0.1370 | 0.1271 | 0.1208 | 0.1183 | 0.1295 | −0.0122 [−0.0128, −0.0115] | 0.799 |
| PFA, pooled | 0.1521 | 0.1375 | 0.1279 | 0.1235 | 0.1406 | −0.0011 [−0.0013, −0.0009] | 0.746 |
| Fast-K (core loop today) | 0.1537 | 0.1388 | 0.1280 | 0.1235 | 0.1416 | — | 0.746 |
| Grid 1PL (no learner prior) | 0.1548 | 0.1406 | 0.1278 | 0.1228 | 0.1425 | +0.0009 [+0.0008, +0.0010] | 0.745 |
| Laplace 1PL (no learner prior) | 0.1547 | 0.1406 | 0.1281 | 0.1231 | 0.1426 | +0.0009 [+0.0008, +0.0011] | 0.746 |
| Item difficulty only | 0.1537 | 0.1457 | 0.1401 | 0.1372 | 0.1476 | +0.0060 | 0.718 |
| BKT, pooled | 0.1736 | 0.1533 | 0.1417 | 0.1399 | 0.1586 | +0.0170 | 0.616 |

**A2. Brand-new learners only** (fewer than 10 answers in total, 29,924 answers): gains shrink. Fast-K + learner
prior −0.0043, 1PL + learner prior −0.0041, LKT −0.0025, PFA −0.0008 vs Fast-K 0.1584; BKT +0.0269.

**B. New questions, 225,146 test answers.** Difficulty source vs how good it is, and LKT's Brier with it:

| Difficulty for a new question | RMSE vs fitted | Corr. | LKT | Fast-K | Grid 1PL + learner prior |
|---|---:|---:|---:|---:|---:|
| 0 (neutral) | 1.71 | — | 0.1669 | 0.2069 | 0.1691 |
| Mean of all questions | 1.16 | 0 | 0.1435 | 0.1558 | 0.1464 |
| Mean of its kc | 1.14 | 0.23 | 0.1447 | 0.1591 | 0.1471 |
| Question-text embedding (ridge) | 1.18 | 0.16 | 0.1431 | 0.1575 | 0.1471 |
| Embedding + kc mean | 1.12 | 0.25 | **0.1426** | 0.1561 | 0.1456 |
| Fitted from real answers (reference) | 0 | 1 | 0.1249 | 0.1387 | 0.1257 |

## What it says

1. **LKT with pooled weights is the best opener** on real data: best overall, best from the 2nd answer on a
   skill, and best on new questions. Its weights are fitted once on other learners, so it does not need the
   new learner's data; that answers "LKT cannot open on day one", if pooled weights transfer to Funda.
2. **Bayesian 1PL on its own does not fix cold start.** Plain Laplace or grid 1PL is level with Fast-K
   (slightly worse). What helps is **carrying the learner's ability across skills**: the same 1PL (or Fast-K) with
   a learner prior closes almost all of the gap to LKT and is best on a skill's very first answer.
3. **A truly new learner is hard for every model.** With under 10 answers in total, the best gain is about
   0.004 Brier. Item difficulty does most of the work there.
4. **New questions:** never start them at difficulty 0 (questions here are mostly easy). The text-and-kc prior is
   only slightly better than the bank average (corr 0.25). Calibration from real answers is worth far more
   (LKT 0.1426 → 0.1249). LKT is the most robust to a wrong difficulty.
5. **BKT is the worst** and should not be an opener.

## Limits

Primary-school maths in one product; Funda's learners and questions differ, so pooled weights must be refitted or
checked on Funda data. One split and one fit sample (3,000 learners). LKT's features were chosen once, not
searched. This is prediction, not routing: which questions a picker chooses was not tested, nor was the
LKT-to-IRT switch rule.
