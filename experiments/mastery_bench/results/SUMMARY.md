# Mastery rules across 4 real datasets and our simulator (6 Dec)

Per-dataset reports: DBE.md, CODEBENCH.md, KDDCUP.md, EDNET.md, SIM.md (same folder). Raw data stays outside the repo.

## What each source can test

| Source | Students | Signals | Independent check | Weak spots |
|---|---|---|---|---|
| DBE-KT22 (databases course, MCQ) | 1,261 | hint yes/no, time, answer changed | none (held up only) | 2 questions per skill median |
| CodeBench (CS1 Python, 4 semesters) | 748 | attempts (submissions), time | real proctored exam per topic (TP n); final exam for Advanced | exam is one sitting; final mostly maps to overall score |
| KDD Cup 2010 Bridge to Algebra | 342 (6% sample) | hint count, attempts, time | none | tutor stopped practice when its own BKT said mastered (favours BKT) |
| EdNet KT4 (TOEIC prep) | 509 (1% sample) | time, resources, answer changed | none | not STEM; median 4 answers per tag |
| Our simulator (4x-durable learners) | 300 x 3 seeds | hints, attempts, time | true mastery known | our own model; S2 was picked in our earlier simulator work |

"Held up" = share right on the next 3 new questions after the proof. "Likely false" = share of proofs where that next-3 score was below 2 of 3.

## Level 1: Proven

| Rule | DBE held up / likely false / coverage | KDD held up / likely false / coverage | CodeBench held up / likely false | CodeBench exam: false proofs / missed masters / lift in topic | Sim false proofs / masters caught |
|---|---|---|---|---|---|
| Completed (PS anti-pattern) | 0.711 / 7.1% / 88% | 0.815 / 14.1% / 64% | 0.576 / 37.0% | 14.9% / 37.2% / +0.160 | n/a |
| 70%+ right, 3+ answers | 0.845 / 7.7% / 80% | 0.888 / 6.2% / 85% | 0.695 / 25.4% | 18.4% / 46.7% / +0.076 | n/a |
| 3 right in a row | 0.844 / 7.9% / 76% | 0.869 / 8.1% / 93% | 0.665 / 28.9% | 18.2% / 25.1% / +0.123 | n/a |
| BKT 0.95 | 0.855 / 6.8% / 24% | 0.914 / 3.8% / 54% | 0.743 / 17.9% | 17.1% / 64.6% / +0.076 | n/a |
| S2 bar 0.75 (core today) | 0.861 / 7.5% / 44% * | 0.863 / 8.5% / 92% | 0.706 / 24.1% | 17.8% / 48.2% / +0.071 | 1.9% / 90.6% |
| S2 bar 0.80 | 0.872 / 6.4% / 35% * | 0.871 / 7.6% / 85% | 0.753 / 18.4% | 18.1% / 64.7% / +0.050 | 1.2% / 87.4% |
| **B1PL 0.80, every signal** | **0.899 / 3.3% / 34%** | **0.902 / 4.8% / 59%** | **0.793 / 13.7%** | 17.4% / 76.8% / +0.073 | 6.0% / 93.2% |
| B1PL 0.90, every signal | 0.895 / 3.0% / 22% | 0.909 / 4.3% / 43% | 0.826 / 8.6% | 17.1% / 86.2% / +0.066 | 3.9% / 93.8% |
| B1PL 0.80, right/wrong + difficulty | 0.892 / 4.0% / 41% | 0.848 / 10.3% / 85% | 0.638 / 32.1% | 17.6% / **11.7%** / **+0.278** | 8.2% / 92.3% |

\* DBE S2 rows use DBE's authored difficulty (the product feeds S2 authored difficulty). With difficulty
taken from calibrated b instead, S2 drops to 0.827 / 9.6% / 32% (bar 0.75). KDD, CodeBench and EdNet have
no authored difficulty, so S2 there runs on calibrated b and may be understated by about that much.

EdNet (Proven): S2 0.80 held up 0.750 / 16.1% likely false / 37% coverage; B1PL 0.80 proved only 0.6% of
streams (see "what broke" below), so it has no usable row there.

