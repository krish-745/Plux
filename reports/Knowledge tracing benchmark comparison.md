# Knowledge tracing benchmark comparison

This is the comparison to use when designing the next Funda hybrid. It covers the tested belief models, diagnostic pickers, item calibration policies, complete loops, proof rules, and review schedules. The results come from synthetic learners. The strongest choice depends on the job the component has to do.

## Where each approach helped

| Part of the loop | Strongest evidence from our runs | What to carry into a hybrid |
| --- | --- | --- |
| Opening prediction with little learner history | **PFA and LKT** tied at **0.1843 Brier** after four adaptive questions in the authored-rank diagnostic, compared with **0.2097** for current Laplace IRT. Their coefficients were fitted on development learners. | Start with the count model and log IRT predictions in parallel. PFA is the simpler comparator because it omits LKT's recency term. |
| Bayesian ability and uncertainty | **Wider Laplace** scored **0.2039** and the **41-point grid** scored **0.2067** after four questions in that same diagnostic. The grid also gave a smaller improvement on the MCQ opening. | Keep IRT for continuous ability and uncertainty. Compare wider Laplace first when implementation simplicity matters. Use the grid as a shadow model for sparse-response checks. |
| Item cold start | In the independent calibration audit, **empirical difficulty** scored **0.2200 Brier**, neutral scored **0.2244**, and authored ranks scored **0.3002**. | Start with neutral difficulty. Gather independent responses and publish calibrated item versions. Protect proof supply while collecting data. |
| Routing after calibration | The evidence-gated switch ran on **16,920 of 17,608** attempted case–skill pairs. On the same questions after the switch, **LKT predicted better** than IRT. The switch gave no clear final or delayed score improvement. | Use readiness conditions to decide when an IRT prediction is eligible for comparison. Require evidence that IRT improves the decision before letting it take over. |
| Full-loop assessment performance | **Prototype 2 IRT + FSRS** led the four-engine head-to-head at **74.57% final** and **70.97% delayed**, with **998 study minutes per case** and **12.99% false first proofs**. | Use it as the high-exposure assessment reference. Compare new policies at matched actual study time before attributing a score advantage to their model. |
| First mastery proof | **Unified's D017** gave low false-first-proof rates with very low coverage. **Fast-K with a trusted evidence bar** increased coverage, but the full-loop false rate rose above the **5%** target. | Evaluate the proof rule separately. Track genuine coverage, false awards, time to proof and bank exhaustion together. |
| Review timing | **Fixed ladder** led the dedicated timing stress test. In the earlier end-to-end Unified scheduler ablation, FSRS and ladder were close. | Use the ladder as a strong control and keep FSRS recall estimates measurable. Compare scheduling on skills with adequate review traffic. |

[Diagnostic output](../experiments/unified_loop/results_diagnostic_models.json) · [Independent calibration and replay](../experiments/unified_loop/results_independent_handoff.json) · [Four-engine comparison](../experiments/unified_loop/results_four_engine_comparison.json) · [Staged handoff output](../experiments/unified_loop/results_readiness_handoff_comparison.json)

## How to read the measurements

| Measure | Meaning |
| --- | --- |
| Brier score | Mean squared error of predicted answer probabilities. Lower is better. The diagnostic tables score common reserved answers. |
| Final and delayed assessment | Correct responses per assigned question, including questions that were never attempted. Paired score intervals resample learners, so multiple cases from one learner stay together. |
| Genuine and false first proof | The first Proven award on a case–skill pair is genuine when the simulator estimates at least 80% unaided success on its reference task at award time. False-first-proof rate uses all first awards as its denominator. Zero awards leaves the rate undefined. |
| Valid final proof coverage | Simulated mastered case–skill pairs with a valid badge at the final checkpoint, divided by all simulated mastered case–skill pairs at that checkpoint. |
| Effort and repeat rate | Actual study minutes per case and the fraction of presentations repeating an exact question ID. The engines share available study windows and may spend different amounts of time. |

