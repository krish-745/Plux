# Next-question architecture: LKT, IRT and Fast-K Elo

**Purpose:** Explain how the learning loop could choose the next question, what each model uses, and what the experiments have measured so far.

**Status:** This is an architecture proposal and research summary. It is not a statement that this exact loop is deployed, nor a final production decision. The current results support trying LKT as an initial picker with IRT running in the background. They do not establish that switching to IRT is always beneficial.

FSRS remains the selected review component for this proposal. Mastery verification remains a separate decision from choosing practice questions.

## 1. The overall loop

```text
Student opens a skill
    ↓
Load student history, eligible questions and the frozen item-parameter version
    ↓
Initialize LKT state and an IRT ability estimate + uncertainty
    ↓
Decide the activity: diagnostic, practice, due review or independent proof
    ↓
Build the allowed question pool
    ↓
Use the selected routing policy to score candidate questions
    ↓
Ask one question and grade the response
    ↓
Record an event with the evidence and model/version information
    ↓
Update LKT and shadow IRT from the eligible answer
    ↓
Pass eligible proof evidence to the independent mastery gate
    ↓
Use FSRS for review scheduling; repeat the loop
```

The algorithm's prediction is made **before** the answer is seen. The student's answers then update the models for the next question. In the proposed design, IRT can track ability from the first eligible answer even when LKT or Fast-K Elo is choosing questions.

The router first filters for the right skill and activity, prerequisites, available and trusted material, freshness/repeat rules, time available and any proof-bank restrictions. It then ranks the eligible questions. If no suitable question exists, it should return an explicit no-question or fallback outcome rather than inventing one. The router's estimate does not itself award mastery.

## 2. Four routing options

| Option | Who chooses the next question? | What happens to IRT? | Status |
| --- | --- | --- | --- |
| **A. LKT alone** | LKT throughout practice | IRT can still track ability in shadow; it does not take control | Experimental LKT picker and shadow tracking exist. |
| **B. LKT → IRT** | LKT initially; IRT only if a readiness rule is met | IRT updates from the first eligible answer | Several experimental handoffs exist; none is a validated universal switch rule. |
| **C. Fast-K Elo → IRT** | Fast-K Elo chooses during the opening; then IRT chooses | IRT updates during the opening | A fixed-opening research comparator exists. An evidence-gated version needs further validation. |
| **D. Laplace IRT** | IRT throughout | IRT estimates and updates ability and uncertainty | Prototype-style implementation and baseline comparisons exist; the standalone toy picker is not a complete deployed-engine reproduction. |

“LKT alone” here refers to **who controls practice selection**. It does not mean we must turn off IRT, the separate mastery gate or FSRS.

The historical Fast-K opening and the Fast-K **proof** rule are distinct. The first is a research option for choosing early questions. The second is an optional integration-code mastery/proof variant. Using an Elo score to pick a question does not automatically prove mastery.

## 3. LKT: how the starting picker works

LKT is a logistic prediction model: it takes the student's previous evidence and the candidate question's available information, and estimates the probability that the student will answer correctly. It does not directly select an item; the **picker** applies a policy to its predictions.

For the short-sequence LKT used in the historical diagnostic comparison, the features are:

| Input | What it represents |
| --- | --- |
| Intercept | A pooled starting tendency learned from the development data. |
| Question difficulty `b` | The available difficulty estimate for the candidate question. If uncalibrated, use the declared neutral or weak-prior policy. |
| Guessing/format input `c` | The question's assumed chance-guessing value; in this historical LKT it is an input feature, not a validated probability floor. |
| Prior successes | Weighted past correct evidence for the learner and skill, using `log(1 + successes)`. |
| Prior failures | Weighted past incorrect evidence, using `log(1 + failures)`. |
| Recent-answer trace | A compact summary that gives recent answers more weight: `trace = 0.5 × old_trace + weight × (+1 for correct, −1 for incorrect)` in that historical model. |
| Fitted coefficients | Weights fitted from separate development histories, then frozen for the evaluation. |

The prediction has the form `sigmoid(weighted sum of features)`. At the start, success/failure counts and the trace are zero, so the model relies on pooled coefficients and available question features. After grading, it updates the counts and trace using the eligible evidence weight. Hints, retries, rapid guesses and partial evidence need the common evidence policy; they must not silently become clean independent proof.

There are **multiple LKT implementations in these experiments**. The five-arm practice study uses the recency-count implementation in `predictors.Counts`, with a `0.7` trace decay and a guessing floor in its probability formula. The historical diagnostic model above uses `0.5` and treats `c` as a feature. The latest dynamic-calibration simulation also uses the recency-count implementation. Their scores and coefficients are not interchangeable. Full time-aware LKT/DAS3H is not implemented by that short-sequence model.

