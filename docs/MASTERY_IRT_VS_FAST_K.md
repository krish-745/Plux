# Mastery in prototype 2 and PRD v2

**Reviewed 1 December 2026.** Prototype source: `wbs/5.1-research` at `967ccc8921d03c2ce863d594441de8d444e11a0e`. PRD source: locally available `origin/main` at `bd24f358997552cb30b72133eb1d0d7d50f7fe17`. This is a technical recommendation for the product and engineering leads.

## Recommendation

Use **prototype 2's IRT estimate for learner belief and adaptive question selection**, and **Fast-K bar + Elo for the initial student-facing Proven decision** while the bank is thin, as proposed by PRD v2. Compute IRT's own cautious proof verdict on the same events in shadow. Promote it only after it meets the proof accuracy and check budget on both simulation cohorts and holds up on fresh, independent student checks. Bank coverage is the first bottleneck to fix. Changing the update equation cannot create two distinct, trustworthy questions for a skill.

| Product decision | Prototype 2 on this branch | PRD v2 proposed Branch A |
| --- | --- | --- |
| Estimate learner ability after an answer | Weighted online 3PL IRT, with ability and variance per skill | Prototype 2 IRT, with proposed unit-level state if Q-UNIT is approved |
| Pick a useful next item | Onboarding diagnostic uses 3PL Fisher information | Use IRT probability targets by intent after trust and exposure filters |
| Award “Proven” | Cautious IRT mastery ≥ 0.80, two distinct passes, latest counted answer clear of a miss | CARD-09 evidence bar plus a separate Fast-K Elo estimate ≥ 0.85. IRT proof is evaluated in shadow |
| Decide when to review | FSRS estimates recall and schedules reviews | Fixed ladder schedules. FSRS runs in shadow |
| Use of Fast-K in the branch | The prototype 2 event path calls the IRT update | R-025 proposes Fast-K proof in both engine branches, including the fallback on prototype 1 |

Sources: [prototype 2 engine](../experiments/prototype_2/engine.py), [proof state](../experiments/prototype_2/mastery.py), [diagnostic](../experiments/prototype_2/diagnostic.py), PRD v2 `docs/prd_v2/04e-engine-and-learning-math.md` §§1–8 and `05c-requirements-tech.md` R-246 at the revision above.

## What prototype 2 actually computes

### From event to ability

1. `Engine.on_event` applies observations in a Postgres transaction, ignores an event ID already in the log, and persists skill state and evidence rows. Logs carry item, config and FSRS versions for replay. The estimate is per canonical skill. An item carrying multiple skill tags produces one observation per positive tag.
2. A first answer yields `y=1` or `0`. The weight starts at `0.7^hints`, is discounted by `max(0.3, exp(-0.10 × (time_ratio - 1.5)))` once the time ratio exceeds 1.5, and is multiplied by the item's skill-tag weight. Retries and wrong answers faster than 15% of expected time have weight zero. For “I haven't covered this,” the first response has full base weight with guessing set to zero. An aggregate paper score supplies a fractional outcome and a paper weight split across skills. It adds no distinct item pass.
3. Each skill starts with `θ` (ability) and `v` (variance). The branch defaults to the combined prior, which uses eligible course, graph, diagnostic and student evidence where available. Self-claims are excluded from ability by default. The reference difficulty `b_ref` is the skill's median item difficulty, falling back to the course median and then zero. The prior and reference difficulty affect how a student's initial score should be interpreted.
4. The predicted chance of a correct answer is `P = c + (1-c)σ(a(θ-b))`, where `σ` is logistic, `a` is discrimination, `b` is item difficulty, and `c` is the guessing floor. The code defaults `a` to 1. The seed for `b` is `(rank-5.5)/1.5` for a 1–10 rank and zero for missing rank. Four-option MCQs have `c=0.25`, multiple-select defaults to 0.10, and the open/numeric fallback is 0.02. The versioned batch calibrator updates **b** from logged responses and anchors the bank. The shape is 3PL, with fixed discrimination and format-based guessing rather than all three parameters estimated from data.
5. Recall `R` widens the prior variance by `1-R`; the update also adds 0.045 process noise and caps the working prior variance at 1.0 under the branch defaults. The code uses three Fisher-scoring iterations and bounds the total change to `±2` logits per observation. A zero-weight observation leaves ability alone but can still change variance through the prior inflation path. Test that distinction when defining replay and evidence filters.

