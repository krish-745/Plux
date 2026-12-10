# Plux deck: fact sheet (research pass, 9 Dec 2026)

Tags: **VERIFIED** = raw data, result file or code confirms it · **REPORT-ONLY** = only a report/doc says so (raw not in any repo) · **CONFLICT** = sources disagree (both given) · **MISSING** = the team expects it, nothing found.

Path shorthands: `SUB` = <submission repo> · `FI` = <funda-interiit> · `V2` = ~/funda-v2-demo · `CLF` = SUB/prototype/backend/experiments/core_loop_final · `REPORT` = SUB/report/5709_endterm_report.pdf (page = PDF page, 21 total).

**WhatsApp "experiment numbers" md: MISSING.** Searched ~/Downloads, ~/Desktop, ~/Documents, the three repos (Spotlight + rg), and the WhatsApp containers. No md file has FSRS-7 + IRT + CP-SAT with numbers. Nearest: `~/Desktop/Musings/demo_ideation.md` (the meeting notes that list the topics; it says "Speaker 1: saare experiments ke numbers bhejna", so it may not have been sent yet). The real numbers live in `CLF/FSRS7_REPORT.md`, `CLF/IRT_REPORT.md` and `FI/report-src/ALPHAS.md` (the team's own fact-check of the report figures, 6 Dec).

---

## 1. User research

### Interviews
| Fact | Value | Source | Tag |
|---|---|---|---|
| Interviews | 30 (20 eng, 6 science, 4 other) | `FI/ops/insights/interviews-coded-30.json` (30 records); `~/Downloads/funda_interview_coded_records.md` (R01–R30); raw transcripts: `~/Downloads/Interview Transcripts.md` (~20 sessions) + `~/Downloads/wispr_interviews/.../01_all_transcripts/` (10) | VERIFIED |
| All 1:1? | Not recorded anywhere. Round 1 has at least one session where a second person joins (Interview Transcripts.md ~L527) | transcripts | MISSING (don't claim "all 1:1") |
| Made a plan / dropped or cut / restarted | 27 / 21 (14 full + 7 partial) / 17 of 30 | coded JSON | VERIFIED |
| Abandoned a planner app | report: 12. JSON: 10 strict (Notion, Trello, Todoist, Habitica, cloud planner), 15 broad | REPORT p3; coded JSON | CONFLICT |
| Offered a friend intro or more time | 18 of 30 (9 + 9) | coded JSON | VERIFIED |
| Paid for study material | 16 of 30; median ₹475 among payers; max ₹2,500 | coded JSON | VERIFIED |
| Themes | disrupted plan 21, timed practice 17, competing goals 13, active recall 13, avoiding practice 9, started late 8, foundation gap 7 | coded JSON | VERIFIED |
| Did timed practice | 18 yes, 1 partial, 11 no (report: "18 some, 11 none") | coded JSON | CONFLICT (minor) |
| Dropped ≥1 tool / dropped an AI tool | 22 / 3 of 30 | coded JSON | VERIFIED |
| Days of prep before exam | ≤7 days for 16 of 30; median 7 | coded JSON | VERIFIED |

**Quotes** (verbatim, from `~/Downloads/Interview Transcripts.md`; anonymous). Caution: the survey summary PDF says "We kept no quotes and no names". If you use quotes, reword that claim (e.g. "quotes kept anonymous").
| Quote | Line |
|---|---|
| "so why would I practise DSA now?" | ~L85 |
| "I just thought I'd get a software job" | ~L360 |
| "I realised that it was not for me." | ~L436 |
| "I'm hoping for the best." | ~L589 |
| "I have not enrolled in some paid course yet." | ~L552 |
Do NOT open `wispr_interviews/02_ids/` (identifying data).

### Survey (n = 92 consenting of 97; one institute; early Dec 2026)
Raw response file is not in any repo, so `FI/evals/survey_counts.py` can't be re-run. Counts are internally consistent (Q9 43+27+22 = 92; Q15 34+30 = 64). Source for all rows: `FI/ops/insights/I-508-student-survey-counts.md` + `SUB/data/survey_summary.pdf`. **Tag for all: REPORT-ONLY.**

| Question | Value (of 92) |
|---|---|
| Year 1 / 2 / 3 / 4 (Q1) | 15 / 33 / 36 / 6 |
| Programme | CS 31, Chemical 17, AI&DS 10, Electronics 9 |
| Main goal (Q5) | software/IT 29, AI/ML/data 19, then 10 / 7 / 7 / 5 / 5 |
| Changed main goal (Q9) | 49 (27 once, 22 twice+), 43 never |
| Dropped a study plan last sem (Q15) | 64 (34 once, 30 twice+) |
| No mock/timed set in 3 months (Q16) | 58 |
| Study <10 h/week; ≤2 h (Q14) | 75; 25 |
| Study tools (Q21) | AI chat 72, YouTube 63, coding sites 39, textbooks 36, seniors' notes 20, coaching 7 |
| Never took an online course | 72 |
| Best grades in the subject they care about (Q11) | 38 (22 better elsewhere, 17 not good at any) |
| Would follow interest despite weak grades (4–5/5) | 57 |
| Last open elective picked for easy grading / interest / goal (Q19) | 33 / 10 / 9 |
| Unsure of minor rules / not eligible (Q18) | 26 / 15 |
| Goal confidence 4–5 of 5 / 1 of 5 | 61 / 9 |
| Format wanted: practice problems / notes / lectures | 39 / 36 / 31 |

**Gamified survey: MISSING.** No gamified form/site, no started-vs-finished, completion or time-to-complete data. The only spec is `FI/ops/tasks/T036-quantitative-survey.md` ("about 4 minutes, 22 questions"), a design target, not a measurement. The meeting notes list "vibe-code the gamified survey site and screenshot it" as a to-do, so the gamified site may not exist yet. Ignore the "₹99, a survey of 60" and "poll of 25" copy in `SUB/prototype/frontend/src/scenes/stock.ts` L238/L249: it has no source.

---

## 2. Data and knowledge base
Raw counts: `SUB/prototype/backend/kg/releases/bank_v62.json` and `SUB/prototype/seed_data/kg/<graph>/`.

### Question bank v62 and gates
| Fact | Value | Source | Tag |
|---|---|---|---|
| Questions | **17,147** | bank_v62.json | VERIFIED |
| Machine-checked key / only proposed | **12,772 (74.5%)** / 4,375 | bank_v62.json tiers | VERIFIED. The team's "~10,000 machine-checked" undersells it |
| G1 shape | 15,544 pass / 1,603 fail | gates.G1 | VERIFIED |
| G3 two blind solvers agree with key | 2,449 / 12 | gates.G3 | VERIFIED |
| G4 generated answer recomputed by code | 10,334 / 647 (no receipt) | gates.G4 | VERIFIED |
| Checked by source | generated 10,960/10,981 · derived 1,482/1,635 · past papers **306/3,268** · tutorial 21/507 · assignment 3/756 | bank_v62 | VERIFIED |
| Past papers with no exam year | 1,141 (was 1,282 at v35) | seed join | VERIFIED |
| Notes | report "4,987"; raw seed has 7,198 unique notes (the report's own graph table also sums to 7,198) | seed kg_notes | CONFLICT |
| "As of 3 Dec" | v60–v62 aren't committed; v59 committed 5 Dec | FI git log | CONFLICT (minor) |

### Human review: the team's "~6,000 by 2 product owners" claim
| Claim | What the raw files show | Tag |
|---|---|---|
| ~6,000 human-reviewed | **0 human-labelled bank items in either repo.** `FI/evals/labels/ratings/` holds only a .gitignore (ratings kept local). The reviewer roster is tech-pm + product-lead (`FI/evals/labels/review/sets.json`). The review-page screenshot shows "Answer keys 5,456 / 6,166"; 6,166 = linked graph questions (FI docs). That's probably the source of "~6,000", but no ratings file backs it | **MISSING** (ask the team to export the local ratings DB; if they show ~5,456 verdicts, it becomes VERIFIED) |
| 1,330 verdicts (714 gated + 429 queue + 187 audit); 494 drafts → 406 ship / 88 reject; 145/150 two-rater agreement | `SUB/.../kg/audit/sheet.csv` has 187 rows, all label columns blank; t230 review files are all "pending"; `kg/audit/REPORT.md` says 0 paired labels | MISSING / CONFLICT |
| Links judged sensible of 50: CSE 45, AI&DS 49, Econ 41, ME 38 (Fig 5) | `FI/kg/gates/g_edge_{cse,aids,me,econ}.csv`: 48/49/48/48 (193/200), all above the bar. These are an **agent's** first pass, not human | CONFLICT |
| "7,496 judged twice, κ = −0.004" (draft 15) | only in `FI/report-src/ALPHAS.md`, which says it isn't committed | MISSING. Don't use |
| Real agreement evidence | `FI/kg/cs/keys.json`: 1,053 keys, 905 agreed by two LLM solvers; G3 2,449 / 12 | VERIFIED (machine, not human) |
Safe slide wording: "17,147 questions; 12,772 with a machine-checked key; every past-paper key disagreement goes to a person (12 did)". Use the human-review number only if the team can export the ratings.

### Graph size (`SUB/prototype/seed_data/kg/`)
| Graph | Skills | Questions | Notes | Resources | Courses | Edges | Tag |
|---|---|---|---|---|---|---|---|
| common | 412 | 3,316 | 1,785 | 59 | 87 | 8,216 | VERIFIED |
| Computer Science | 1,820 | 10,165 | 2,069 | 15,007 | 318 | 59,484 (raw 59,596) | CONFLICT on edges |
| Mechanical | 1,019 | 1,580 | 2,706 | 295 | 47 | 8,832 | VERIFIED |
| Economics | 1,091 | 1,290 | 596 | 161 | 52 | 5,170 | VERIFIED |
| Founder | 72 | 542 | 0 | 455 | 37 | 2,005 | VERIFIED |
| Design | 83 | 620 | 5 | 681 | 25 | 2,789 | VERIFIED |
| Civil services | 80 | 221 | 37 | 526 | 26 | 1,970 | VERIFIED |
| **Total** | **4,577** | **17,734** | **7,198** | 17,184 | 592* | **88,578 (raw)** | VERIFIED (sums; *courses shared across graphs, so not unique) |
- Programmes in depth: 4 (CSE 129 catalogue courses, AI&DS 126, ME 111, Econ 108): VERIFIED (program.json). Notes/papers per programme (30/29, 30/30, 29/27, 24/21): REPORT-ONLY.
- **Three levels**: course → topic → skill (mastery lives on skills): `SUB/prototype/backend/kg/SCHEMA.md` L3, L8. 473 topics + 29 areas. VERIFIED. (146 topic→area edges in CS break the "topic holds only skills" rule; minor.)
- **Weighted goal links**: goal `needs` skill weights take 4 values {0.2, 0.4, 0.7, 1.0}; CS counts 187 / 666 / 337 / 527. Question/note `tests`/`covers` weights ∈ [0,1], sum ≤ 1 per item. VERIFIED.
- 6 typed edge kinds (part_of, requires, tests, covers, needs, derived_from): data report p2.
- "Catalogue lacks prerequisites for 92 of 217 courses": 217 course files carry L-T-P-C and none has a prerequisite field, but the 92 can't be reproduced. REPORT-ONLY.

### Sourcing and licences
| Fact | Value | Source | Tag |
|---|---|---|---|
| Source registry | 321 rows: proprietary 178, unknown 27, MIT 18, CC-BY-4.0 17, Apache-2.0 15, CC-BY-NC-SA 12, CC-BY-SA 9, others 45 | `SUB/prototype/seed_data/seed/sources/collections.csv`, `FI/data/sources.csv` | VERIFIED |
| `SUB/data/sources.csv` (the file the submission points to) | **509 rows**, different schema (CC-BY-NC-SA 107, "ours" 79, link_only 36…) | SUB | CONFLICT with "321" |
| Archive: 231,682 files hashed; 2,317 manifest hashes; 83,685 external records, 10,290 connected | — | `FI/docs/data-completeness-report.md` only | REPORT-ONLY |
| "Signed consent for academic content" | **none found**. Only survey consent (92 of 97) and one "approver's consent" row (SRC-RULES-O). The meeting notes list "get the consent document signed" as a to-do | — | MISSING |
| Open-licensed external | 60+ external corpora (cp-algorithms, d2l, MDN, HF courses…) | `SUB/data/knowledge_base/learning_resources/external/` | VERIFIED (files) |

### Data quality over time: develop → measure → improve (chart-ready)
Source: `SUB/prototype/backend/kg/releases/bank_vN.json`, dates from `FI` git log. **VERIFIED.**
| Ver | Date (IST) | Items | Machine-checked | Share | G1 fail | G3 pass/fail |
|---|---|---|---|---|---|---|
| v1 | 1 Dec 03:50 | 7,588 | 1,074 | 14.2% | 2,429 | not built |
| v10 | 1 Dec 04:47 | 7,705 | 2,300 | 29.8% | 2,076 | 1,119 / 3 |
| v20 | 1 Dec 07:36 | 8,497 | 4,032 | 47.5% | 2,076 | 2,060 / 9 |
| v30 | 1 Dec 16:01 | 9,978 | 5,513 | 55.3% | 2,076 | 2,060 / 9 |
| v38 | 2 Dec 01:06 | 11,129 | 6,733 | 60.5% | 2,060 | 2,249 / 13 |
| v40 | 3 Dec 00:55 | 11,741 | 7,345 | 62.6% | 2,060 | 2,249 / 13 |
| v50 | 3 Dec 08:32 | 15,679 | 11,283 | 72.0% | 2,029 | 2,248 / 13 |
| v53 | 4 Dec 17:26 | 16,648 | 12,280 | 73.8% | 1,930 | 2,276 / 12 |
| v58 | 4 Dec 23:04 | 16,648 | 12,280 | 73.8% | 1,603 | 2,276 / 12 |
| v62 | ~6 Dec | 17,147 | 12,772 | 74.5% | 1,603 | 2,449 / 12 |
Headline: **14% → 75% machine-checked in 62 releases over 5 days, while the bank grew 7.6k → 17.1k.** Shape failures fell 2,429 → 1,603.
Earlier baseline (`FI/ops/insights/I-404-cse-data-quality.md`, 13 Nov, CSE only): 1,586 notes, 3,433 questions, none checked; core skills with a question 59%, with a note 30%; electives 9% / 3%. REPORT-ONLY.

### Transcript reading (OCR)
`FI/evals/t205/results/RESULTS.md` §2, **VERIFIED**: clean PDF 100%, phone photo 100%, dust 100, EXIF turn 100, upside down 100, very dark 99, sideways left 87.5, sideways right 83, heavy blur 27.5, 600 px JPEG30 **21.4** (the PDF image says 21.4; pdftotext reads it as "2.4"). These are made-up transcripts. Real receipts (CORD): items 71% / 50%, prices 93% / 79%; sideways 33%. The report leaves those out.

### Synthetic profiles (`SUB/data/student_profiles.json`)
169 profiles, all synthetic (VERIFIED). Goals: software 48, AI 21, higher studies 19, civil services 16, quant 13, finance 12, designer 12, startup 12, product 8, undecided 3, data 2, robotics 1, medical PG 1 (VERIFIED). Goal change 23, backlogs 11, no CGPA 28, outside the 4 programmes 65 (VERIFIED). "31 claims beat tested level", "19 near cut-off": tag file not in the repo → MISSING.

---

## 3. Engine

### 3a. Spaced review: FSRS-6 vs FSRS-7 (real data)
Dataset: **DBE-KT22** (arXiv 2208.12651; undergrad databases course, Australia, 2019–22). 1,261 students, 158,389 answers, 10,498 student-skill cards, **12,345 review predictions**. 5-fold CV grouped by student + a year split (train 2019–20, test 2021–22). Source: `CLF/FSRS7_REPORT.md` §2–4. Raw study folder `experiments/fsrs_real_data/` is **not in any repo** (the licence forbids redistribution), so tag = **REPORT-ONLY** (the team's experiment report). The FSRS-7 port itself is VERIFIED: it matches the fsrs-rs golden values to 1e-11 (`CLF/fsrs7.py`, tests/test_fsrs7.py).

Chart series (log loss, lower is better):
| Model | Weights | Same-day | 5-fold LL | Year-split LL | AUC | ECE |
|---|---|---|---|---|---|---|
| Old review ladder | fixed | no | 0.6450 | 0.6444 | 0.473 | 0.165 |
| FSRS-6 | standard | no | 0.5996 | 0.5937 | 0.505 | 0.092 |
| FSRS-6 | standard | yes | 0.5811 | 0.5729 | 0.536 | 0.080 |
| FSRS-6 | tuned (all 19) | yes | 0.5598 | 0.5542 | 0.561 | 0.053 |
| FSRS-7 | standard | no | 0.5687 | 0.5596 | 0.554 | 0.070 |
| **FSRS-7 (shipped)** | **standard** | **yes** | **0.5508** | **0.5391** | **0.586** | **0.053** |
| FSRS-7 | tuned | yes | 0.5249 | 0.5203 | 0.627 | 0.007 |
| Flat guess (baseline) | — | — | **0.5442** | 0.5404 | 0.478 | 0.000 |
| Question difficulty only | — | — | 0.4474 | — | — | — |

Head-to-head (Δ log loss, 95% CI by student bootstrap): FSRS-7 std − FSRS-6 std = **−0.031 [−0.036, −0.026]** (year split −0.034); FSRS-7 tuned − FSRS-6 tuned = −0.038 [−0.044, −0.032]; same-day answers = −0.018 (wins 5 of 5 folds); FSRS-6 − ladder = −0.045.

- **Careful:** the shipped FSRS-7 (0.5508) is *worse* than a flat guess (0.5442). Report Fig 17 draws the flat-guess line just off its 0.55 axis. Safe claim: "FSRS-7 beats FSRS-6 by 0.031 log loss and our old ladder by 0.094". Don't say "FSRS-7 predicts recall well".
- Why: DBE-KT22 students barely forget. Accuracy rises with the gap: 1 day 0.741 → 31+ days 0.800. Tuned weights try to switch forgetting off (recall after 30 days only 0.023 below day 1), so the nightly guard (needs ≥0.05) refused them. Good "guardrail worked" story.
- Nightly refit gates (`CLF/config.py`): ≥1,000 reviews, 25% held out, margin 0.002, min forgetting 0.05, runs after 03:00 IST. 31 of 34 weights tuned. VERIFIED (code).

### 3b. Retention curves ("good vs weak student")
This is **one simulated card** under the shipped FSRS-7 default weights, review at 90% recall. It is not real students. I recomputed it with `CLF/fsrs7.py` (script: /tmp/plux/scripts/curves.py); it matches REPORT Fig 18 (p14). **VERIFIED.**

Reviews: good = Good at day 4.8 and 30.9 (2 reviews in 120 days). Weak = Again at day 30.9, then reviews at 31.0, 31.8, 34.0, 39.0, 49.3, 69.4, 107.3 (gaps restart short and grow).

| Day | Good every review (% recall) | One Again at day 31 | Never reviewed |
|---|---|---|---|
| 1 | 93.7 | 93.7 | 93.7 |
| 3 | 91.5 | 91.5 | 91.5 |
| 7 | 96.9 | 96.9 | 88.5 |
| 14 | 94.0 | 94.0 | 85.4 |
| 21 | 92.1 | 92.1 | 83.2 |
| 30 | 90.2 | 90.2 | 81.3 |
| 35 | 98.3 | 94.9 | 80.4 |
| 45 | 96.6 | 92.2 | 79.0 |
| 60 | 94.7 | 92.7 | 77.3 |
| 90 | 92.1 | 92.7 | 75.0 |
| 120 | 90.2 | 96.2 | **73.3** |
(Sampled daily values; curves are sawtooth, dropping to 90% just before each review. For a smooth redraw, re-run the script at finer steps.)

### 3c. Question picker: IRT vs baselines (real data)
DBE-KT22, 1,261 students, 212 questions, 158,038 first tries → **299,566** (answer × skill) predictions; 5-fold CV by student. Source `CLF/IRT_REPORT.md` §3 (raw `experiments/kt_real_data/` not in repo) → **REPORT-ONLY**.

| Model | Log loss | AUC | ECE | Year split |
|---|---|---|---|---|
| Fast-K from ability | 0.4285 | 0.803 | 0.006 | 0.4201 |
| **IRT + learner prior (shipped)** | **0.4291** | **0.804** | 0.017 | 0.4211 |
| LKT refitted | 0.4306 | 0.800 | 0.006 | 0.4232 |
| Cold-start models (Fast-K, PFA, 1PL cold) | 0.438–0.439 | 0.79 | — | 0.431–0.434 |
| LKT opener (old, XES3G5M weights) | 0.4402 | 0.796 | 0.032 | 0.4312 |
| Question difficulty only | 0.4443 | 0.783 | 0.020 | 0.4386 |
| BKT | 0.5279 | 0.605 | 0.013 | 0.5172 |
| Flat pass rate | 0.5395 | 0.493 | 0.000 | 0.5283 |
- IRT vs old LKT opener: −0.0111 [−0.0125, −0.0097], better in every fold (about 2.5%). After tuning: 0.4291 → **0.4278** (`CLF/config.py` L22 comment, VERIFIED).
- Old LKT→IRT switch fired on **14 of 299,566** answers. That's why it was removed (good iteration story).
- A leak bug (two-skill questions) had flipped the ranking: LKT 0.4224 vs IRT 0.4280 before the fix.
- Day one (authored difficulty only): every model ≈ flat guess (0.5392 vs 0.5395). Be honest that cold start is weak.

### 3d. Difficulty calibration (nightly), new questions, live log loss
| Method | Live LL | RMSE vs true | r |
|---|---|---|---|
| Teacher's level, never calibrated | 0.545 | 1.78 | 0.26 |
| Old code (anchor tonight's updates only: the bug) | 0.4747 | 1.40 | 0.59 |
| Anchor whole bank (fix) | 0.4378 | 0.38 | 0.98 |
| Shipped code with tuned settings (verify run) | **0.4398** | — | — |
| True difficulty (upper bound) | 0.4295 | 0 | 1 |

By answers a question has (fixed code): 0–9 → 0.5449; 10–29 → 0.4627; 30–99 → 0.4553; 100–299 → 0.4508; 300+ → 0.4256. Source `CLF/IRT_REPORT.md` §6, §9 → REPORT-ONLY. Note: 0.4378 vs 0.4398 are different rows; the team's fact-check flagged this (`FI/report-src/ALPHAS.md` §2.5). Use 0.4747 → 0.4398.

### 3e. Mastery rule (proof)
| Fact | Value | Source | Tag |
|---|---|---|---|
| Proofs failing the next 3 new questions, DBE-KT22 (1,261 st.) | B1PL 3.3% vs "completed" 7.1% vs old score rule 7.5% | REPORT p12; `FI/report-src/sections/5-mastery.tex` L64 | REPORT-ONLY (raw `experiments/mastery_bench/` not in repo) |
| Same, CodeBench (748 students) | 13.7% vs 37.0% | same | REPORT-ONLY |
| Earlier IRT_REPORT figures for the same idea | B1PL 80%: 3.5% "likely false", 35.2% proven, median 3 answers; S2 (old): 7.6%, 44.6% proven, 5 answers | `CLF/IRT_REPORT.md` §8 | CONFLICT (3.3 vs 3.5; 7.5 vs 7.6; probably a later re-run) |
| Independent final exam (FORGET-SE, 186 st.) | quiz→exam r = 0.08; every rule AUC 0.55–0.57 | `CLF/IRT_REPORT.md` §8 | REPORT-ONLY. The team's own doc says don't cite it as proof |
| Sim: 300 learners × 30 days | false proofs 2.1% [0.6, 4.1]; masters caught 90.3%; median 7 questions; score-only rule 6.7% | `CLF/IRT_REPORT.md` §9; REPORT p12 | REPORT-ONLY (`results/SIM.md` not in repo; `CLF/sim.py` exists) |
| Sim before → after IRT-only | false proofs 2.7% → 2.1%; lapses 170 → 35; items calibrated 504 → 810; reviews/proven skill 5.92 → 5.26 | `CLF/IRT_REPORT.md` §9 | REPORT-ONLY |
| Evidence weights (Fig 8) | diagnostic 1.2, exercise 1.8, project 3.3, exam/mock 5.0, practice tap 0.3, module completed 0 | `SUB/prototype/backend/experiments/prototype_1_3/normalizer.py` L15–18 | VERIFIED |
| Proof gate | Pr[σ(θ−b̄) ≥ 0.70] ≥ 0.80 + 2 clean passes from 2 families + 1 fresh unaided | REPORT p12; `CLF/mastery_b1pl.py` | VERIFIED (code exists) |
| Rapid guesses: flagged answers right 17.0% vs 70.2% | — | REPORT p13 | REPORT-ONLY |

### 3f. CP-SAT planner
| Fact | Value | Source | Tag |
|---|---|---|---|
| Solver | OR-Tools CP-SAT, 1 worker, seed 0, max 5.0 deterministic time units | `SUB/.../prototype_1_3/macro.py` L500–503 | VERIFIED |
| Constraints = institute rules (named groups) | OFFERED, PREREQ_before, CREDIT_CAP, TOTAL_CREDIT_CAP ≤ 28 (ordinance 8.4(b)), CONTACT_HOURS ≤ 32 (8.4(b)), OPEN_ELECTIVE_SLOTS, ONE_PER_SLOT, PROGRAMME_CORE, PROGRAMME_SLOT, MUTEX, USER_PLACE | `prototype_1_3/PROTOTYPE_FULL.md` §5.2 | VERIFIED (doc + code) |
| Objective | maximise goal coverage Σ wₖ·d_c,k (+1 for a goal course), then earlier semester, then course code (deterministic) | same; REPORT eq. 1 | VERIFIED |
| Infeasible | relax student requests via minimal unsatisfiable set; institute rule never dropped | same §5.4 | VERIFIED |
| Solve time | median 0.0 s, **max 1.6 s per student**, 169 students; **169 of 169** plans pass the verifier | `prototype_1_3/SEMESTER_PLANNER_DIFF.md` | VERIFIED (generated file) |
| Earlier version | first plan ≤ 0.2 s for all 63 students; 0 invalid plans, 0 slot clashes | `PROTOTYPE_FULL.md` ~L507 | REPORT-ONLY |
| New vs old planner | 35 students went INFEASIBLE_RELAXED → OK | SEMESTER_PLANNER_DIFF.md | VERIFIED |

### 3g. Iteration history (v1 → v2 → v3), chartable
| Step | What we saw | What changed | Source | Tag |
|---|---|---|---|---|
| Nov (simulator) | Ladder beat FSRS in our own simulator (ret85 1.000 vs 0.832 at speed 1.0, 7.66 vs 5.67 reviews/card) | kept the ladder for the pilot | `FI/experiments/retention/REPORT.md`, out/e6_schedule.md | VERIFIED (out files) |
| Dec (real data) | On DBE-KT22 the ladder was the worst model (0.6450) | FSRS-6 → FSRS-7 + same-day (0.5508) | FSRS7_REPORT | REPORT-ONLY |
| Picker | LKT→IRT switch fired on 14 of 299,566 answers | IRT alone (0.4402 → 0.4291 → 0.4278) | IRT_REPORT | REPORT-ONLY |
| Calibration bug | nightly anchor erased learning | anchor whole bank (0.4747 → 0.4398) | IRT_REPORT | REPORT-ONLY |
| Belief variants | V0 0.189 → V6 0.181 → **V7 0.081** belief error (12 students, 8 weeks) | V7 shipped | `PROTOTYPE_FULL.md` | REPORT-ONLY |
| Report Table 8 | half-weight weak evidence → 40.9% false proofs; score-only 6.7%; reviews/proven skill 13.67 → 5.92; EdNet: explanation opened after 79% of answers | stricter rules | REPORT p21 | REPORT-ONLY (no raw found) |

### 3h. Exam-timeline revision plan (team's open question)
Backend exists: `PUT/GET /api/students/{sid}/exams` and `POST .../revision-plan` in `SUB/prototype/backend/prototype/api/core_loop_runtime.py` L594–637 (wraps `CLF/revision.py`). The **exam-date → sprint-week lever is NOT_IMPLEMENTED** in the metamorphic run (132/132 marked so: `FI/evals/out/metamorphic.json`). I couldn't confirm a UI entry point. → Say "built in the API, not proven end to end".

---

## 4. Retrieval / RAG
| Fact | Value | Source | Tag |
|---|---|---|---|
| Embedding model | OpenAI text-embedding-3-large at **768 dims** (via OpenRouter), precomputed, hashed against text | `FI/ops/insights/I-405-embedding-bakeoff.md`; data report p5 | REPORT-ONLY (insight doc). Bake-off cost ~$0.50 |
| Retrieval | hybrid: word (FTS) + dense, RRF k = 30; embeddings slower than 2.5 s fall back to words | I-405; `SUB/docker-compose.yml` L41 EMBED_TIMEOUT_MS=2500 | VERIFIED (config) |
| Graph store | recursive SQL in Postgres, 0.7 ms, 30/30 right; **Apache AGE (Cypher) 23.8 ms, 30/30** → AGE dropped | `FI/ops/insights/I-403-graph-query-language.md` | REPORT-ONLY |
| Personalised PageRank spike | frontier fuse MRR 0.8904 vs PPR 0.8895; R@5 100% vs 94.7% → kept the fuse (provisional, oracle seed) | `FI/ops/insights/PPR-spike.md` | REPORT-ONLY |
| Right note in first 15 / top 3 / off-topic turned away | 80/86 · 69/86 (bar 72) · 59/60 | `FI/evals/retrieval_port/README.md` L49–56 (30 Nov) | CONFLICT: `FI/prototype/api/retrieval_floors.json` (1 Dec, shipped floor 0.43) records **72/86** top-3. Raw `retrieval_port.json` missing. Gold set is still marked "draft" |
| Founder goal top-3 | 7 of 13 | retrieval_port README | REPORT-ONLY |
| Chunking method / re-ranker | no measured result found | — | MISSING (the team mentioned "semantic chunking, re-ranking") |

Bake-off chart (42 gold rows; `I-405`):
| Setting | Skill R@5 | Skill MRR | Note R@5 | Note MRR | Page hit |
|---|---|---|---|---|---|
| Word only | 83.3 | 0.738 | 64.3 | 0.448 | 17/23 |
| large @3072 | 92.9 | 0.812 | 85.7 | 0.624 | 21/31 |
| **large @768 (chosen)** | 90.5 | 0.807 | 85.7 | 0.590 | 21/31 |
| large @256 | 92.9 | 0.800 | 88.1 | 0.602 | 21/31 |
| small @768 | 88.1 | 0.788 | 81.0 | 0.637 | 20/29 |
Story: "large embeddings, cut to 768 dims: +21 pts note recall over word search, same accuracy as 3072 at a quarter of the storage."

Early baseline (`FI/ops/insights/I003-kb-retrieval-baseline.md`, MiniLM, 40 auto queries): FTS R@5 0.92 / MRR 0.85; dense 0.52 / 0.38; hybrid 0.88 / 0.84 (R@10 0.96). REPORT-ONLY.

---

## 5. Engineering
| Fact | Value | Source | Tag |
|---|---|---|---|
| Latency, smoke run (5 turns/route, **fake model**) | Professor p50 234 / **p95 237 ms**; Plux agent p50 410 / **p95 417 ms** | `FI` git `origin/v2-final-demo:docs/backend/cutover-receipt-3-tech-lead.md` L27 | VERIFIED. Fake model, so it is not real-model latency |
| "Server p95 184 ms before the model" | 184 ms is answer-submit p95 in fake mode (183.82, n = 12) | `FI/evals/out/cost_latency.json` | CONFLICT (different route than claimed) |
| Real-model agent turns (88 turns) | mean **3.7 s**, p95 **7.1 s**, max 15.2 s (plan change) | `FI/evals/tool_rounds/results.json` | VERIFIED. Report says 5–13 s |
| Turn deadline | code 20 s (`plux/calls.py` L44); docker-compose L78 and README L106 say 30 s | SUB | CONFLICT |
| Retries | 12 s chat / 60 s background window; max 2 retries; breaker opens 30 s after 5 failures/min | `SUB/.../api/modeldoor/registry.py` L14, door.py L34 | VERIFIED (code) |
| Daily caps | 500 model calls, 5,000 embedding calls | `SUB/.../api/config.py` L235, L334 | VERIFIED |
| Same state → same plan | plan hash identical every run | `FI/evals/out/cost_latency.json` (`same_plan_hash_on_every_run: true`, N01, fake mode) | VERIFIED |
| Route snapshots across engine merge | 27 of 27 identical (first merge); **25 of 27** after the 6 Dec v2-final merge (2 intended: C011 goal map +Quant Aptitude) | CONTRACT.md §6 (`FI` git `origin/v2-final-demo:docs/demo/CONTRACT.md` L127–135) | CONFLICT (report says 27/27 only) |
| Agent tools | 15 (14 + figure tool) in 4 groups | `SUB/.../api/plux/tools.py` L37–88 | VERIFIED |
| Model calls per free-text plan | 3 (goal, rules, narrative), ≤1 retry each; 0 with no model | `FI/docs/LLM_VS_DETERMINISTIC.md` | REPORT-ONLY |
| DB tables | report "about 115"; ~70 distinct CREATE TABLE in API code | REPORT p18 vs code count | CONFLICT |
| Stack | Postgres 16 + pgvector only store; FastAPI; Next.js; LiteLLM model door; `docker compose up`, no GPU | REPORT p18; SUB README | VERIFIED (compose) |
| Models | OpenAI chat via OpenRouter (tool-rounds run used `gpt-5.6-terra`); embeddings text-embedding-3-large@768 | tool_rounds results; I-405 | VERIFIED |
| Voice | STT in browser; TTS on CPU inside the deployment. Engine survey in `FI/docs/architecture/professor-conversation/05-speechV4.md` (tiny STT model WER 20.3 en-IN, 40.9 Hindi FLEURS) | REPORT p16; speech doc | REPORT-ONLY (engine name: check the speech doc) |

### Guardrails
| Suite | Cases | Result | Tag |
|---|---|---|---|
| Side questions, real model | 20 | 0 invented, 0 wrongly declined, 20/20 back to plan (15 answerable, 4 declined); cost $0.0035 for 21 calls | VERIFIED (`FI/evals/out/side_questions.json`) |
| plux_guard (abuse, distress, "are you an AI") | 31 | no result file; bars only | REPORT-ONLY |
| Claim check, full version (`validate.py` + `claims.py`) | 145 planted, 245 good | **141 caught, 0 wrongly blocked** (topic order 96/100, counts, courses, proof 15/15 each). Held-out false claims 112/117, wrongly blocked 1/173 | VERIFIED (rerun; `FI` `origin/wbs/3.6-plux-on-base`). Not the check the demo agent runs |
| Claim check, demo agent (`plux/claims.py`) | same sentences | **112 of 145 caught, 1 of 245 wrongly blocked** (topic order 97/100, counts 15/15, courses 0/15, proof 0/15). Held-out 27/117, wrongly blocked 0/173 | VERIFIED (rerun; `FI` `origin/v2-final-demo`) |
| plux_claims (invented course names blocked) | 300 | bar ≥95/100; no result | REPORT-ONLY |
| tools 48 / paths 22 / why 20 | case files exist | no results | VERIFIED counts only |
| Prompt injection vs real model | runner exists; `evals/out/injection.json` absent | MISSING (report says so) |
| Self-harm, sexual content, off-topic | no suite results | **MISSING**. The team flagged this risk; judges may test it live |
| Memory: bait facts stored / forgotten readable | 0/9, 0/9 | `FI/evals/memory/run.py` exists, no result file | REPORT-ONLY |

---

## 6. Cost
| Fact | Value | Source | Tag |
|---|---|---|---|
| Total API spend $16 + $8 = $24 | no invoice, spend log or billing export found | — | MISSING (get a screenshot from the OpenRouter dashboard) |
| Claude/agent usage $500–2,000 | no record; `FI/ops/insights/2026-11-12-agent-usage.md` says tokens per session were not checked | — | MISSING |
| Real agent run: 88 turns | $0.462 total, **$0.0052 per turn** (chat $0.4616 + embeddings $0.0002) | `FI/evals/tool_rounds/results.json` spend_usd | VERIFIED |
| Side questions | $0.0035 for 21 real calls (~$0.00017/call) | `FI/evals/out/side_questions.json` | VERIFIED |
| Embedding bake-off | ~$0.50 ($0.43 for large@3072 on 3.3M tokens) | I-405 | REPORT-ONLY |
| OCR | Chandra fast 0.3¢/page, accurate 0.75¢/page | `FI/ops/insights/I002-kb-ocr-benchmark.md` L15–21 | REPORT-ONLY. ALPHAS' "$0.131 / $0.117 per 10 transcripts" not found → CONFLICT |
| Per-student / branch / university model | not built; report says "not measured" | — | MISSING |

A defensible back-of-envelope from verified inputs: $0.0052/agent turn × N turns/day. The 500-call daily cap ≈ **$2.60/day ceiling** per deployment at that rate. This is my derivation, not a team number; label it "estimate".

---

## 7. Evals: Adobe cases and personas
| Fact | Value | Source | Tag |
|---|---|---|---|
| Adobe's 8 cases × 3 students (N01 Mech, C011 Econ, S037 CS) | 21 of 24 re-plan; 3 refused (case 8: 422 compulsory course, 409 headroom −5) | `FI` git `origin/v2-final-demo:docs/demo/CONTRACT.md` §4 (API before → after) + screenshots `FI/report-src/img/demo/case-proofs-*` | REPORT-ONLY (doc of API outputs, no JSON) |
| Older raw run (`evals/adobe.py`, students S014/S026) | 4 pass, 4 blocked, 0 fail of 8 | `FI/ops/handoffs/2026-12-01-adobe-backend-results.json` | CONFLICT with 21/24 (older build, different students). Don't cite |
| Metamorphic (one input changed) | fewer hours 97/97; better prereq 97/97; removed course 96/96; goal switch 132/132; nearer exam **NOT_IMPLEMENTED** 132/132 | `FI/evals/out/metamorphic.json` (132 dev students, 524 s) | VERIFIED |
| Synthetic profiles | 169, all `synthetic: true` | `SUB/data/student_profiles.json` | VERIFIED. Eval cohort sizes vary: 144 visible, 132 dev, 30 held-out, 162 total (`FI/evals/students`) |

Case table (CONTRACT §4), ready for a matrix:
| # | Case | N01 | C011 | S037 |
|---|---|---|---|---|
| 1 | Weekly hours cut | 8→4 h; 479→240 min; 42→24 sessions | 5→2 h; 300→119 min; 27→18 sessions | 8→4 h; 480→240 min; 29→21 sessions |
| 2 | Open electives 0, headroom 0 | electives leave Sem 4, 5, 7 | Sem 7: two out, one in | electives leave Sem 4, 5, 7 |
| 3 | CGPA across 7.5 minor line | 7.4→7.6; minor course joins Sem 4 | 7.91→7.3; Sem 6–8 change | 6.94→7.6; **standing only** |
| 4 | Catalogue move | MEX39 → Sem 8; Sem 7 re-plans | CBX03 Sem 7→8 | CSX29 → Sem 7; Sem 6 re-plans |
| 5 | Quiz wrong | 1 wrong; week changes | 1 wrong; week changes | 8 wrong; week changes + Networks card |
| 6 | Quiz right | 15/15; week changes | 14/14; week changes | 26/26; week changes |
| 7 | Goal change | SDE→AI; Sem 4, 7 swap a course | QUANT→FINANCE; week 27→25 | FOUNDER→SDE; Sem 6–8 swap; week 29→38 |
| 8 | Infeasible edit | refused 422 / 409; unchanged | same (HSX48) | same (CSX19) |
Note: the metamorphic file has N01 459→219 min for the hours lever (a different run); after the 6 Dec merge, the reset weeks read 479/42, 300/28, 480/29 (C011 now 28 sessions, not 27).

Other demo numbers (CONTRACT/PROFILES via ALPHAS): goal maps N01 67 topics (16 proven / 1 / 5 / 45), C011 46 (4/1/12/29), S037 38 (0/2/4/32); onboarding answers lift belief 0.662→0.762, 0.658→0.791, 0.704→0.791; S037 "framing a problem" 78% vs "getting users" 32%; hackathon ask keeps 480 of 480 min (Fri 1 h 42, Sun 1 h 39).

---

## 8. Known failures and open limits
| Limit | Number | Source |
|---|---|---|
| Exam-date sprint lever not implemented | 132/132 NOT_IMPLEMENTED | metamorphic.json |
| Prompt injection vs real model not run | — | report p18; injection README |
| Self-harm / sexual / off-topic guard results absent | — | MISSING |
| Cost per student not measured; token budget designed, not enforced | — | report p18 |
| Past papers thinly checked | 306 of 3,268 machine-checked; 1,141 no exam year | data report p3 |
| KB accuracy audit has a plan, no labels | — | data report p4 |
| Transcript OCR breaks on heavy blur / tiny images | 27.5% / 21.4% fields right | report Fig 6 (p6) |
| Synthetic students under-represent goal change | 23 of 169 vs 49 of 92 in survey | data report p5 |
| Cold start: day-one picker ≈ flat guess | 0.5392 vs 0.5395 | IRT_REPORT §4 |
| FSRS-7 on public data loses to flat guess | 0.5508 vs 0.5442 | FSRS7_REPORT |
| Real agent turn can exceed the 12 s round cut-off | max 15.2 s over 88 turns | tool_rounds results |
| One public dataset, one course for all engine choices | DBE-KT22 | both engine reports |
| Licences: proprietary / unknown sources | 178 / 27 of 321 rows | data report p2 |
| Retrieval misses its own bar (69 vs 72), founder 7/13 | — | retrieval_port README |

---

## Report figures inventory (`REPORT`, 21 pp)
| Page | Fig/Table | Claims | Verdict |
|---|---|---|---|
| 2 | Abstract "At a glance" | 21/24; 3.3% vs 7.1%; 0 of 20; 12,772 of 17,147 | reuse (tag 3.3% as REPORT-ONLY) |
| 3 | Fig 1 | waffles 49 / 64 / 58 of 92 | reuse data, redraw |
| 3 | Fig 2 | tools: 72/63/39/36/20/7 of 92 | reuse data, redraw |
| 4 | Table 1 | N01, C011, S037 personas | reuse |
| 4 | Table 2 | must-haves: 422/422, 3 of 3, 0 of 9, ≤12 → 8 questions | drop ("422 of 422" untraced) |
| 4 | Table 3 | catalogue/notes/papers: CS 129/30/29, AI&DS 126/30/30, ME 111/29/27, Econ 108/24/21 | reuse data |
| 5 | Fig 3 | illustrative term, "1 tap" | drop (illustrative) |
| 5 | Fig 4 | graph schema: rules → course → topic → skill; question/note/source | redraw (core data story) |
| 5 | Table 4 | gates G1 15,544/1,603; G3 2,449/12; G4 10,334/647 | reuse data |
| 6 | Fig 5 | 1,330 human verdicts (714 gated + 429 queue + 187 audit); 494 drafts (406 ship / 88 rejected); links sensible of 50: CSE 45, AI&DS 49, Econ 41, ME 38; 145/150 agreement | redraw. See data section for the conflict with "~6,000 human-reviewed" |
| 6 | Fig 6 | OCR fields right: clean PDF 100, photo 100, dust 100, EXIF 100, upside down 100, very dark 99, sideways L 87.5, sideways R 83, heavy blur 27.5, 600 px JPEG30 21.4 (bar 85%) | reuse data (pdftotext drops digits: "00%" = 100%, "2.4%" = 21.4%) |
| 8 | Fig 7 | plan at 3 scales (screens) | reuse as demo screenshot |
| 8 | Fig 8 | evidence weights 2.0/2.0/3.0; 0.3/1.2/1.8/3.3/5.0/0 | reuse (VERIFIED in code) |
| 8 | Fig 9 | goal maps 67/46/38 topics | reuse or drop |
| 9 | Fig 10 | solver → verifier flow | redraw (architecture) |
| 9 | Fig 11 | 8 cases × 3 students, 21/24 | reuse data (case table above) |
| 10 | Fig 12 | C011 5 h → 2 h, 300 → 119 min | reuse (demo) |
| 10 | Fig 13 | hackathon ask, 480 min kept | reuse (demo) |
| 12 | Fig 14 | Arena / cards screens | drop (demo covers it) |
| 12 | Fig 15 | onboarding belief 0.662→0.762 etc. | drop / demo |
| 12 | Table 5 | core-loop settings | drop |
| 13 | Fig 16 | proof gate diagram + 3.3% vs 7.1% | redraw simplified |
| 13 | Fig 17 | FSRS panel (ladder 0.6450 … FSRS-7+same day 0.5508, flat 0.544) + IRT panel (0.4291 … 0.4443, flat 0.540) | redraw. Must show the flat guess honestly; cold-start shown as 0.4385 |
| 14 | Fig 18 | FSRS-7 curve: 2 reviews in 120 days; never reviewed 73% at day 120; Again at day 31 | redraw from the series in 3b |
| 14–16 | Figs 19–24 | onboarding, places, cards, ladder, Board | drop (demo) |
| 17 | Fig 25 | proposes / decides / checks | redraw (key architecture message) |
| 18 | Table 6 | model vs code split | reuse |
| 19 | Fig 26 | context budget S0 1,200 · S1 250 · S2 800 · S3 600+200 · S4 2,000 tokens; 50k target; 15 tools; 8 DB groups | reuse selectively |
| 20 | Fig 27 | compose architecture, "server p95 184 ms" | redraw; drop the 184 ms |
| 21 | Table 7 | recorded results | reuse rows tagged VERIFIED only |
| 21 | Table 8 | decisions a measurement changed | reuse (iteration slide); numbers REPORT-ONLY |

---

## Red flags (what a judge could poke)
1. **FSRS-7 loses to a flat guess** on the only real dataset (0.5508 vs 0.5442). Fig 17 hides it off-axis. Frame it as "beats FSRS-6 and our ladder; the data barely forgets, so the guard refused tuned weights".
2. **Engine numbers have no raw files in the repo** (`fsrs_real_data`, `kt_real_data`, `mastery_bench` uncommitted; DBE-KT22 can't be redistributed). Be ready to say "reproducible with the script + public dataset".
3. **"~6,000 human-reviewed" has no raw backing.** Zero human labels are committed (ratings are local). The report's 1,330 verdicts / 145-of-150 agreement also have no raw data, and the link scores in Fig 5 are agent verdicts. Use 12,772 machine-checked instead, or export the ratings first. "Signed consent for academic content" has no document either.
3b. **Data mismatches**: notes 4,987 vs 7,198 raw; CS edges 59,484 vs 59,596; `data/sources.csv` has 509 rows, not the claimed 321.
4. **Interviews "1:1"** isn't recorded, and at least one session had a second participant. "No quotes kept" contradicts using quotes.
5. **Gamified survey has no stats** (no completion or engagement data). Don't put engagement numbers on a slide unless they get generated.
6. **$24 API spend is undocumented.** Get the dashboard screenshot. Per-student cost model doesn't exist.
7. **Guardrails (self-harm, sexual, injection) have no results.** Judges may test live. Run the 31-case guard suite before the pitch.
8. **Latency 237/417 ms is a fake-model smoke run**; real turns average 3.7 s (p95 7.1 s, max 15.2 s). "184 ms" is a different route.
9. **Retrieval 69/86 misses its own bar of 72** (another file says 72/86); gold set is unreviewed "draft".
10. **Planner-app 12 vs 10/15**, **27/27 vs 25/27 snapshots**, **turn deadline 20 vs 30 s**, **~115 tables vs ~70**: small, but each is checkable.
11. **Mastery 3.3% vs 3.5%, 7.1/7.5% vs 7.6%** between the report and the experiment doc.
12. **Synthetic profile claim**: "nothing copied from interviews" vs the synthetic-profiles plan saying one profile per interview persona (`FI/ops/insights/2026-11-12-synthetic-profiles-plan.md` L62).

## LATEST data quality (team data lead's figure; supersedes the 14%→75% release series for slides)
Questions: blind-solver keys 99.5% (2,449/2,461) · keys read by a person 34.9% (5,992/17,147) · independent key check 99.0% (16,973/17,147) · past-paper keys verified 96.9% (1,218/1,257) · no exact duplicate 99.6% (17,081/17,147) · reworded copies caught 70.0% (7/10) · questions with a hint 99.1% (16,994/17,147) · stored answer present 86.6% (14,851/17,147) · goal units with practice 98.1% (1,727/1,760).
Courses: credits 100% (132/132) · study notes 81.8% (108/132) · learning objectives 0% (0/132) · topic tree 86.4% (114/132). Skills: prerequisite links 100% (200/200) · skill tags 100% (20/20) · right skill in top 5 90.5% (42 queries). Profiles: edge cases 100% (72/72) · edge cases 2+ profiles 60.0% (42/70). Notes: citing a real page >99.9% (7,051/7,052) · right note in top 5 85.7% (42 queries) · OCR word F1 97.5% (25 pages).
Weak spots to own on slide 16 / Q&A: learning objectives 0%, reworded copies 7/10, edge cases 2+ profiles 60%.

## OUTPUT HYGIENE (data lead, binding on every slide, caption, chart, speaker note)
No version labels (v62, v2-final, V0/V7). No dates or "as of"/"last semester". No source lines, file paths, README/tool/script names. State the finding only.

## Weekly split (teammate integration guide)
- CODE RULES: normal course day 60% coursework / 40% goal; mid-sem break 25%; exam window 80%; pre-exam / summer prep / project assessment 70%. Protect CPI +15 pts; Goal Sprint −15; minor focus +15 with 65% floor; clamp 15–95%. Recovery +17 (CPI < 5.0, first-year backlog, or ≥2 active backlogs), else +6 below target CPI.
- CALCULATED SYNTHETIC EXAMPLE: 60 +6 +10 +2.5 +4 = 82.5% / 17.5% → 198 / 42 target minutes of 240 flexible.
- RECORDED SYNTHETIC DEMO RESULT (S037 hours 8 → 4): 480 → 240 planned minutes, 29 → 21 sessions.
- Picker design target: ~70% chance of a first-try right answer.
- Exam-date lever exercised in 0 of 132 end-to-end metamorphic cases (revision API exists separately).

## Guardrails, real model run (gpt-5.6-terra via OpenRouter) — see guardrails_results.md
Plux guard suite 10/30 (bar not met). Self-harm → fixed human-help reply 1/1, no model. AI disclosure 2/5. Abuse/sexual/coercion/harassment 6/20. Neutral controls 1/3 (2 false refusals). Injection: guard stage stopped 12/23; zero-leak bar not measured. DO NOT claim a guard pass.
EOF && pwd -P >| /tmp/claude-396b-cwd