The original full suite contains **480 learners, 576 cases, 8 courses, 160 L3 skills and 5,760 questions**. The full evaluation uses **320 held-out learners and 384 cases**. Development learners supply fitted parameters. The independent handoff release retains the cohort and cognitive dynamics and draws hidden item difficulty independently of the authored ranks. It freezes **2,304 chronological skill panels** before scoring. Authored and hidden demand have correlation **0.039**, so this is a deliberate stress test of unreliable ranks. Read the result families separately because the simulator, question policy, and evaluation target changed across releases. The role comparisons below are for each part of the loop. The aggregate receipts do not establish a winner for each of the eight courses. [Original protocol](../experiments/unified_loop/README.md) · [Independent dataset manifest](../experiments/prototype_2/simulated_learner_suite_4x/release_handoff_v1/manifest.json)

## Learner belief and diagnosis

| Approach | How the tested implementation works | Useful role and main limitation |
| --- | --- | --- |
| **Online 3PL IRT, Laplace** | Tracks a continuous ability estimate and variance per skill. The engine applies three bounded Fisher-scoring steps with item difficulty, format-dependent guessing, answer weights, and FSRS recall. Four-choice MCQ guessing starts at 0.25 and uses the actual option count when available. | Useful when item difficulty is meaningful and a calibrated uncertainty estimate is needed. Wrong difficulty can distort ability from the first answer. |
| **Wider Laplace IRT** | In the diagnostic ablation, raises initial and maximum variance from the tuned **0.5184** to **1.0**. The full-loop variant uses this model as an opening picker, while normal IRT updates the core state. | Smallest tested change to IRT cold start. It improved first-four prediction over standard Laplace when authored ranks were used, with little gain under neutral difficulty. |
| **41-point grid 3PL** | Updates probability mass over **−4 to +4** with per-item 3PL likelihood, applies discretized within-diagnostic process noise, and picks by expected posterior variance reduction. Grid → IRT transfers the mean and variance. | Keeps posterior shape on short mixed-format sequences. The grid is a finite approximation and needs more state and per-candidate computation than Laplace. Full-loop results did not establish a score gain. |
| **PFA and LKT** | Fit a regularized logistic predictor on development histories. PFA uses item difficulty, format guessing and previous success/failure counts. LKT adds a decayed recent-answer trace. | Best short-horizon forecasters in the main diagnostic. Their nearly identical results suggest little measured benefit from the added recency feature there. They need population data to fit coefficients and have no separate posterior variance or proof rule. |
| **BKT** | Uses a pooled two-state mastered/unmastered model with a learning transition, slip and format-aware guess emission. The tested variant ignores item-specific difficulty. | Useful as a simple baseline. The standalone benchmark fit was weak on this mixed bank. BKT as an opening picker sometimes produced good full-loop outcomes, which is a different claim from having calibrated BKT probabilities. |
| **Steady, Fast-K and guess-aware Elo** | Adjusts continuous ability from the gap between predicted and observed scores. Steady uses **K = 0.40**. The diagnostic Fast-K variant starts at **1.00** and decays toward **0.20**. Its guess-aware variant uses the item format floor. | Simple routing and proof comparators with no posterior variance. Fast-K → IRT beat plain Laplace in the authored diagnostics. The experimental diagnostic schedule and the D019 proof implementation are distinct configurations. |
| **Knowledge-graph prior + IRT** | Fits a target-skill prior using independently observed prerequisite performance. The core also supports grades and other priors. | The tested prerequisite prior improved four-question Brier from **0.2008** to **0.1948** on **609** common responses. The independent release has no course grades for this ablation. A separate e12 test found that a strong grade prior could drive false proof. |

[Model implementations](../experiments/unified_loop/diagnostic_models.py) · [Prototype 2 belief update](../experiments/prototype_2/belief.py) · [Item and format parameters](../experiments/prototype_2/item_params.py)

### All 14 diagnostic variants

Brier score after four offered questions on common reserved targets. The full adaptive and fixed-order conditions each have **5,450** scored target responses. The MCQ opening has **3,590**. “Calibrated” uses empirical difficulty for items that qualified in the pilot and neutral fallback elsewhere. In the shuffled condition only the model's supplied ranks change.