### How a practice picker uses LKT

Suppose LKT predicts that three eligible questions have success chances of 90%, 70% and 40%. A policy targeting 70% would pick the middle question, subject to the pool constraints. **70% is an experimental target**, not a proven optimal difficulty. A diagnostic can use a different objective: for example, select a question that is expected to reduce uncertainty.

When every new question has the same neutral difficulty and no other distinguishing features, LKT predicts the same value for each. The picker then needs an explicit deterministic or diversity-aware tie-breaker; the model cannot know which question is truly harder from identical inputs.

### Concrete cold-start example from the latest simulation

In the dynamic-calibration run, before any answers or item calibration, the fitted pooled LKT predicted about **59.3%** for neutral questions. While difficulty stayed neutral, the next prediction was about **67.9%** after one correct answer or **48.0%** after one incorrect answer. These are values from that particular fitted simulation, not general LKT defaults.

## 4. IRT and the Laplace approximation

IRT models the learner and the question separately. For each learner–skill pair, the prototype-style model tracks:

- **Ability `θ`:** the current estimate of the learner's level on that skill.
- **Variance `v`:** how uncertain that estimate is.
- **Question parameters:** difficulty `b`, discrimination `a` and guessing floor `c`, from a frozen item-parameter version or a documented cold-start fallback.
- **Evidence:** the answer and its eligible weight, including the relevant help, retry and timing rules.

The 3-parameter probability model is approximately:

```text
P(correct) = c + (1 − c) × sigmoid(a × (θ − b))
```

The prototype can also account approximately for uncertainty in `θ` when predicting. After an eligible answer, its Laplace/Fisher-scoring update adjusts `θ` and `v`. A correct answer tends to move the ability estimate upward; an incorrect answer tends to move it downward. How much it moves depends on the question, the prior uncertainty and evidence weight.

IRT can be used in two different ways:

1. **Ability tracking:** update `θ` and uncertainty in the background from the first answer.
2. **Question selection:** use IRT predictions for a practice target, or use an information criterion for diagnostics.

Those roles can be enabled independently. A concentrated IRT belief is not, by itself, an independent mastery proof.

## 5. Fast-K Elo: the early alternative

Elo keeps a rating for a learner–skill pair. It compares the actual answer with its predicted chance of success and updates the rating:

```text
new rating = old rating + K × evidence weight × (actual result − predicted probability)
```

**Fast-K** uses a larger `K` when little evidence exists, so early answers move the rating faster. In the historical diagnostic comparator, `K = max(0.20, 1 / sqrt(n + 1))`, where `n` counts accepted observations. The guess-aware variant uses the item's guessing value in its predicted probability.

The advantage is speed and simplicity. The risk is that a lucky guess, slip or poorly calibrated question can move the rating too much. Elo does not provide the same explicit posterior variance as the IRT model. Fast-K for routing is a comparison arm; it must not be confused with the separately configured Fast-K proof gate.

## 6. How a handoff would work

For **LKT → IRT** or **Fast-K → IRT**:

1. Start the selected opening predictor and initialize IRT.
2. Let the opening predictor rank eligible practice questions. Update both that predictor and IRT once per eligible answer.
3. Evaluate a readiness rule using the quality and amount of evidence, availability and version of calibrated items, and IRT uncertainty. Fit and freeze candidate rules on development data.
4. If the rule supports a switch, use IRT to rank subsequent eligible questions. Keep a fallback for missing or unreliable item parameters.
5. If the rule is not met—or evidence does not show a benefit—continue with the starting predictor. Do not force a switch after a fixed number of answers.

A fixed four-answer opening in the historical experiment was an **experiment setting**, not the recommended universal handoff rule. In the later five-arm test, the real-data development rule used four prior item-seen observations and variance at most `0.65`; “item seen” was only a calibration proxy. In the dynamic simulator, the development-selected rule was **never switch**. Neither threshold is validated for production.

If a new item-calibration snapshot is published, record its version. If the implementation re-estimates IRT from prior answers under the new snapshot, replay only evidence available at that point and preserve proof/review receipts. The dynamic simulation does this replay; this behavior should not be assumed for every existing runtime path without checking it.

## 7. Scores available now

### A. Shared real-data answer prediction

FORGET-SE: the same **1,488 observed responses from 33 held-out learners**, using one common item-calibration condition and an assumed zero guessing floor. Lower Brier and log loss are better. All arms predict the question actually asked; this does **not** compare what students would learn under different chosen questions.

