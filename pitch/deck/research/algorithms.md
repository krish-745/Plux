# Core-loop algorithms: everything shipped and everything tried

Working notes for the deck's "Algorithms" appendix section. Every number here was checked against the result file or code named in its row (5.1 research branch, `experiments/`, and the v2-final-demo copy of `core_loop_final`). Slides follow the slide rules: no paths, versions or dates on the slide itself; plain names; "simulated" wherever the learners are modelled.

Reading rules carried over from `coreloop_evidence.md` §4 apply here too: replay measures prediction, not learning; simulated numbers say "simulated"; don't present 0.4278 as what ships; the anchored calibration was chosen for scale stability, not because it scored best.

Plain dataset names: DBE-KT22 = "1,261 university students, databases course"; CodeBench = "748 first-year programming students"; KDD Cup 2010 = "algebra tutor logs"; ASSISTments = "maths homework logs"; FORGET-SE = "a 186-student course with a final exam"; XES3G5M = "a large maths practice dataset".

---

## Part A. What ships (code: `experiments/core_loop_final`, identical on 5.1 and v2-final-demo)

### A1. Ability model: 1PL IRT with a guess floor and a learner prior (models.py)
- Chance of a first-try right answer: `p = c + (1 − c) · σ(z)`, `z = (θ − b) / √(1 + π·v/8)` (the √ term widens the prediction when the ability is uncertain).
- Guess floor `c`: MCQ = 1 / options (0.25 if unknown), multi-select 0.10, everything else 0.02.
- After each first try (Laplace / MAP, 3 Newton steps):
  - evidence weight `w = 0.7^hints` (× 0.5 if the solution was revealed)
  - prior variance `v₀ = min(0.5, v + 0.010)` (process noise 0.010, start variance 0.5)
  - `q = σ(t − b)`, `p = c + (1−c)q`, `r = (1−c)q(1−q)`
  - `grad = w(y − p)·r / (p(1−p)) − (t − θ_old)/v₀`; `info = w·r² / (p(1−p)) + 1/v₀`
  - `t ← t + clip(grad/info, ±0.60)`; then `θ = t`, `v = 1 / (1/v₀ + w r²/(p(1−p)))`
- A new skill starts at the learner-wide ability (shrink 1.0): `θ_skill = θ_learner`, `v = 0.5`.
- Learner-wide ability (Elo with a fast-then-slow step): `θ_g ← θ_g + max(0.1, 1/√(n+1)) · (y − p)`.
- Evidence (DBE-KT22, 299,566 answer×skill events, 5-fold CV grouped by student): log loss **0.4291**, AUC **0.804**, ECE **0.017**; year split 0.4211. After tuning 0.4278 (hint factor 1.0 in the tuned arm; release keeps 0.7).

### A2. Picking the next question (core.py)
- Order: review re-check → due review → proof confirmation → practice.
- Practice: aim at **p = 0.70**. Among items with |p − 0.70| ≤ 0.20, take the one with the fewest answers (it feeds calibration), then closest to 0.70. If none is in the band: closest to 0.70, then most information `I = ((1−c)q(1−q))² / (p(1−p))`. Unseen items first; when they run out, least-shown.
- Proof confirmation: same target, a fresh question (holdout first).
- Reviews and the review re-check: aim at **p = 0.90**, band 0.08, fresh first. (A 70% item fails 3 in 10 even for a learner who remembers.)

### A3. Question difficulty (items.py, nightly.py)
- Starting difficulty from the 1–10 rating: `b₀ = (d − 5.5) / 1.5` (about −3 to +3).
- Nightly at 03:00, per question with new clean answers (first exposure, first try, no hints, not a fast guess): 5 Newton steps on the 3PL likelihood with a Gaussian prior N(b₀, 4.0):
  - `a_eff = a / √(1 + π a² v_learner / 8)`, `P = c + (1−c)σ(a_eff(θ − b))`
  - `b ← b + (g − (b − b₀)/4.0) / (1/4.0 + info)`, each run moves b by at most 3.0