Sources: [engine](../experiments/prototype_2/engine.py), [evidence](../experiments/prototype_2/evidence.py), [prior](../experiments/prototype_2/prior.py), [item parameters](../experiments/prototype_2/item_params.py), [configuration](../experiments/prototype_2/config.py), [calibrator](../experiments/prototype_2/calibrate.py).

For a current iterate `t`, let `P'=dP/dt` and `v₀` be the inflated, capped prior variance. In the ordinary numerical range, the weighted likelihood gradient and expected Fisher information are:

```text
g(t) = w (y − P) P' / [P(1 − P)]
I(t) = w (P')² / [P(1 − P)]
step = [g(t) − (t − θ_old)/v₀] / [1/v₀ + I(t)]
v_new ≈ 1 / [1/v₀ + I(θ_new)]
```

The prior pulls back toward the previous ability, and the information controls how much uncertainty the answer removes relative to the inflated prior. A poorly targeted item or an item with a high guessing floor can contribute little information. Process noise means stored uncertainty can still rise across updates. [Ability implementation](../experiments/prototype_2/belief.py)

### From ability to score and status

- **Item prediction:** `P` includes guessing and refers to a particular question.
- **Reported mastery:** `σ(a_ref(θ-b_ref))` estimates success on a reference item without guessing. It evaluates the curve at the current point estimate.
- **Cautious mastery:** `σ(a_ref(θ-0.674√v-b_ref))` uses an approximate one-sided 75% lower bound on ability. The 0.80 threshold applies to this lower value. At `a_ref=1` and `v=0.25`, ability needs to exceed `b_ref` by about 1.72 logits to pass the threshold.
- **Proven:** In addition to the threshold, require two distinct counted passes and a latest counted answer that was a pass. Hint use discounts the update but can still add a passed item. The current code can cross the numeric threshold on an aggregate score when the item-pass and last-answer conditions were already satisfied. An integration requiring a qualifying item answer for the transition should encode and test that explicitly.
- **After proof:** Time can make the skill due. A failed counted due review clears the existing passes and takes it back to practising. An ordinary miss before the due date lowers belief while the stored Proven status persists.

Sources: [mastery and transitions](../experiments/prototype_2/mastery.py), [score computation](../experiments/prototype_2/belief.py), [review wiring](../experiments/prototype_2/engine.py).

## What Fast-K changes

Fast-K is a learning-rate schedule inside Elo. In the e12 arm c implementation, start at `θ_E=0`, with zero prior updates, and apply:

```text
p_correct = σ(θ_E − b_E)
K(n)      = 0.4 × (2 / (1 + 0.15n) + 0.5)
θ_E,new   = θ_E + K(n) × (y − p_correct)
proof_score = σ(θ_E,new)
```

Here `n` is the number of previous Elo updates for that tracker. `K` starts at 1.00, is 0.52 after ten updates, is about 0.31 after forty, and tends to 0.20. The steady-K arm uses 0.40 throughout. A surprising success on a difficult item moves the rating more than the same success on an easy item. Fast-K reacts strongly to early misses too. The e12 implementation uses the harness's Elo difficulty conversion and plain logistic prediction. Guess-aware Elo was a separate T020+ experiment. Keep the difficulty mapping and evidence semantics versioned when porting the rule.

The **bar** is a second requirement. In e12 it uses CARD-09 via `PrdBar`, with two strong passes on different items, one unseen and solved alone, and a latest assessed result that was a pass. The proof threshold is `σ(θ_E) ≥ 0.85`, plus that bar. Two answers can satisfy the evidence requirement while the score still falls short. The harness treated its quiz and practice evidence differently and had no hint usage in e12. An implementation should test eligibility and evidence strength explicitly with real event formats.