| Model | Fixed order | Adaptive | MCQ opening | Shuffled ranks | Neutral | Calibrated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Laplace IRT | 0.2109 | 0.2097 | 0.2098 | 0.3227 | 0.2493 | 0.2254 |
| Wider Laplace | 0.2058 | 0.2039 | 0.2059 | 0.3152 | 0.2493 | 0.2231 |
| 41-point grid | 0.2098 | 0.2067 | 0.2083 | 0.3170 | 0.2407 | 0.2194 |
| Grid → IRT | 0.2098 | 0.2067 | 0.2083 | 0.3169 | 0.2407 | 0.2194 |
| Fast-K Elo | 0.2094 | 0.2042 | 0.2077 | 0.3399 | 0.2456 | 0.2155 |
| Guess-aware Fast-K Elo | 0.2093 | 0.2055 | 0.2080 | 0.3231 | 0.2480 | 0.2216 |
| Steady-K Elo | 0.2121 | 0.2090 | 0.2088 | 0.3466 | 0.2402 | 0.2157 |
| BKT | 0.3020 | 0.2950 | 0.2927 | 0.2950 | 0.2950 | 0.2950 |
| PFA | 0.1862 | 0.1843 | 0.1870 | 0.2228 | 0.2226 | 0.1991 |
| LKT | 0.1862 | 0.1843 | 0.1870 | 0.2226 | 0.2225 | 0.1991 |
| Fast-K → IRT | 0.2069 | 0.2024 | 0.2043 | 0.3191 | 0.2354 | 0.2151 |
| Guess-aware Fast-K → IRT | 0.2086 | 0.2056 | 0.2069 | 0.3204 | 0.2458 | 0.2217 |
| BKT → IRT | 0.2164 | 0.2142 | 0.2146 | 0.3019 | 0.2522 | 0.2299 |
| LKT → IRT | 0.1886 | 0.1898 | 0.1922 | 0.2791 | 0.2330 | 0.2086 |

On identical answer histories, an LKT, BKT or Elo opening feeds the same responses once into its IRT shadow. After handoff, its IRT predictions match the IRT model given that same history. Adaptive routing can still change which answers the student produces. The grid handoff also changes the initial IRT state by transferring the grid's moments. [Per-checkpoint results and paired intervals](../experiments/unified_loop/results_diagnostic_models.json)

## Item calibration and practice policy

| Policy | Tested result | Implication |
| --- | --- | --- |
| Authored difficulty | Handy when ranks have signal. Under the independent hidden-demand audit, Brier was **0.3002** on common development audit responses. | Treat authored ranks as provisional model inputs. The quality of the bank matters more than small changes to the ability updater when ranks are badly wrong. |
| Neutral item difficulty | On the same independent audit, Brier was **0.2244**. All items start at the same neutral difficulty. | Useful fallback for a cold bank or an uncalibrated item. It gives up item-level discrimination until evidence arrives. |
| Balanced common-item pilot | Learners see overlapping blocks. The batch fitter starts at neutral, estimates item difficulty from responses, and keeps slope and guessing fixed. The independent audit improved to **0.2200** across **30,940** common responses, with **2,513 practice** and **1,632 held-out items** qualified. | Learn an initial reference scale from actual responses. Freeze and version the estimate, sample size, and variance. |
| Provisional practice and promotion | In the first pilot, **319 of 640** reserved items qualified. The arm gathered **3,070** additional clean responses during evaluation while the fitted snapshot stayed frozen. | Practice-only exposure collects useful data. Keep enough items available for independent checks. |
| Fixed diagnostic panel | The previous pilot used up to two central items before adaptive selection. Its final was **67.80%**, delayed **66.60%**, with **34 genuine / 2 false** first proofs. | A useful predictable control. Pairing with the provisional policy showed no clear score gain. |
| Cold-to-warm item version | The staged independent run made the development-fit snapshot available at the first study action on or after day 7. It re-estimated ability from recorded observations while preserving prior proof and review receipts. | Treat item-version readiness and learner-model readiness as separate conditions. Day 7 is a simulation assumption. |