- A question counts as calibrated after **3** answers.
- Anchor: all calibrated questions shift together so that mean(b − b_seed) = 0 (the whole bank, not just tonight's).
- Evidence: live log loss on "new" questions **0.4747** (old: anchor only tonight's) → **0.4378** (anchor whole bank, default settings) → 0.4398 in the release run with re-tuned settings; true difficulty 0.4292. Held-out folds with tuned settings: 0.4258 → 0.4239; first 100 answers 0.4582 → 0.4470. Warm-up by answers per question: 0–9 0.5449 · 10–29 0.4627 · 30–99 0.4553 · 100–299 0.4508 · 300+ 0.4256. Teacher rating vs true difficulty: correlation 0.26 → 0.98 after calibration. No anchor scored 0.4190 (tuned) / 0.4342 (default); anchoring kept for scale stability.

### A4. How each answer counts as evidence (mastery_b1pl.py credit())
- Wrong: credit y = 0, weight w = 1. Revealed solution: y = 0, w = 0.5.
- Right: y = 1, then × 0.7 per hint (worked-step hints count twice) · × 0.5 per extra attempt (0.85 for code and long answers) · × 0.8 if a lesson on the skill was opened since the last answer · × 0.85 if the answer was changed before submitting · × 0.85 if slower than 2× expected time.
- Weight: × 0.5 for a fast MCQ right (< 0.2× expected) · × 0.5 for a question seen before · × 1.25 for a second miss in a row.

### A5. Mastery and the proof rule: B1PL (mastery_b1pl.py)
- Posterior over ability on a 221-point grid, θ ∈ [−5, 6], prior N(0, 1.5²).
- Update: `post(θ) ∝ post(θ) · P(θ)^(w·y) · (1 − P(θ))^(w·(1−y))`, `P(θ) = c + (1−c)σ(θ − b)`.
- Forgetting: `f = 0.5^(days/30)`; `post ← f·post + (1−f)·prior`.
- Mastery = P(the student gets a typical question right with chance ≥ 70%) = posterior mass above `b_ref + ln(0.7/0.3)` (= b_ref + 0.847), b_ref = median difficulty of the skill's bank.
- **Proven**: mastery ≥ **0.80**, ≥ 2 clean passes (first try, no hint, new question) from ≥ 2 question families, then **1 fresh unaided confirmation** right.
- **Advanced proven**: mastery at the hard band (top third of difficulty) ≥ 0.90, + 2 hard questions right unaided, 1 of them timed.
- A lapse resets the posterior to the prior.
- Evidence (real, held-up proxy = share right on the next 3 new questions after the proof; "didn't hold up" = under half right):
  - Databases (1,261 students): held up **0.899**, didn't hold up **3.3%**, coverage 34.1%; "finished the work" 0.711 / 7.1% / 87.9%; old score rule 0.860 / 7.6% / 44.6%.
  - Algebra tutor (342 students): **0.902 / 4.8%** vs finished 0.815 / 14.1%.
  - Programming (748 students): **0.709 / 23.4%** vs finished 0.576 / 37.0%. Independent topic test: within-topic AUC proof rule **0.636**, old score 0.571, "70% after 3" 0.558, BKT 0.554.
  - Simulated (300 learners × 3 seeds, 30 days): proof rule 93.2% masters caught / 6.0% wrong badges / median 10 questions; old score rule 90.6% / 1.9% / 7; at 0.90: 93.8% / 3.9% / 13.

### A6. Memory model for reviews: FSRS-7 (fsrs7.py; official FSRS-7 port, checked against reference vectors to 1e-11)
- A card is a slow memory S, a fast memory S_f and a difficulty D (1–10); 34 weights.
- Recall t days after the last answer blends two power curves:
  - `R = (w₁·r₁ + w₂·r₂)/(w₁ + w₂)`, `r₂ = (1 + k₂·t)^(−d₂)`, `k₂ = (w₂₆^(−1/d₂) − 1)·e^((D−5)(w₃₂−0.3)) / S`; r₁ the same shape on S_f; blend weights `w₁ = w₂₇·S_f^(−w₂₉)`, `w₂ = w₂₈·S^(w₃₀)·e^((D−5)(w₃₁−0.5))`.
- After a pass: `S' = S·(1 + e^(w₀−1.5)·(11 − D)·S^(−w₁)·(e^((1−R)w₂) − 1)·bonus)` (Hard/Easy bonus); after a fail: `S' = min(S, w₃((S+1)^(w₄) − 1)·e^((1−R)w₅))`. The fast trace uses the next block of weights.
- Difficulty: `D' = 0.01·D₀(Easy) + 0.99·(D − w₆(g − 3)·(10 − D)/9)`.
- Next review: the time until R falls to **0.90** (at least 1 day). Every answer counts, same-day ones included.
- Grades: wrong = Again, right with a hint or slow (> 1.5× expected) = Hard, else Good. The card starts at Good when the skill is proven.
- Evidence (DBE-KT22, 12,345 later-day review targets, 5-fold CV): **0.5508** (shipped setup) vs FSRS-6 standard 0.5996, FSRS-6 + same-day 0.5811, FSRS-7 without same-day 0.5687, old ladder 0.6450, flat guess 0.5442. Same-day answers: −0.018, better in 5 of 5 folds. Second dataset (maths homework, 631 repeat answers, 69 held-out learners): FSRS Brier 0.1975 vs ladder 0.2005, Δ −0.0030 [−0.0059, −0.0002].

### A7. Two-strike reviews and the nightly refit (reviews.py, fsrs7_tune.py)
- Two strikes: a failed due review → "at risk" → one fresh re-check aimed at 90%. Pass → retained. Fail → lapsed: back to practice, mastery reset, card kept.
- Nightly refit: loss = log loss of `p = 0.25 + 0.70·R` on later-day reviews; 25% of learners held out by hash; coordinate descent on 31 weights with multiplicative steps 50% / 25% / 10% and a pull toward the standard weights.
- Ships new weights only if all three hold: ≥ **1,000** reviews; held-out log loss better by ≥ **0.002**; recall(1 day) − recall(30 days) ≥ **0.05**.
- On the public data the tuned weights scored 0.513 vs 0.544 held out but forgot only 0.023 in a month, so the guard refused them (students did better after longer gaps: 1 day 0.741 → 31+ days 0.800).

### A8. Guards on the input
- **Fast guess** (behavior.py): first try faster than max(2 s, 0.15 × expected time) and either wrong or on a guessable question (c ≥ 0.10). It moves neither ability nor difficulty. Maths homework logs: 2.6% of 5,852,249 first tries flagged; flagged right 17.0% vs 70.2%.
- **Stuck** (stuck.py): ≥ 5 practice answers this episode, ≤ 1 of the last 4 right first time, and mastery rose < 0.05 across those 4. Flag only (moving the student on cost proofs in the simulator).
- **Next skill**: due reviews first; else the first unproven skill whose prerequisites are proven or score ≥ 0.60.

### A9. Where a skill starts (planner/prior.py; onboarding and planner path, not per answer)
- Relative ability `r = θ − b_ref`, population N(0, 1).
- Each source i gives a mean mᵢ and variance vᵢ: a course grade `z = clip((g − 0.70)/0.15, ±2.5)`, `m = 0.5·z`, `v = 1 − 0.5²`; a passed core course `ρ = 0.9 × 0.5`; a tested prerequisite pulls down with ρ 0.6 and up with ρ 0.2.
- Combined by precision: `P = 1 + Σ(1/vᵢ − 1)`, `r₀ = Σ(mᵢ/vᵢ)/P`, `v₀ = max(1/P, 0.35)`. Nothing here ever makes a skill proven.
- Why a starting point matters (DBE-KT22): every model that starts from the student's known ability scores 0.4285–0.4306; every cold start 0.438–0.439.

---

## Part B. Tried and not shipped

### B1. Next-answer models (DBE-KT22, 299,566 events, 5-fold CV by student; log loss, lower is better)
| Model | Maths (as coded) | CV log loss | AUC | Verdict |
|---|---|---|---|---|
| Fast-K Elo, from learner ability | `R ← R + max(0.2, 1/√(n+1))(y − p)`, p = c+(1−c)σ(R − b) | 0.4285 | 0.803 | Tied; no uncertainty estimate |
| 1PL IRT, exact grid, learner prior | 41-point posterior, multiply by p or 1−p | 0.4287 | 0.804 | Tied; slower |
| **1PL IRT, Laplace, learner prior (ships)** | A1 | **0.4291** | 0.804 | Ships |
| LKT refit on this data | `p = c+(1−c)σ(β·[1, b, ln(1+wins), ln(1+fails), trace, learner wins, learner fails, learner trace, first])`, trace ← 0.7·trace + (2y−1) | 0.4306 | 0.800 | Close; the alternative |
| Fast-K Elo, cold start | as above from 0 | 0.4382 | 0.791 | Old opener |
| PFA | `σ(β₀ + β_b·b + β_w ln(1+wins) + β_f ln(1+fails))` | 0.4387 | 0.789 | Cold |
| 1PL grid, cold | | 0.4390 | 0.792 | Cold |
| 1PL Laplace, cold | | 0.4394 | 0.792 | Cold |
| LKT with another dataset's weights (shipped until replaced) | 9 features as above | 0.4402 | 0.796 | Replaced; worst calibration (ECE 0.032) |
| LKT → IRT switch | LKT until variance ≤ 0.50 and ≥ 4 clean answers | 0.4402 | 0.796 | Fired on 14 of 299,566; removed |
| Difficulty only | p from b alone | 0.4443 | 0.783 | Reference |
| BKT, pooled fit | `p = K(1−s) + (1−K)g`; `K ← post + (1−post)·learn` | 0.5279 | 0.605 | Barely beats flat |
| Flat pass rate | | 0.5395 | 0.493 | Reference |
| Day one (teacher ratings only): IRT 0.5392, LKT 0.5403, LKT refit 0.4973 | | | | No model beats flat on day one |
- Relaxed switch: handing over at variance 0.6 / 0.7 / 0.8 switched 1.9% / 9.0% / 16.5% of answers → 0.4399 / 0.4395 / 0.4389, never better than IRT from the start.
- A leak (two-skill questions let the second prediction see the answer) made the old model look better (0.4224 vs 0.4280). Fixed: 0.4402 vs 0.4291; a test pins it.
- Earlier comparison on a 186-student course (Brier, real logs): LKT 0.1978, PFA 0.1984, Laplace 1PL 0.2005, Fast-K 0.2016, grid 1PL 0.2024, BKT fitted 0.2354, BKT default 0.3070.
- Large maths practice dataset (Brier): LKT 0.1284 (AUC 0.801), Fast-K 0.1416, BKT 0.1586 (worst); a learner prior took Fast-K and IRT to about 0.129.

### B2. Hand-overs and pickers
| Tried | Rule | Result | Verdict |
|---|---|---|---|
| LKT → IRT, PFA → IRT (real logs, 186 students) | hand over when ≥ n calibrated clean answers and IRT variance ≤ v (chosen n 4, v 0.65) | Brier 0.1985 / 0.1989; vs IRT interval −0.0046 to +0.0011 | No reliable gain |
| Same hand-over, closed-loop simulation | | The development run chose "never switch" | Removed |
| Blend LKT + grid IRT | `p = w·p_LKT + (1−w)·p_grid`, w by development error | simulated fresh accuracy within noise of the fixed order (intervals include 0) | Inconclusive |
| Gate LKT/grid by IRT variance | grid if variance ≤ τ, τ ∈ {0.2 … 1.1} | simulated, within noise (intervals include 0) | Inconclusive |
| Information-gain picker | `I = H(E[p]) − Σ mass·H(p)` | simulated accuracy 47.5% vs fixed order 47.6% | No gain |
| Fixed-opening / staged hand-over (four-engine simulation, 384 cases) | | final accuracy IRT+FSRS 75.42%, old engine + ladder 73.87%, LKT opening 69.07%, unified loop 68.69% | IRT route chosen |

### B3. Question-difficulty methods
| Tried | Maths | Result | Verdict |
|---|---|---|---|
| Teacher rating, never calibrated | b = (d − 5.5)/1.5 | live log loss 0.545 | Day-one only |
| Anchor only tonight's questions (old code) | shift tonight's b so their mean(b − seed) = 0 | 0.4747 | Bug: erased learning |
| Shifted starting values, old anchor | | 0.4725 | Replaced |
| No anchor | | 0.4342 default · 0.4190 tuned | Best score; scale drifts |
| **Anchor whole bank (ships)** | A3 | 0.4378 default · 0.4239 tuned | Ships |
| Earlier, 186-student course (Brier): neutral b = 0 0.2444; shrunk pass rate `p = (s+10)/(n+20)`, `b = −logit p` 0.2024; anchored joint 1PL MAP 0.2019; fixed-parameter 3PL MAP (257-point grid + golden section) 0.2085; prototype batch 0.2095 | | | Inconclusive |
| Feature ridge prior for brand-new questions (large maths dataset) | standardised features → PCA 64 → ridge (α by 5-fold CV) | new-question Brier 0.1426 vs neutral 0.1669 (fitted 0.1249) | Weak but usable fallback |
| Background re-fit (simulated) | anchored 1PL refit as learners arrive | difficulty RMSE 0.839 → 0.281 | Simulation only |

### B4. The old score rule: S2 Signal-Elo (mastery.py; shipped before the proof rule)
- `θ ← clip(θ + K_n·w·(y − σ(θ − b)), ±8)`, `K_n = 2.0 / (1 + 0.1·n_eff)`, `b = 0.5(d − 5.5)`; forgetting `θ ← θ·2^(−days/30)`; score = σ(θ).
- Credit: hint 0.5 (nudge) / 0.25 (worked step), retry 0.5, slow ×0.7.
- Ready at score ≥ 0.75 with ≥ 3 real answers; same two-clean-pass gate and fresh confirmation.
- Real: databases 0.860 held up / 7.6% didn't / 44.6% coverage. Simulated: 1.9% wrong badges, 90.6% caught, median 7 questions.

### B5. Proof rules on real data (databases course, 73,059 student×skill streams; held up / didn't hold up / coverage)
| Rule | Maths | Held up | Didn't | Coverage |
|---|---|---|---|---|
| **Proof rule (B1PL 0.80, every signal)** | A5 | **0.899** | **3.3%** | 34.1% |
| B1PL at 0.90 | | 0.895 | 3.0% | 22.3% |
| B1PL right/wrong + difficulty only | | 0.892 | 4.0% | |
| LKT predicts ≥ 0.80 | | 0.879 | 4.2% | 6.7% |
| S1 Signal-Beta | Beta(1,1) on weighted credit, bar 0.80 | 0.883 | 5.5% | 23.6% |
| S4 Signal-Grid | 161-point 1PL grid | 0.870 | 6.3% | 38.3% |
| S2 defaults | B4 with bar 0.80 | 0.869 | 6.9% | 39.1% |
| Old score rule (S2 0.75) | B4 | 0.860 | 7.6% | 44.6% |
| BKT P(known) ≥ 0.95 | | 0.855 | 6.8% | 23.7% |
| Elo on clean answers ≥ 1.5 | | 0.852 | 6.1% | 6.7% |
| S3 Signal-BKT | | 0.849 | 8.9% | 49.7% |
| 3 clean right on 3 different questions | | 0.845 | 7.8% | 74.6% |
| 3 right in a row | | 0.844 | 7.9% | 75.6% |
| S2 cut 0.80 (bar 0.85) | | 0.836 | 8.5% | 6.3% |
| SPRT on 1PL | | 0.818 | 11.4% | 17.8% |
| Bayes grid 1PL, P(θ > logit 0.8) ≥ 0.8 | | 0.817 | 5.9% | 4.4% |
| Finished the work | | 0.711 | 7.1% | 87.9% |
- Signals matter: algebra tutor, right/wrong only 10.3% → every signal 4.8% didn't hold up.

### B6. Proof gates in a toy world (simulated; mastery = reference success ≥ 0.60; "false" = share of proofs given to non-masters)
| Gate | Maths | Proofs | False | Coverage |
|---|---|---|---|---|
| 4 of last 5 right | count ≥ k | 162 | 77.8% | 92.3% |
| Streak of 4 | last 4 right | 120 | 73.3% | 82.1% |
| Elo | `R ← R + k(y − p)` ≥ 1 | 139 | 77.0% | 82.1% |
| Guess-aware Elo | p with guess floor | 71 | 64.8% | 64.1% |
| Parallel Elo | odd answers prove, even answers pick | 41 | 65.9% | 35.9% |
| Conservative Elo | R − 1.96/√(precision) ≥ 1 | 6 | 50.0% | 7.7% |
| Two-state Bayes | log-odds = logit(prior) + s·ln((1−slip)/guess) + f·ln(slip/(1−guess)) | 80 | 71.2% | 59.0% |
| Beta-binomial | P(p ≥ cutoff \| Beta(a+s, b+f)) | 15 | 60.0% | 15.4% |
| Wilson lower bound | `(p̂ + z²/2n − z√(p̂(1−p̂)/n + z²/4n²)) / (1 + z²/n)` ≥ cutoff | 18 | 50.0% | 23.1% |
| Bernoulli e-process | | 1 | 100% | 0% |
| Grid 3PL posterior ≥ 0.95, SPRT, mixture e-process, Hoeffding sequence, sequential GLR, uncertain-difficulty IRT | e.g. SPRT: Σ ln(q/p) or ln((1−q)/(1−p)) ≥ ln(boundary) | 0 | | 0% |
| Selective-risk threshold | bound = risk + √(ln(\|C\|/α)/2n) ≤ 0.05 | 0 (abstained) | | |
- Follow-up toy world (continuous learners): DINA two-skill (posterior of the both-skills profile, slip 0.1, guess 0.25) 147 proofs, 91.8% false, 24% coverage · Glicko-style (rating − 1.96·deviation ≥ 0.5) 2 proofs, 50% false, 2% · Urnings (finite urn, logit((L+0.5)/(n+1)) ≥ 0.5) 110 proofs, 89.1% false, 24%.
- "No gate meets a proven real-world 5% safety guarantee" — every one of these was rejected; the real-data table B5 is what decided the rule.

### B6b. Proof gates in a closed loop with durable-recall learners (simulated; mastery = truth ≥ 0.80; local proof_gates_v2/results/CLOSED_LOOP_durable4x_ready.md)
| Gate | Certified | False proofs |
|---|---|---|
| 2 of 2 from different families | 97.8% | 65.9% |
| 3 of 3 from different families | 85.1% | 55.0% |
| Bayes grid 1PL, τ 0.8, no guess | 38.2% | 30.9% |
| Same, with guess floor | 26.1% | 27.2% |
| Same at τ 0.9 | 1.5% | 7.1% |
| Elo on clean answers (k 0.5, bar 1.0) | 31.3% | 27.2% |
| SPRT 1PL | 20.8% | 23.8% |
| Prototype 2 rule as built | 28.5% | 9.5% |
- None reached the 5% target at useful coverage; this is why the loop moved to a running score plus a fresh confirmation.

### B7. Review schedulers
| Tried | Maths | Result | Verdict |
|---|---|---|---|
| Fixed ladder | 1, 3, 7, 14, 30, 60, 120 days; pass up a rung, fail to rung 0 | databases 0.6450 (worse than flat 0.5442) | Replaced |
| FSRS-6 standard | `R = (1 + F·t/S)^(−w₂₀)`; 21 weights | 0.5996; same-day 0.5811 | Replaced |
| FSRS-6, 9 weights fitted (old nightly fit) | | 0.5680; same-day + all weights 0.5598 | Replaced |
| FSRS-7 standard, no same-day | A6 | 0.5687 | |
| **FSRS-7 standard + same-day (ships)** | A6 | **0.5508** | Ships |
| FSRS-7 tuned on this data | | 0.5303; same-day 0.5250 | Refused by the guard (forgets 0.023) |
| Leitner boxes | box + 1 on pass (cap 4), 0 on fail; 1, 2, 4, 8, 16 days | toy accuracy 37.0% | No difference |
| SM-2 | ease 2.5; fail → 1 day, ease − 0.2 (≥ 1.3); pass → 1, 6, then × ease | toy 36.6% (lowest) | Rejected |
| Half-life regression | `p = 2^(−t/h)`, `log₂ h = β·x` | real repeat scores Brier 0.2626 | Inconclusive |
| Time-logistic | `p = σ(β·x)`, x includes the gap | real Brier 0.1973 | Inconclusive |
| Multi-scale counts (DAS3H-style) | time-logistic + counts in 1, 7, 30, ∞-day windows | real Brier 0.1765 (best forecast; observational) | Not built |
| Toy review smoke test (simulated, equal review slots) | | round-robin 37.3 · ladder 37.0 · Leitner 37.0 · SM-2 36.6 · FSRS 36.8 · HLR 37.3% | No policy separates |
- Language-app review traces (Duolingo, 121,120 test histories, real): log loss constant 0.332 · FSRS-6 fitted 0.349 · FSRS-6 standard 0.371 · fixed ladder 0.385 · half-life regression 0.541 (over-predicts recall: mean 0.990 vs observed 0.897). Source: experiments/core_loop/DESIGN.md (local).
- An earlier planner study (simulated) favoured the ladder; replaced once real review data showed the ladder last.

### B8. Stuck detectors (simulated, 3 seeds; lead = answers before the student fell behind; false alarms per 100)
| Detector | Rule | Lead | False alarms |
|---|---|---|---|
| 2 of last 3 wrong | | 2.3 | 18.0 |
| No 3-in-a-row in 10 tries | window | 6.9 | 7.1 |
| Wheel-spin | ≥ 10 tries, never 3 right in a row, over the whole history | 8.9 | 0.71 |
| Learned logistic | accuracy, hint share, confidence gap, best run | 13.9 | 0.50 |
- Shipped instead: A8 stuck rule (window of 4, flat mastery).

### B9. Earlier engines
- **Prototype 1**: belief = two-state (mastered / not) with Beta emissions, mastered Beta(8.0, 1.8), not Beta(2.2, 4.2), transit 0.15, tempered evidence κ = clip(w/3, 0.25, 1.5); Elo ability `θ ← θ + 0.4(y − σ(θ + d))`; proof: ≥ 3 checks, 2 different passes, latest not a miss, P(mastered) ≥ 0.85; fixed review ladder; repair path by gradient steps on prerequisite links (`f(r) = σ(logit P + 2.0·Σ e^(−0.7 d_k)(r_k − r0_k))`, target 0.80). Belief error over 8 weeks 0.189 (shipped engine 0.081).
- **Prototype 2**: 3PL IRT belief (Gaussian, probit-widened), FSRS-6 reviews, proof = cautious mastery ≥ 0.81 + 3 different passed items + last not a miss, onboarding diagnostic by maximum Fisher information (12 questions, 10 minutes). Simulated, 384 cases: final accuracy 63.39% vs 61.62% for prototype 1; mastery error 0.131 vs 0.184; but false proofs 50.57% vs 48.18% and study time 1,241 vs 893 minutes.

### B10. Simulated learners used for testing (all numbers from them say "simulated")
- Dual-trace learner: conceptual + activation strength; `P(right) = σ(5.5·(0.76·conceptual + 0.24·activation + hint/retry boosts − demand))`, demand `0.08 + 0.82(d − 1)/9`; decay `exp(−(Δt/τ)^ν)` to a floor.
- Toy worlds: continuous, competency, memoriser, no-learning; memory `(1 + rate·gap)^(−0.7)`; gain `0.14(1 − s)(0.35 + 0.65·prereq)`.
- Durable-recall learners for the proof-rule study: 300 per seed, 3 seeds, 30 days.