Sources: `evals/t020_plus.py` at `af107e413e6ffc6619b2d4f84d5b03ab5f1b5f77` (`EloPlus`, arm C), `experiments/t020/e12_proof.py` and `models.py` on `origin/wbs/5.2-t020-tier12`. T020+ labels the rule as inspired by Sigfrid's growth-model work. [Sigfrid et al., *Estimating Abilities With an Elo-Informed Growth Model*](https://journals.sagepub.com/doi/10.3102/10769986261489723)

### How the updates are related

For `c=0` the first IRT iteration simplifies to `Δθ = w a (y-P) / (1/v₀ + w a² P(1-P))`. Both updates multiply the residual `y-P` by an effective gain. In IRT that gain depends on prior variance, difficulty relative to ability, discrimination and evidence weight. The full 3PL update also depends on guessing and reevaluates the gradient as it iterates. The PRD's “fixed-variance” analogy is useful intuition, but fixing variance alone does not make the formulas identical. Even in the no-guessing case the information term still changes with the item. Elo uses one pre-set gain per update count and carries no posterior uncertainty.

| Example: one correct answer with starting ability 0 and item difficulty 0 | Predicted P before answer | New ability | Score after answer |
| --- | ---: | ---: | --- |
| Fast-K Elo, first answer | 0.500 | 0.500 | 0.622 proof score |
| Steady-K Elo, first answer | 0.500 | 0.200 | 0.550 proof score |
| Prototype 2, no guessing, input variance 1 | 0.500 | 0.401 | 0.599 mastery, 0.449 cautious |
| Prototype 2, four-option MCQ, input variance 1 | 0.625 | 0.272 | 0.568 mastery, 0.412 cautious |
| Prototype 2, four-option MCQ, input variance 0.2 | 0.625 | 0.072 | 0.518 mastery, 0.436 cautious |

Example uses weight 1, `a=a_ref=1`, `b_ref=0`, and no additional variance from forgetting. IRT values use the branch functions. None qualifies for Proven after just one pass. The same numeric percentage serves different roles across the two models. Compare policy quality on the same task rather than treating 0.85 Elo and 0.80 cautious IRT as equivalent cutoffs.

## What PRD v2 says and why

- **R-025 and §4e.1:** Use Fast-K bar + Elo for day-one proof while the bank is thin in either branch. Branch A is the recommended Q-ENGINE proposal and uses prototype 2 for belief. Branch B retains prototype 1 for belief. Q-ENGINE is a lead decision in the PRD. D019 is marked proposed on the reviewed branch. The PRD specifies intended behavior, and that is distinct from verified implementation or approval.
- **R-246:** Run cautious-bound IRT proof in shadow on the same events, visible in admin. Compare e12 arm c with a new arm d. Require false Proven ≤5% and checks per proof no worse than the matched Fast-K arm on both cohorts. The reported 8.8–10.4 figure is historical arm-c performance, so compare on matching runs and coverage.
- **Coverage condition:** §4e.1 and the bank release plan specify steady `K=0.4` when at least 60% of deep-goal units have ≥3 machine-checked quick items. Report coverage under the actual unit definition and re-run e12 at the new coverage before switching. The shadow and coverage conditions are two potential switches. If both qualify, agree which rule has precedence and record the selected policy version.
- **Drift to resolve during integration:** PRD §4e lists a 1.5 variance cap and a linear time discount. This branch defaults to 1.0 and exponential decay. Its combined prior also differs from the PRD's summarized proposal. PRD intent filters, confidence and modality weights, and possible practice-unit aggregation require explicit wiring and comparison. Decide which settings constitute arm d before the experiment. [Branch configuration](../experiments/prototype_2/config.py), [event weights](../experiments/prototype_2/evidence.py)