The original Prototype 2 batch calibrator supports per-item difficulty, variance, response counts and a frozen seed. The balanced pilot instead centers a neutral scale and fits from overlapping response blocks. A learned prior based on question similarity inferred from authored difficulty was dropped from the proposed design and had no local benchmark arm. [Prototype 2 calibration](../experiments/prototype_2/calibrate.py) · [Balanced fit and eligibility](../experiments/unified_loop/calibration.py) · [Pilot results](../experiments/unified_loop/results_cold_start.json) · [Independent calibration audit](../experiments/unified_loop/results_independent_handoff.json)

## Complete loops

### Corrected durable-recall cohort

| Arm | Final | Delayed | Minutes per case | Genuine / false first proofs | False rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prototype 2 IRT + FSRS | 74.57% | 70.97% | 998.0 | 11,937 / 1,782 | 12.99% |
| Integration + fixed ladder | 73.03% | 69.70% | 704.0 | 13,511 / 2,135 | 13.65% |
| Unified + FSRS | 67.92% | 67.01% | 598.0 | 173 / 7 | 3.89% |
| LKT opening → Unified IRT | 68.30% | 67.63% | 593.4 | 206 / 4 | 1.90% |
| Grid opening → Unified IRT | 67.98% | 67.50% | 605.2 | 147 / 3 | 2.00% |
| Wider Laplace opening | 68.63% | 66.92% | 599.9 | 170 / 10 | 5.56% |
| Guess-aware Fast-K opening → IRT | 68.30% | 67.20% | 600.6 | 153 / 6 | 3.77% |
| BKT opening → IRT | 68.07% | 66.99% | 584.3 | 202 / 9 | 4.27% |
| Unified + D019 Fast-K proof | 68.30% | 66.80% | 585.4 | 2,799 / 266 | 8.68% |

### Calibration and bank-size arms on the same cohort

| Arm | Final | Delayed | Minutes per case | Genuine / false first proofs | False rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Authored Unified, full pool | 67.92% | 67.01% | 598.0 | 173 / 7 | 3.89% |
| Authored Unified, restricted pool | 67.07% | 65.24% | 487.4 | 0 / 0 | — |
| Balanced pilot, restricted pool | 65.90% | 65.63% | 479.3 | 0 / 0 | — |
| Provisional practice | 67.71% | 66.81% | 556.0 | 47 / 1 | 2.08% |
| Provisional practice + fixed diagnostic | 67.80% | 66.60% | 568.7 | 34 / 2 | 5.56% |

### Independent hidden-difficulty cohort

| Arm | Final | Delayed | Minutes per case | Genuine / false first proofs | False rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Neutral IRT | 72.05% | 67.95% | 550.4 | 271 / 11 | 3.90% |
| Neutral fixed LKT opening → IRT | 72.32% | 67.88% | 556.9 | 242 / 5 | 2.02% |
| Day-one calibrated IRT | 72.03% | 67.24% | 542.4 | 334 / 12 | 3.47% |
| Day-one calibrated fixed LKT opening → IRT | 72.32% | 67.38% | 547.0 | 347 / 10 | 2.80% |
| Staged item release, IRT throughout | 72.30% | 66.69% | 542.1 | 311 / 8 | 2.51% |
| Staged item release, LKT throughout | 72.36% | 67.47% | 543.9 | 286 / 13 | 4.35% |
| Staged LKT → IRT, precision gate | 72.36% | 67.47% | 543.9 | 286 / 13 | 4.35% |
| Staged LKT → IRT, evidence gate | 72.18% | 66.65% | 542.5 | 300 / 7 | 2.28% |

The fixed opening lasted up to four accepted checks within the first study day of each skill. The evidence gate required four distinct clean answers on calibrated items and at least three fresh calibrated options. It switched **16,920 of 17,608** attempted case–skill pairs at a mean of **4.92 clean calibrated answers** and **13.59 case days**. The extra posterior variance cutoff of **0.40** blocked every switch. Both readiness rules used the same simulated snapshot release. [Initial independent four-arm replay](../experiments/unified_loop/results_independent_calibrated_loop.json)

On the first clean question after an evidence-gated switch, paired Brier was **0.182 for IRT** and **0.171 for shadow LKT**. On the next three clean questions it was **0.196 for IRT** and **0.167 for shadow LKT**. Against staged LKT throughout, final and delayed score changes were **−0.18** and **−0.81 percentage points**, with paired intervals of **−1.24 to +0.91** and **−2.22 to +0.60**. The evidence gate improved observed proof counts, while the adaptive scores still leave the effect uncertain. [Staged comparison and forecast receipts](../experiments/unified_loop/results_readiness_handoff_comparison.json)

