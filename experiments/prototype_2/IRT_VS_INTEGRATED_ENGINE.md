# Prototype 2 IRT and the integrated learning engine

**Decision.** Keep the integrated FastAPI backend and use FSRS-6 for review scheduling. Keep the integrated proof rule as the baseline while testing Prototype 2’s 3PL IRT in shadow for question selection and prediction. For the cold start, use the integrated scorer as the fallback and test a fitted Logistic Knowledge Tracing (LKT) opener when representative training data is available. The simulated handoff showed no clear improvement in final or delayed scores.

## What each branch runs

FastAPI serves the application’s HTTP endpoints. The learning engine behind those endpoints estimates ability, decides when there is enough evidence for Proven, and schedules reviews. An IRT model can run behind the same API. Fast-K is a separate term for an Elo update schedule that starts with large steps and reduces them as answers accumulate. [FastAPI documentation](https://fastapi.tiangolo.com/)

| Layer | Research branch: Prototype 2 | Integrated backend: active engine |
| --- | --- | --- |
| Source | `wbs/5.1-research` at `3767d182`, plus local research replays | `origin/wbs/6.4-unified-backend` at `ee7f8047` and `origin/wbs/5.27-engine-integration` at `2c7e2a47` default to `confident`. The inspected release ref, `origin/release/main-plus-base` at `a68af370`, defaults to `d017`. A deployment can override either default |
| Ability | Per-skill Gaussian belief over ability `theta`, with an explicit variance. A weighted, guess-aware 3PL likelihood updates it after evidence | The FastAPI adapter calls `experiments/prototype_1_3` with `V7_floor_decay`. The engine keeps Beta score summaries and an HMM mastery estimate, with a separate Elo-style proof score |
| Item difficulty | Rank-derived frozen seeds or an active version of fitted difficulty `b`. Discrimination `a` and guessing floor `c` come from format/configuration and, for MCQ guessing, option count | Pool-relative difficulty offsets from seed scores are shrunk toward zero where observations are sparse. Items missing an offset use zero. This is a frozen seed-time fit |
| Cold-start selection | Population and available grade, programme, prerequisite or self-report priors seed ability. The onboarding diagnostic prioritizes uncertain relevant skills and uses item information to pick questions | Profiles and available grades seed skill state. The existing app supplies the assessment flow and rotates review items under the D017-derived presets |
| Proven | Prototype 2’s policy combines its belief, uncertainty and qualifying answer evidence | Unified backend defaults to Proof-3 (`P1_PRESET=confident`). It requires two distinct passes, the latest result clear of a miss, and a one-sided 90% lower confidence bound of at least 0.75 on typical-item success. Release ref defaults to D017, which uses the 0.85 Elo score threshold and its distinct-pass and latest-result rules |
| Reviews | FSRS-6 models recall over time and sets dynamic due dates | D017’s fixed review ladder: 1, 3, 7, 14, 30, 60 and 120 days. The unified backend’s `confident` preset inherits it |

The unified backend’s confidence-aware Elo update is already a lightweight Bayesian logistic update. Its step size follows the scorer’s uncertainty, and uncertainty grows during inactivity. Prototype 2 adds the richer item response curve, a calibration workflow for `b`, and a separate recall model. D019’s `trusted_fast_elo` remains available as a preset. The `prototype/api/engine.py` docstring still describes D019, but `prototype/api/config.py` selects `confident` on the unified backend ref. The FastAPI tree also contains a 3PL and FSRS implementation under `prototype/api/engine2`. The normal submit path invokes its shadow worker only when `ENGINE2_SHADOW=1`. Pin the exact model for each comparison. The research branch supports optional Gaussian marginalization of predicted success, while the integrated shadow uses a point estimate in its 3PL prediction.

Source pointers: [Prototype 2 architecture](ARCHITECTURE.md), [ability update](belief.py), [item parameters](item_params.py), [onboarding diagnostic](diagnostic.py), [mastery policy](mastery.py), [memory model](memory.py). For the integration ref paths and reproducible source commands, see [Branch references](#branch-references).

## What Prototype 2 can tune in FSRS-6

The real-data replay found lower held-out Brier score (0.1975 vs 0.2005) and log loss (0.5866 vs 0.5915) for stock FSRS-6 than for the illustrative fixed ladder. It measured forecast accuracy on observed returns. [Real-data replay and limitations](../knowledge_tracing_study/review_real/RESULTS.md)

- **Per-review updates.** The scheduler loads a 21-weight vector and starts with stock defaults. For each eligible review it updates skill-level stability and difficulty, computes recall as time passes and uses the configured retention target to set the next due date. It processes at most one FSRS review per skill per UTC day. The same-day FSRS-6 update is omitted, and zero-based weight `w[19]` is unused. [Memory model](memory.py), [engine](engine.py)
- **Batch refit.** The tuner needs 1,000 eligible logged reviews by default and holds out students by stable hash (25% by default). The optimizer adjusts nine weights, at zero-based indices `0, 1, 2, 3, 8, 9, 10, 11, 20`. The other twelve retain their active values. A candidate needs to beat both the active FSRS weights and the ladder on held-out log loss by 0.002 nats. The tuner also fits a separate stability multiplier for each student. [Tuner](tuner.py), [pooled optimizer and adoption guard](../../engine/fsrs.py)
- **Scheduling and rollout.** Run `python -m experiments.prototype_2.tuner` with `DATABASE_URL` against the Prototype 2 review log. No recurring job was found for it in the inspected repository refs. A successful fit publishes a version to Postgres. A newly constructed engine loads the active weights, and historical events retain the version and stability scale they used. Existing stored due dates are not rewritten by the tuner. [Engine](engine.py), [version store](store.py)

## Two kinds of cold start

- **New learner, known items.** We need an ability estimate for this learner on this skill. IRT can start with a broad prior immediately and update it from a few fresh, unaided answers on calibrated items. Grades and prerequisites can improve the initial question choice. Keep direct evidence requirements for Proven.
- **New item or new bank.** We need difficulty estimates across learners. Four answers from one learner can improve that learner’s estimate. An item needs independent responses from multiple learners across ability levels and a reference scale. Use checked seed ranks when they predict well, with neutral or pooled defaults where ranks are unreliable.

Prototype 2’s [calibration batch](calibrate.py) uses pre-answer ability and uncertainty from qualifying single-item independent-recall answers. It shrinks updates toward the previous value, limits per-run moves, anchors the bank to the seed scale, and publishes a numbered snapshot. It fits difficulty `b`; the production-style pilot should keep `a` and `c` fixed initially. The current batch publishes when eligible new rows exist, so per-item readiness and held-out improvement are extra promotion criteria. The research [pilot fitter](../unified_loop/calibration.py) exercises those ideas with separate development and validation responses.

## What the replays support

| Research replay | Result | Implication |
| --- | --- | --- |
| Four-question diagnostic, 5,450 common reserved responses | Brier score was 0.2097 for current Laplace IRT, 0.2024 for a Fast-K Elo picker feeding IRT, and 0.1898 for an LKT picker feeding IRT. Lower is better | LKT is the stronger opening challenger in this replay. The IRT updater still received each observed answer once |
| Independent difficulty release, 30,940 calibration-audit answers | Brier was 0.3002 with authored ranks, 0.2244 with neutral seeds and 0.2200 with fitted difficulty | Calibrating items helped forecasts in this stress test. Hidden and authored demand were nearly uncorrelated by design |
| Four-engine durable-recall replay | Prototype 2 scored 74.57% final and 70.97% delayed versus 73.03% and 69.70% for the pinned integration baseline. Prototype 2 used 998 versus 704 study minutes per case. False first proofs were 12.99% and 13.65% | The policy bundles used different study time and proof rules. The pinned integration arm used D017. These figures do not compare IRT directly against Proof-3 |
| Evidence-gated LKT-to-IRT rollout | Delayed score was 66.65% versus 67.47% for staged LKT-only. The paired difference was −0.81 points, with a 95% interval of −2.22 to +0.60. Adding a learner variance cutoff of 0.40 blocked every switch | A fixed answer count or a tight variance cutoff is a weak basis for rollout. Keep LKT-only and IRT-from-start as controls |

These are synthetic replays. They support testing the mechanisms under controlled conditions. Preference for a student-facing policy should come from comparable proof, effort, and delayed performance on independent student data. [Replay methods, tables and receipts](../unified_loop/README.md)

## How to try a hybrid

1. **Keep the decision layer stable.** Use the same integrated API, Proven rule and FSRS review policy across selector arms. Compare the existing selector with an LKT opener trained on representative development responses. LKT can use prior successes, failures and recency even when a particular question has thin data. The integrated scorer is the fallback while training data is sparse. Fast-K is worth retaining as a low-cost comparison arm. [LKT methodology](https://arxiv.org/abs/2005.00869)
2. **Calibrate in the background.** Allocate some fresh, checked items across learners and ability bands. Use stable reference items, unaided first attempts, separate development and audit cohorts, and versioned item IDs. Promote individual items only when there is adequate exposure and precision and their estimates improve held-out forecasts against seed baselines. The research pilot’s 12-answer minimum and item variance limit of 0.50 are starting values to validate on local data. Revalidate materially edited items.
3. **Test IRT where both learner evidence and item coverage support it.** Start a shadow IRT state from the same prior and replay the accepted answer history once, with the item version recorded. The existing readiness experiment used four distinct clean answers on calibrated items and three fresh calibrated items available for the slot. Use those as pilot settings to tune. Keep the cold-start selector for sparse skills and uncalibrated items. Replaying on a new snapshot should build a separate candidate state while retaining the original version for audit.
4. **Promote only on a measured win.** Compare forecasts on identical held-out evidence and compare question selection in matched pilot arms for the current selector, LKT-only, IRT-from-start and hybrid. Measure Brier or log loss on fresh items, false-Proven rate and proof coverage, time to proof, study minutes, and delayed unaided performance. Judge false proofs against an independent assessment. The admin shadow metric measures disagreement with the active engine. Check forecast changes at handoff and report sparse skills separately. During the pilot the active engine remains the sole writer of proof, review and plan state. A feature flag can restore its selection path immediately.

For the first pilot, use **calibrated IRT as a shadow predictor and optional selector on qualified items**, with the integrated proof rule and the same FSRS scheduling policy across arms.

## Branch references

The inspected backend sources can be read from the research checkout without switching branches.

```bash
git show origin/wbs/6.4-unified-backend:prototype/api/config.py
git show origin/wbs/6.4-unified-backend:prototype/api/main.py
git show origin/wbs/6.4-unified-backend:prototype/api/engine.py
git show origin/wbs/6.4-unified-backend:experiments/prototype_1_3/kt_engine.py
git show origin/wbs/6.4-unified-backend:experiments/prototype_1_3/settings.py
git show origin/wbs/6.4-unified-backend:prototype/api/engine2/belief.py
git show origin/wbs/6.4-unified-backend:prototype/api/engine2/router.py
git show origin/wbs/6.4-unified-backend:docs/backend/DECISIONS.md
git show origin/wbs/5.27-engine-integration:prototype/api/config.py
git show origin/release/main-plus-base:prototype/api/config.py
```

Research implementations: [diagnostic models](../unified_loop/diagnostic_models.py), [batch calibration experiment](../unified_loop/calibration.py), [handoff and routing policy](../unified_loop/readiness_loop.py), [staged comparison receipt](../unified_loop/results_readiness_handoff_comparison.json). The [earlier algorithm comparison](ALGORITHM_COMPARISON.md) uses the pinned integration baseline.