The e12 summary in [D019](../ops/decisions/D019-proof-rule-until-the-bank-grows.md) gives the practical reason for the launch choice:

| Rule | Topics marked Proven | False Proven count (hidden mastery <0.8 at proof) | Checks per proof |
| --- | ---: | ---: | ---: |
| V7 | 140–207 | 19–33 | 2.7 |
| Steady-K bar + Elo | 19–47 | 0 | 16.5–17.1 |
| Fast-K bar + Elo | 43–98 | 0–5 | 8.8–10.4 |

These are ranges from historical simulated runs, with three open-loop seeds and a single seed for the closed-loop comparisons. Keep counts and rates distinct and use the paired denominator from each run. D019 reports Fast-K MAE of 0.11–0.15 and a historical coverage snapshot in which 61% of SDE goal topics and 64% of AI goal topics had zero quick questions. Only 27% and 25%, respectively, had two. Those figures measure the bank of 15 November, not December coverage. The historical e12 did not include the current prototype 2 proof rule. It supports Fast-K over steady-K as a candidate for that thin-bank setting and says nothing directly about which of Fast-K and IRT gives more valid proof on real learners.

**PRD and Entire trail.** At the pinned main revision, read `docs/prd_v2/04e-engine-and-learning-math.md` §1, `04f-question-bank-pipeline.md` §5b, `05-requirements.md` R-025, `05c-requirements-tech.md` R-246, `06-measures-and-evals.md`, and `10-decisions-and-questions.md` Q-ENGINE, Q-PROOF and Q-SHADOW. Entire search surfaced the PRD expansion commit `ac44ee8026a862865c2edab1a6af2970ff25407c` and the T020+ experiment commit `af107e413e6ffc6619b2d4f84d5b03ab5f1b5f77`. The linked checkpoints could not be expanded in this checkout and Brain's code graph was unavailable. The comparison uses the locally available PRD text, decisions and implementation.

## What else to try