### Which signals earn their place (B1PL, one switched off at a time)

| Signal | Evidence | Verdict |
|---|---|---|
| Attempts (retries) | KDD: off -> likely false 4.8% to 9.3%. CodeBench: on -> proves 22% of topics instead of 81%, exam false proofs unchanged (17.4% vs 17.3%) | Keep for MCQ and short answers; far too harsh for code, where several submissions are normal (only 57% of first submissions pass) |
| Hint count | KDD and DBE: off -> no change (hints used on 4% of KDD steps) | Keep (cheap, matches the PS), but it is not what makes the score work in this data |
| Time | DBE: off -> likely false 3.3% to 3.9%. CodeBench: off -> misses fewer masters (69.7% vs 76.8%) at the same false-proof rate | Small help on MCQ; hurts on code. Keep for MCQ only |
| Answer changed | DBE: no change. EdNet: off -> more proofs, wide CIs | Track, small weight |
| Resources read | EdNet: explanation opened after nearly every answer (79% of answers), so the 0.8 discount blocked almost every proof | Counted wrongly: must count only material opened before answering (lecture, worked example), not reviewing the solution afterwards |
| Difficulty (calibrated b) | DBE: B1PL with authored difficulty only falls to 0.852 / 5.2% (below S2) | B1PL needs calibrated b; the core loop already calibrates nightly |

## Level 2: Advanced proven (B1PL only; S2 has no second level)

Rule: the same posterior judged at the topic's hard band (top third of item b), plus 2 unaided right
answers on hard items, plus 1 timed hard pass in the app (CodeBench counts its proctored exams as timed; the
others have no timed mode).

| Source | Proven that reach Advanced | Next 3 hard answers: Advanced vs Proven only | Independent check |
|---|---|---|---|
| DBE | 54% | 0.742 vs 0.524 | none |
| KDD | 78% | 0.865 vs 0.520 | none |
| CodeBench | 66% | 0.686 vs 0.352 | final exam pass 0.477 (n 65) vs 0.333 (n 30), mostly overall score |
| EdNet | 51% (42 of 83) | 0.830 vs 0.678 | none |
| Sim | 29% (0.80), 24% (0.90) | hard truth 0.800 vs 0.728 at proof | Advanced false (hard truth < 0.70): 14.6% at 0.80, 10.4% at 0.90 |

Caution: Advanced is measured later in the stream than Proven-only, so the real-data gap is partly selection.
The simulator, where truth is known, says Advanced at tau 0.80 is wrong 1 time in 7; at 0.90, 1 in 10.

## Recommendation

**Use B1PL (Bayesian 1PL on the picker's IRT scale) for both levels**, with three fixes before it replaces S2 in core:

1. Retries: keep the 0.5 per extra attempt for MCQ and short answers; for code and long answers use a soft discount
   (to be tuned on CodeBench).
2. Resources: discount only lessons or worked examples opened on the topic before answering; reviewing a solution
   after answering does not count.
3. Advanced proven: tau 0.90 at the hard band, plus 2 hard unaided passes and 1 timed hard pass.

Then rerun CodeBench, EdNet (larger sample) and the simulator. Ship if B1PL keeps its lower likely-false rate on DBE
and KDD and stops missing CodeBench masters. If it does not, keep S2 at bar 0.80 for Proven and the rule-based
Advanced level that v2-final already has.

Why B1PL: it gave the lowest likely-false rate on every real dataset where it could prove at all (DBE 3.3% vs 6.4%
for S2 0.80 on equal footing; KDD 4.8% vs 7.6%; CodeBench 13.7% vs 18.4%). It sits on the same scale as the
question picker, and judging the same posterior at the hard band gives the second level for free.

Against it: the simulator favours S2 (1.2% vs 6.0% false proofs), though S2 was picked in that simulator. On the
only real exam (CodeBench), every rule is wrong about 1 time in 6 and none beats the others on false proofs; what
differs is how many masters each misses. There, the full-signal B1PL misses the most and the right/wrong B1PL ranks
students best.