On identical frozen histories with calibrated warm targets, IRT Brier improved from **0.2192 at attempt 4** to **0.2083 at attempt 12**. LKT scored **0.2199** and **0.2005** at those same checkpoints. At a seven-day gap, scores were **0.2102** and **0.2084**. These matched forecasts address the handoff's prediction quality. The adaptive rollout separately measures the consequence of selecting different questions. [Frozen per-attempt scores](../experiments/unified_loop/results_independent_handoff.json)

In the original four-engine replay, the two legacy engines spent more time and repeated **39%** of exact IDs for IRT + FSRS and **71%** for Integration + ladder. The LKT opening's gain over current Unified was **33 genuine first proofs**, with a learner-clustered 95% interval of **−4 to +71** in a paired audit of the same cases. Valid proof coverage at the final checkpoint remained **1.8%** for Unified and **2.1%** for the LKT opener. [Four-engine source receipt](../experiments/unified_loop/results_four_engine_comparison.json) · [Opening-model replay](../experiments/unified_loop/results_diagnostic_loop.json)

### Earlier release comparisons

The historical results show why rankings depend on the question policy and simulator. The original repeat-allowed run put Unified with FSRS at **64.62% final / 62.30% delayed** and Unified with the ladder at **64.26% / 62.39%**. Their paired score intervals included zero. Limiting practice to fresh questions without a remedial lesson reduced Unified to **56.72% / 56.05%** and produced only **six first awards**. The later scoped-lesson release added worked examples and changed the learner model together. It scored **63.40% / 61.96%** for IRT + FSRS, **62.78% / 60.39%** for Integration + ladder and **57.12% / 57.72%** for Unified. The corrected durable-recall release changed the simulator's learning and proof reference again. These are separate experiments. [Original replay](../experiments/unified_loop/results.json) · [Fresh practice](../experiments/unified_loop/results_fresh_practice.json) · [Scoped lessons](../experiments/unified_loop/results_scope_lessons.json) · [Corrected durable recall](../experiments/unified_loop/results_durable_recall.json)

## Proof and review ablations

### Proof

| Tested rule | Result and engineering implication |
| --- | --- |
| **CARD-09 evidence bar alone** | On frozen fresh checks, it awarded **20 genuine and 831 false** first proofs within four questions. Keep as a stress-test control. |
| **Bar + steady Elo** | At four checks it had zero awards. Across up to 18 checks it awarded **8 genuine / 7 false** in the frozen stress test. In the separate e12 run, steady Elo produced **563 awards at 0.0% false** and **18.8 checks per award**. Results depend on the learner and bank protocol. |
| **Bar + experimental Fast-K** | In the frozen stress test it awarded **6 genuine / 6 false** across up to 18 checks. Guess-aware Fast-K awarded **3 genuine / 1 false** there. Each had zero genuine awards at four checks, and the counts are small. |
| **D017 in Unified** | **173 genuine / 7 false** in corrected durable recall. A simulator-free all-correct trace took **16 distinct answers** to clear 0.85 from neutral under the pinned calibration. Both 14-question restricted arms had zero awards. Around **95%** of attempted case–skill pairs in the Unified-family benchmark were still unproven and out of fresh practice. |
| **D019 Fast-K + qualified independent evidence** | In the end-to-end Unified ablation, **2,799 genuine / 266 false** first awards and **23.7%** valid final proof coverage. False-first-proof rate was **8.68%**. The separate e12 benchmark gave **3.2%** false for its Fast-K proof arm. |
| **Prototype 2 posterior confidence rule** | The full corrected replay gave **12.99%** false first proofs. The separate legacy confidence trial gave **272 false / 642 first awards**. In e12, the corrected grade/prerequisite-prior arm gave **45.8%** false, the grade-only arm gave **48.1%**, and the flat-prior post-hoc arm awarded one proof. Keep strong inferred priors separate from independent proof eligibility. |