| Candidate | What to implement | When it could win | Cost and main risk |
| --- | --- | --- | --- |
| Steady-K and evidence-bar-only controls | Reuse CARD-09. Run steady K as the historical baseline and the bar alone to measure the value of the extra score gate. | Establish whether score gating reduces false proofs at acceptable check cost. | A few scalar operations per event. The bar alone can over-credit two lucky passes. |
| Guess-aware Fast-K | Add the format floor to the item prediction. Test a residual-only variant and, separately, a likelihood-gradient variant so the comparison shows what actually improved. | Smallest useful challenger when MCQs dominate and early lucky passes cause false proof. | Constant-time and replayable. Refit the threshold on dev data. The guess floor is an assumption, especially for multiple-select and poor distractors. |
| Fixed-discrimination IRT with a grid posterior | Keep the same weighted likelihood and frozen item difficulties, represent the ability posterior on a small fixed logit grid, and compare its quantile with the branch's Gaussian approximation. A plain Rasch curve with `c=0` is a useful ablation. | Best first shadow challenger if the approximation matters on very short or ambiguous answer histories. | CPU cost and state scale with grid size. Check grid boundaries and how forgetting redistributes mass. There is an existing starting point in T020's `GridPosterior` and `BetaLcb` on `wbs/5.2-t020-tier12`. |
| Bayesian Knowledge Tracing (BKT) | Maintain the probability of learned vs unlearned, update using guess/slip, then apply an explicit learning transition. Keep the same independent proof bar. | Skills with enough comparable items where repeated instruction affects the estimate. | Constant-time updates. Basic BKT treats item difficulty as interchangeable and can gain mastery from practice assumptions. Pool parameters initially. [Corbett and Anderson, *Knowledge Tracing*](https://doi.org/10.1007/BF01099821) |
| Performance Factors Analysis (PFA) | Fit a regularized logistic model over skill-tagged counts of past successes and failures. Test an item difficulty covariate and time decay as separate extensions. | Enough logs to fit interpretable success and failure effects shared across learners. | Cheap serving and offline fitting. Counts can absorb selection bias and repeated-item memorization. [Pavlik, Cen and Koedinger, *Performance Factors Analysis*](https://pact.cs.cmu.edu/koedinger/pubs/AIED%202009%20final%20Pavlik%20Cen%20Keodinger%20corrected.pdf) |
| Hierarchical IRT calibration | Shrink item difficulties toward the bank seeds or item-family estimates and share learner prior strength across related skills. Freeze or pool guessing and discrimination until responses support estimating them. | Growing banks with uneven response volume per item. | Keep serving the same IRT update through versioned parameters. Offline fitting and calibration diagnostics cost more. Validate across held-out students and item families. |
| Sequence knowledge tracing | Compare an uncertainty-aware sequence model as an offline benchmark once there are enough longitudinal logs. | Sequences might add predictive value beyond current skill state, difficulty and spacing. | Largest training, reproducibility and explanation burden. Defer serving until measured CPU and memory fit and there is a meaningful gain over the simpler baselines. [*Uncertainty-Aware Knowledge Tracing Models*](https://arxiv.org/abs/2509.21514), [2026 information-theoretic KT evaluation preprint](https://arxiv.org/abs/2610.06988) |

For Funda, try the existing IRT shadow first and guess-aware Fast-K second. Use a posterior grid to diagnose any IRT failures around sparse evidence before investing in a larger model. Every serving candidate here can use a deterministic local calculation. The first five are small scalar or fixed-grid computations. Profile the actual end-to-end path on CPU under the product budget, including persistence and replay. No model calls are needed for scoring or proof.

## How to decide with evidence

1. **Freeze the experiment.** Use the same answer IDs, timing, grading outcomes, item versions, unit definitions, difficulty seeds, and proof-eligibility data for all arms. Start with the original e12 V7, steady-K and Fast-K arms plus cautious IRT as arm d. Compare the original policies for product impact, then run a matched CARD-09 bar and evidence-filter ablation to identify the effect of the updater. Distinguish the IRT learner estimate from the parallel Elo proof score in admin.
2. **Measure both accuracy and burden.** On sim-1 and sim1b, run three seeds on the same logs before separately measuring each arm in a closed loop. Report false Proven / all proofs with denominator and uncertainty, checks per proof, unproven-but-known among testable skills, and the share blocked by the bank. With zero proofs, report the false rate as undefined and surface the coverage failure. Break out MCQ vs independently gradable answers, bank coverage, low vs high prior confidence, and goal cohorts.
3. **Evaluate predictions on their natural target.** Use each model's *pre-answer item prediction* for log loss, Brier score and reliability plots. Keep the PRD's simulation MAE ≤0.15 versus hidden truth as a separate measure. Use unseen, unassisted, held-out items for proof validation with real learners. Split by student and time and hold out question families to expose memorization. Prediction accuracy and a real no-AI post-test answer different questions. Report product claims about learning only from the latter.
4. **Check rules and stability.** Verify exact replay from versioned logs, idempotent event processing, first-attempt semantics, distinct item IDs across variants, no proof leakage from claims or repeats, failed-review transitions, and zero proof on units without enough eligible questions. Log the reason for every proof transition. Check serving latency and version rollback before changing the student-facing rule.
5. **Make the switch explicit.** Keep Fast-K proof while its launch conditions apply. When coverage reaches the PRD threshold, rerun the steady-K control. Promote IRT proof only if arm d meets the PRD limits on both cohorts and stays credible on independent checks. If the evidence remains thin or the models disagree on particular units, prioritise trustworthy item coverage and preserve the current proof policy until the comparison has enough observations.

**Verification.** The worked example was checked by running the branch's pure `belief.update` and `belief.mastery` functions. The checked-in pytest suite requires a Postgres `DATABASE_URL` with the knowledge graph loaded. That prerequisite was unavailable for this review, so the test command stopped at fixture setup. The PRD snapshot came from existing refs because Git could not write `.git/FETCH_HEAD` in this workspace.