| Experimental arm | Brier | Log loss | IRT-selected events after handoff |
| --- | ---: | ---: | ---: |
| Laplace IRT control | 0.2005 | 0.5851 | — |
| LKT throughout | 0.1985 | 0.5789 | — |
| LKT → IRT | 0.1985 | 0.5786 | 534 |
| Fast-K → IRT | Not run in this same five-arm real-data comparison | Not run | — |

The paired 95% Brier-difference intervals versus IRT include zero for both LKT arms. Ordering, skill identifiers, assistance and first-answer semantics in this source are not independently verified. [Five-arm results](five_routing/RESULTS.md).

### B. Historical four-question simulated diagnostic

This is a **different experiment**, using 5,450 common reserved simulated responses. It is useful for comparing the four requested models within that experiment; do not mix its numbers directly with the real-data table above.

| Model/arm | Brier ↓ |
| --- | ---: |
| LKT alone | 0.1843 |
| LKT → IRT | 0.1898 |
| Fast-K Elo → IRT | 0.2024 |
| Current Laplace IRT | 0.2097 |

The historical LKT and Fast-K handoffs use the fixed four-answer opening described above. The original simulator used authored difficulty in its response generator, so the results are not evidence of a real-student learning gain. [Historical diagnostic details](../unified_loop/README.md#cold-start-diagnostic-models).

### C. Later dynamic-calibration simulation

A separate simulator generates independent background-student responses, publishes progressively updated item-difficulty snapshots and evaluates held-out learners. The environment imports none of the routing algorithms. One world follows an IRT-like response law; other worlds use nonlinear and memorizer behavior. Only the real training response rate informed one parameter, and the simulator has not been validated for real learning.

At the last calibration stage, lower-is-better Brier scores on the same fixed simulated questions were:

| Simulated world | LKT | IRT |
| --- | ---: | ---: |
| IRT-like | 0.1818 | 0.1805 |
| Nonlinear | 0.2014 | 0.2000 |
| Memorizer | 0.2170 | 0.2211 |

IRT was slightly better in two worlds at that stage, but the advantage was not consistent across earlier stages. Later stages also have more learner answers, so they do not isolate question-calibration improvements alone. The development procedure selected **never switch**; its separate switching sensitivity did not establish a clear fresh-assessment advantage. [Dynamic-calibration results](dynamic_calibration/RESULTS.md).

### D. Historical full-loop simulation

The historical full-loop replay included separate proof and review behavior. It compared 384 cases; actual study minutes differed across arms. Percentages below are **correct answers per assigned question**, not Brier scores and not real-student outcomes.

| Opening | Final | Delayed | Minutes/case | Genuine / false first proofs |
| --- | ---: | ---: | ---: | ---: |
| Current unified IRT | 67.92% | 67.01% | 598.0 | 173 / 7 |
| LKT opening → IRT | 68.30% | 67.63% | 593.4 | 206 / 4 |
| Guess-aware Fast-K opening → IRT | 68.30% | 67.20% | 600.6 | 153 / 6 |

The paired final and delayed score intervals for LKT versus the unified baseline included zero. These figures do not establish a production winner. [Full-loop results](../unified_loop/README.md#diagnostic-and-full-loop-results).

## 8. Proposed architecture to take forward

Use **LKT as the initial experimental practice picker**, with pooled parameters for cold starts and a versioned item-difficulty input. Start **Laplace IRT in shadow on the first eligible answer**. Keep the independent proof gate and FSRS review component separate.

Compare LKT throughout against an evidence-gated LKT → IRT policy, with IRT-only and Fast-K → IRT as controls. Keep the question pool, evidence rules, item versions, proof gate and review policy fixed for a fair full-loop comparison. Do not declare a universal handoff threshold or claim a real learning gain from the current tests.

Before production selection, verify real answer/help/time semantics, calibrate items on separate learners, validate readiness and predictive calibration on held-out learners, and evaluate alternative pickers with matched time and independent fresh and delayed assessments. Retain a safe fallback when the bank or item calibration is insufficient.

## 9. Implementation references

- Historical LKT, Fast-K and handoff code: [diagnostic_models.py](../unified_loop/diagnostic_models.py).
- Prototype IRT probability and update: [belief.py](../prototype_2/belief.py).
- Prototype evidence weighting: [evidence.py](../prototype_2/evidence.py).
- Practice-only five-arm comparison: [five_routing](five_routing/README.md).
- Independent dynamic-calibration simulation: [dynamic_calibration](dynamic_calibration/README.md).
- Original user-supplied implementation plan: `~/Downloads/Funda_Early_Stage_Knowledge_Tracing_Implementation_Plan.md`.