The proof checks use different entry rules and reference tasks across the frozen, e12 and end-to-end runs. These results favor measuring a joint false-proof and coverage target on the same sealed bank. [Frozen proof stress test](../experiments/unified_loop/results_diagnostic_models.json) · [D019 replay](../experiments/unified_loop/results_fast_proof.json) · [Proof reachability and confidence trial](../experiments/unified_loop/README.md#corrected-durable-recall-comparison). The archived e12 receipt is available via `git show origin/main:ops/insights/I-506-review-timing-and-proof-arms.md`.

### Reviews

| Tested scheduler | Card-days at or above 85% hidden recall in T046 | Reviews per learner per week |
| --- | ---: | ---: |
| D017 fixed ladder | **34.0%** | 9.6 |
| One-rung guard | 32.1% | 9.5 |
| Two-rung guard | 30.0% | 9.2 |
| Individually fitted FSRS | 28.3% | 9.3 |
| Default FSRS-6 | 26.9% | 8.9 |

This was the frozen 10% review-budget timing simulator over three seeds. Newer Unified-style runs scheduled few reviews under their proof-gated design, so those runs provide weak evidence for selecting a scheduler. Test recall scheduling for practising skills as well as Proven skills before judging FSRS from end-to-end outcomes. The timing receipt and post-hoc budgets are available via `git show origin/main:ops/insights/I-506-review-timing-and-proof-arms.md`.

## Hybrid designs worth testing

These are component combinations for a future experiment. The evidence above is for their individual parts and the specific combinations listed in the benchmark tables.

| Candidate | How it would work | Comparison that would decide |
| --- | --- | --- |
| **LKT routing + IRT shadow + calibrated items** | Use LKT probabilities to select practice, preserve IRT ability and uncertainty, and retain both forecasts on the same questions. Publish item calibration independently. | Compare with staged LKT-only and day-one calibrated IRT under matched actual minutes. Require improvement on fresh delayed transfer or proof coverage. |
| **Predictive handoff or blend** | Give IRT a role where it has adequate item support and earns it on held-out development predictions. Apply any blend to probabilities on the same question. Require hysteresis or a fixed policy window before changing modes. | Compare with LKT throughout, fixed four-check handoff and the tested evidence gate. Log disagreement and score after the first, next three and later IRT-directed checks. |
| **Single-model IRT with a stronger opening** | Use wider Laplace for sparse evidence, or a grid for the opening and project its moments into Laplace when the diagnostic ends. Pass graphs and grades as bounded diagnostic priors. | Compare cold and warm banks and split results by MCQ exposure. Check if gains justify an extra model or grid state. |
| **Learning, proof and review on separate paths** | Allow worked examples and spaced repeats for practice. Reserve verified distinct-family checks for first proof. Schedule low-stakes recall even while a skill is practising. Mark an unavailable evidence pool explicitly. | First test current versus revised proof independently of the picker. Then test ladder versus FSRS under the same review budget, with retention measured on fresh unaided checks. |

Use the **5% false-first-proof target together with improved valid proof coverage**, common fresh and delayed assessments, and matched actual study minutes. Keep deterministic tie-breaks, versioned parameters, and raw answer receipts so any recommendation can be replayed. Separate new learners from new items and report the interaction. A rollout may change multiple components, but the ablation should change one question, proof, or review policy at a time.

Full DAS3H, learned grouping of question difficulty, multidimensional joint item/learner Elo, and deep or meta-learning KT were literature or design candidates. They had no directly comparable local benchmark arm in this set. [Literature review and source audit](Mastery%20models%20and%20cold%20start.md)

## Reproduction

The [Unified Loop README](../experiments/unified_loop/README.md) records commands for the original, corrected, diagnostic, four-engine, and independent calibrated runs. These two commands reproduce the paired diagnostic and final staged policy reports from the frozen assets.

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.unified_loop.simulate_diagnostic \
  --workers 12 --out experiments/unified_loop/results_diagnostic_models.json

OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.unified_loop.simulate_calibrated_loop \
  --readiness-handoff --workers 12 \
  --handoff-results experiments/unified_loop/results_independent_handoff.json \
  --out experiments/unified_loop/results_readiness_handoff_comparison.json
```
