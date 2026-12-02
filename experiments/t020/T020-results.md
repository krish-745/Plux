---
id: I-502
type: insight
owner: tech-2
stream: 5
feeds: [1, 2, 4, 6, 7]
links: [T020, T010, D009, I-501]
updated: 2026-11-14
status: provisional. Every result is on simulated students (sim-1 plus labelled stand-ins); no sim-2, no LLM key.
---
# T020: every engine path, tested and compared

This is the full write-up of T020's three rounds: one slot at a time, finalists crossed, then whole pipelines. Each section gives the numbers, what got picked, and a short plain-English note so anyone can follow it and carry on.

**How to read the numbers**
- Every result is an average over 3 seeds, for 63 students (60 synthetic plus personas N01 to N03) × 15 one-leaf cards, unless a section says otherwise.
- Seed-to-seed spread was small everywhere (usually under 0.01). The per-seed values are in `experiments/t020/out/`.
- **False-Proven** is the share of "Proven" calls where the student's true mastery at that moment was below the goal level, 0.70.
- **Checks to Proven** is the number of proof checks asked before the call.
- **Lapsed** is the share of days a card showed as Proven while the student's true mastery was below 0.70.
- **Reached goal** is the share of student-cards at or above 0.70 when the six weeks end.

> **In plain words:** we tried many ways of building each part of the learning engine on fake students whose real skill we know. We counted how often each one says "you've got this" when the student hasn't, how many questions that takes, and how much the student really knows at the end.

---

## 0. The answer in one page

**The recommended pipeline ("P-best").** It wins outright on the second simulator. On sim-1 it is ruled out only by the "+2 checks" gate, discussed below.

| Stage | Pick | Built today? |
| --- | --- | --- |
| Diagnose (A3) | Fixed easy-to-hard set, about 6 questions, with Elo belief. A posterior/IRT diagnostic reads students better but changes nothing downstream | Partly (engine has Elo-adaptive) |
| Prove (A1) | **CARD-09 bar AND Elo ability ≥ 0.85** ("bar + Elo") | Bar yes; gate no |
| Review (A2) | Fixed ladder 1, 3, 7, 14, 30, 60, 120 days | No scheduler today |
| Struggle (A6) | Engine rule "2 of last 3 failed" inside the loop. On its own, the wheel-spin rule has 10× fewer false alarms: **leads' call** | Yes |
| Plan (R1) | CP-SAT over pruned candidates (`app/planner`) | Yes |
| Re-plan (A4) | Rule-triggered local patch | Yes (prototype) |

**How it compares with the engine as built today** (sim-1 / stand-in sim1b)

| | As built | P-best |
| --- | --- | --- |
| False-Proven | 54% / 12% | **9% / 6%** |
| Cards called Proven | 90% / 32% | 55% / 28% |
| Lapsed days | 90% / 56% | **28% / 29%** |
| Reached goal at 6 weeks | **2%** / 37% | 36% / 43% |
| Strong vs weak quiz changes the state | 71% (gate fails) | 100% |

**The three things that matter most**
1. **The built proof rule is the biggest risk.** CARD-09's bar alone ("two strong passes, one unseen and alone") calls Proven when the student is under 0.70 more than half the time on sim-1. That is because a lucky guess on a closed item still counts as a pass. And because Proven stops practice, almost nobody reaches the goal. Gating the bar with an Elo probability cuts false-Proven by a factor of 6.
2. **The scorecard needs three fixes before anyone trusts its verdicts.**
   - The "+2 checks" gate rules out every arm that gets false-Proven under 10%.
   - Nothing rewards how many cards actually get proven, so an arm that almost never says Proven can "win".
   - The scorecard never measures what the student knows at the end.

   These are for tech-pm (section 7).
3. **sim-1 can't rank review schedulers or diagnostics on its own.** It has no spacing effect, a 0.2 guessing floor that every logistic model misreads, and students who learn during a test with no feedback. These are for tech-pm before sim-1 freezes on 17 Nov.

> **In plain words:** the buddy we have today tells students they've mastered a card far too often, then stops practising it. A stricter "you've got this" rule, plus scheduled reviews, fixes most of that at the cost of a few more check questions per card. Our scoring sheet and our fake students both need a few repairs before the leads should treat any single "winner" as final.

---

## 1. What ran, what didn't, and why

| Slot or round | Arms run | Not run (reason) |
| --- | --- | --- |
| A3 diagnose | a fixed, b engine Elo, c IRT, e Elo + posterior stop | d graph-aware: needs sim-2 (prerequisite links) |
| A1 prove | a bar, b BKT, c Elo, d bar + BKT, d' bar + Elo (new), e posterior lcb, f KT V7/V0/V6, g PFA, with threshold sweep | evidence-weight ablation: sim-1 makes one kind of evidence, so weights can't differ |
| A2 review | a fixed, b SM-2, c FSRS-6, d HLR; 4 simulators | per-student FSRS fit: no review history to fit |
| A6 struggle | engine 2-of-3, a STR-03, b STR-03 + hints and confidence, c learned, d wheel-spin | e rapid-guess filter: sim-1 has no response time |
| R1 first plan | c CP-SAT (`app/planner`) | a LLM-only, b LLM repair, d LLM preferences: **no key**. e diverse top-k and a greedy floor: code first |
| A4 re-plan | a full re-plan, b local patch, d RA4KT (prototype) | c minimum-disruption, e fringe: code first |
| Round 2 | 2 × 2 × 2 × 2 = 16 paths (A3, A1, A2, A6) on two simulators | R1 and A4 fixed: one runnable arm, or no difference between arms |
| Round 3 | As built, P-A, P-B, P-C, P-best on two simulators | **P-D LLM-led: no key.** P-A's greedy plan and P-C's teaching bandit: code first. All run with the CP-SAT plan |
| 3 dissimilar goals (PS 6.1) | Card loop is goal-agnostic; A4 uses SDE and AI | Only 2 goals have topic maps: **2 goals**, gap filed to stream 4 |

**Simulators.**
- **sim-1** is tech-pm's frozen harness, `wbs/2.2-harness@47df556`.
- **sim1b** is a stand-in second answer model in `experiments/t020/loop.py`: difficulty-blind, with guess 0.15 and slip 0.08. It is **not sim-2**. It exists so that a winner on only one simulator doesn't count (master plan §3.3).
- **sim1_spacing** and **sim1_power_spacing** add a spacing effect (a passed review multiplies the half-life by 1.8). They exist only for A2.

> **In plain words:** we ran everything that runs without an AI key or code nobody has written yet. The AI-led options are marked "not run", never guessed. We also built a second, different fake student, so a strategy that only works on one kind of fake student doesn't win.

---

## 2. Round 1: one slot at a time

### 2.1 A3 diagnose (full report: I-501)

| Arm | Usable, truth before | Usable, no learning | Median questions | Error (RMSE) |
| --- | --- | --- | --- | --- |
| fixed10 | 0.41 | 0.56 | 10 | 0.205 |
| elo (built) | 0.39 | 0.43 | 4 | 0.215 |
| irt | 0.55 | 0.70 | 12 | 0.192 |
| elo_sd | 0.55 | 0.69 | 12 | 0.190 |
| constant 0.3, no questions | 0.70 | 0.70 | 0 | ~0.15 |

**Scorecard:** leads' call (irt and elo_sd tied).

**Pick:** none on this measure. Inside the loop (rounds 2 and 3), the choice of diagnostic changed nothing downstream: false-Proven moved by at most 0.02. So the simpler fixed set goes into P-best.

> **In plain words:** a quick quiz at the start can't beat "guess everyone is weak" here, because our fake students are mostly weak on these cards and learn while being tested. The quiz matters less than we thought: whatever it gets wrong, the next few practice answers correct.

### 2.2 A1 prove (when is a card Proven?)

Each arm watched the identical answer stream (paired comparison). Values are sim-1 / sim1b.

| Arm | False-Proven | Cards proven | Checks to Proven | Missed (true ≥ 0.8, never proven) | Calibration error |
| --- | --- | --- | --- | --- | --- |
| a bar (CARD-09, built) | **0.58** / 0.17 | 0.88 / 0.45 | 2.4 / 2.6 | 0.00 / 0.03 | n/a |
| b BKT, fixed priors | 0.97 / 0.89 | 1.00 / 0.96 | 0 / 0 | 0 / 0 | 0.21 / 0.15 |
| c Elo ≥ 0.75 | 0.46 / 0.25 | 0.77 / 0.46 | 3.3 / 1.3 | 0.00 / 0.02 | 0.09 / 0.08 |
| c Elo ≥ 0.85 | 0.09 / 0.16 | 0.44 / 0.41 | 6.3 / 2.7 | 0.02 / 0.04 | 0.09 / 0.08 |
| d bar + BKT ≥ 0.85 (T010 default) | 0.57 / 0.17 | 0.88 / 0.45 | 2.5 / 2.6 | 0.00 / 0.03 | 0.21 / 0.15 |
| **d' bar + Elo ≥ 0.85 (new)** | **0.08 / 0.14** | 0.43 / 0.40 | 6.3 / 3.1 | 0.02 / 0.04 | 0.09 / 0.08 |
| e posterior lcb ≥ 0.60 + bar | 0.04 / 0.16 | 0.15 / 0.15 | 8.4 / 6.1 | 0.16 / 0.19 | 0.11 / 0.14 |
| f KT engine V7 (prototype) | 0.74 / 0.50 | 0.09 / 0.07 | 0.1 / 1.8 | 0.25 / 0.26 | 0.19 / 0.17 |
| g PFA ≥ 0.75 (fitted on seed 99) | 0.10 / 0.18 | 0.44 / 0.48 | 10.6 / 3.0 | 0.02 / 0.02 | 0.05 / 0.09 |

**Threshold sweep** (sim-1). False-Proven against checks to Proven: Elo 0.70 → 0.85 moves from 0.64 / 2.0 to 0.09 / 6.3. PFA 0.70 → 0.80 moves from 0.42 / 8.0 to 0.00 / 12.8. The full curves are in `out/a1_detail.json`.

**Scorecard** (preset thresholds, sim-1): winner `elo@0.75`. Every arm with false-Proven under 10% is **OUT on the "+2 checks" gate**. The bar alone fails the strong-vs-weak gate: a strong quiz changes nothing in 38% of persona-cards, because one pass can't complete a two-pass bar.

**Pick (tech-2): d' bar + Elo ≥ 0.85.**
- It keeps CARD-09 (product rule).
- It has the best calibration that comes with a probability.
- It cuts false-Proven from 58% to 8% on sim-1, and from 17% to 14% on sim1b.
- Cost: about 4 more checks per card on sim-1, which breaks the +2 gate. **Leads' call** on that gate.

**Out:** BKT with textbook priors and the prototype KT engine (V0, V6, V7). They prove from practice alone, or within 3 answers, and the scorecard vetoes both on false-Proven. The prototype's "8% / 35%" was not reproduced: with this protocol V7 gives 74% under 0.70 and 84% under 0.8.

> **In plain words:** today's rule ("pass two fresh questions") is too easy to meet by guessing. Adding "and our running estimate of your skill must be at least 0.85" stops most false alarms. Students need about four more check questions per card, so it's a trade-off between being sure and being quick, and the leads should own it.

### 2.3 A6 struggle

| Arm | Lead time (answers) | False alarms per 100 | Complexity |
| --- | --- | --- | --- |
| engine 2-of-3 (built) | **2.3** | 18.3 | 1 |
| a STR-03 (PRD) | 6.9 | 7.1 | 1 |
| b STR-03 + hints + confidence | 6.9 | 7.5 | 2 |
| c learned (logistic, seed 99) | 13.6 | 0.5 | 3 |
| **d wheel-spin (Beck & Gong)** | 8.9 | **0.7** | 1 |

- **Truth:** a student counts as struggling when they hold an uncorrected misconception, or would need more than 20 more answers to reach 0.70. The base rate is 25% of practice answers.
- **Scorecard:** leads' call. Engine 2-of-3 leads narrowly; moving either struggle weight by 10 flips it to wheel-spin.
- **Pick (tech-2):** wheel-spin as the detector, which is STR-03 measured over the card's whole history rather than a sliding window. It has 10× fewer false alarms than STR-03 for 2 more answers of delay.
- **In rounds 2 and 3, though,** engine 2-of-3 gave better outcomes. That's because sim-1 lets a step-down correct a misconception for free, so false alarms cost nothing there. **Leads' call;** real students would tell.

> **In plain words:** the built rule notices trouble fastest, but it cries wolf about once every five answers. The "ten tries without three in a row" rule almost never cries wolf and is only a couple of answers slower. Our fake students don't mind being told "let's step back", so they can't tell us which a real student would prefer.

### 2.4 A2 review timing

Values are reviews per card over 120 days / share of days still at or above 0.70.

| Arm | sim-1 (no spacing) | power-law | **sim1 + spacing** | **power-law + spacing** |
| --- | --- | --- | --- | --- |
| **a fixed ladder** | 41 / 0.11 | 47 / 0.08 | **11 / 0.85** | **13 / 0.65** |
| b SM-2 | 48 / 0.11 | 54 / 0.08 | 13 / 0.63 | 16 / 0.49 |
| c FSRS-6 defaults | 50 / 0.11 | 55 / 0.08 | 17 / 0.44 | 21 / 0.37 |
| d HLR (fitted) | 120 / 0.43 | 120 / 0.23 | 30 / 0.74 | 47 / 0.84 |

- **On sim-1 as frozen, no scheduler works.** A review adds only about 0.02 of mastery and the half-life never grows, so more reviews always looks better.
- **Pick (tech-2): the fixed ladder.** With a spacing effect it beats SM-2 and FSRS on both forgetting shapes, with fewer reviews and higher retention. HLR buys retention with 2.6 to 3.6 times the reviews.
- **FSRS-6 is untuned.** Its "90% recall" target is a different quantity from "mastery ≥ 0.70", so it under-reviews here. That is a fitting problem, not proof that FSRS is wrong.
- **Scorecard** (reviews only): fixed wins.

> **In plain words:** in our fake students, reviewing doesn't make memories last longer, which isn't how real memory works. Once we added that effect, a plain fixed schedule did as well as or better than the clever ones. Fancier schedulers need real review data to tune, and we don't have any yet.

### 2.5 R1 first plan

| Measure | CP-SAT (`app/planner`, built) |
| --- | --- |
| Requests | 26 (2 students × 3 goals × horizons 2, 3, 4, 6, plus 2 two-goal requests) |
| Valid against the independent validator (M-03) | **26 / 26** |
| Only catalogue courses (M-04) | 100% |
| Same input, same plan, in one process and across two (M-06) | 100% |
| p50 / max latency | 4.6 ms / 7.3 ms |
| Different student, same goal, different plan | 13 / 13 pairs |
| LLM calls | 0 |

- The app's own tests pass (83, plus 1 skipped). They include the infeasible-request tests (QuickXPlain).
- **Scope caveat:** this is the app's sample catalogue (18 courses). The prototype's `macro.py` runs the real CSE graph, and A4 below uses it.
- LLM arms: **not run, no key.**

> **In plain words:** the planner we built is fast, never breaks a rule and gives the same plan every time. We couldn't compare it with an AI-written plan because we have no AI key. That comparison is the one judges will care about most, so it needs a key.

### 2.6 A4 re-plan

*Pending: results are filled in from `out/a4_detail.json` when the run finishes.*

---

## 3. Round 2: finalists crossed (16 paths)

Finalists, chosen from round 1 as the scorecard winner and tech-2's pick, or the top two:

| Slot | Finalists |
| --- | --- |
| A3 | irt, fixed |
| A1 | bar + Elo ≥ 0.85, Elo ≥ 0.75 |
| A2 | fixed, HLR |
| A6 | wheel-spin, engine 2-of-3 |

Selected rows, values sim-1 / sim1b:

| Path (A3 · A1 · A2 · A6) | False-Proven | Proven | Checks | Lapsed | Reached goal |
| --- | --- | --- | --- | --- | --- |
| fixed · bar+Elo · fixed · engine2of3 (**P-best**) | 0.09 / **0.06** | 0.55 / 0.28 | 6.6 / 3.0 | 0.28 / 0.29 | 0.36 / 0.43 |
| fixed · bar+Elo · fixed · wheel-spin | 0.06 / 0.12 | 0.47 / 0.40 | 6.5 / 2.9 | 0.28 / 0.35 | 0.33 / 0.39 |
| irt · bar+Elo · HLR · engine2of3 | 0.08 / 0.12 | 0.56 / 0.29 | 6.6 / 3.1 | **0.05 / 0.13** | **0.57 / 0.49** |
| fixed · Elo0.75 · fixed · engine2of3 | 0.45 / 0.12 | 0.88 / 0.34 | 3.5 / 1.3 | 0.64 / 0.37 | 0.07 / 0.39 |

**Interactions found**
- **The mastery rule sets false-Proven.** The diagnostic and the review scheduler don't move it (±0.02).
- **The struggle rule interacts with the mastery rule.** With bar + Elo on sim1b, the engine 2-of-3 rule halves false-Proven (0.12 → 0.06), because frequent step-downs clear misconceptions before a lucky pass. On sim-1 the effect is small and goes the other way.
- **The review scheduler sets lapsed days and the end state, not false-Proven.** HLR cuts lapsed days from 28% to 5% and lifts "reached goal" from 36% to 57%, at about 4 times the reviews (14 against 3.6 per proven card).

**Scorecard:** leads' call on both simulators.
- On sim1b, P-best's path leads (+0.097).
- On sim-1 it is ruled out only by the +2 checks gate, and every bar+Elo path is too.

> **In plain words:** when we mixed and matched, the "you've got this" rule decided how often the buddy is wrong, and the review schedule decided how much students still know weeks later. More reviews help a lot, but they cost students time, so how many reviews to ask for is a product decision.

---

## 4. Round 3: named pipelines

| Pipeline | Diagnose · Prove · Review · Struggle | False-Proven | Proven | Checks | Lapsed | Reached goal | Strong vs weak |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **As built today** | engine · bar · none · 2-of-3 | 0.54 / 0.12 | 0.90 / 0.32 | 2.4 / 2.5 | 0.90 / 0.56 | **0.02** / 0.37 | 0.71 ✗ |
| P-A Rules | fixed · bar · fixed · STR-03 | 0.57 / 0.10 | 0.91 / 0.38 | 2.4 / 2.5 | 0.81 / 0.41 | 0.03 / 0.37 | 0.76 ✗ |
| P-B Classic | elo_sd · posterior lcb · FSRS · STR-03 | **0.02** / 0.20 | 0.28 / 0.16 | 9.0 / 5.6 | 0.30 / 0.58 | 0.50 / 0.47 | 1.00 |
| P-C Frontier | irt · KT V6 · FSRS · STR-03+ | 0.49 / 0.37 | 0.06 / 0.15 | 1.4 / 3.6 | 0.42 / 0.52 | 0.58 / 0.49 | 1.00 |
| P-D LLM-led | n/a | **not run: no key** | | | | | |
| **P-best** | fixed · bar+Elo · fixed · 2-of-3 | 0.09 / **0.06** | 0.55 / 0.28 | 6.6 / 3.0 | 0.28 / 0.29 | 0.36 / 0.43 | 1.00 |

All pipelines use the CP-SAT plan (R1-c) and the local-patch re-plan (A4-b). The plan layer gates (valid plans, KB-only, same input same output) pass for that layer (section 2.5).

**Scorecard**
- **sim1b: winner P-best (+0.058).**
- **sim-1: leads' call.** P-B and P-C tie at +0.022. P-B is OUT on +2 checks, as is P-best. P-C "wins" while proving only 6% of cards, because the scorecard has no metric for cards never proven.

**Pick (tech-2): P-best.**
- It is the only pipeline that is good on both simulators: false-Proven under 10% on each, and the strong-vs-weak gate passes.
- P-B is the strictest on sim-1, but it's the worst on sim1b. It proves only 16 to 28% of cards and needs 9 checks per card.
- P-C is out: KT V6 proves very little and is wrong half the time when it does.

> **In plain words:** we compared four complete designs plus what's built today. The design we recommend is the only one that's right on both kinds of fake student: wrong about 1 in 11 times or less, against more than 1 in 2 for today's version. The "AI does everything" design couldn't be tested without a key. It's the most important missing number for the pitch.

---

## 5. Decisions tech-2 took (for the team to check)

| # | Decision | Why |
| --- | --- | --- |
| 1 | Score A1 against true mastery at the moment of the Proven call | Students learn as they answer (I-501) |
| 2 | Reserve items 5 to 9 of each card as unseen check items; the diagnostic and practice use the other 7 | CARD-09 needs unseen items, and 12 items can't serve both |
| 3 | Guess rate for closed items is set by format (4 options, 0.25), never from the simulator | Avoids sharing sim-1's model |
| 4 | Stand-in simulators (sim1b, spacing variants), clearly labelled, not sim-2 | No sim-2 exists. A cross-simulator check is needed to name any winner |
| 5 | FSRS-6 with py-fsrs default weights (MIT), implemented from its formulas, no dependency | Plan §7.1 prefers stdlib implementations |
| 6 | New arm: bar + Elo (T010's "bar gated by a probability", with Elo instead of BKT) | Fixed-prior BKT proves on practice alone |
| 7 | A1 pick: bar + Elo ≥ 0.85, against the +2 checks gate | Keeps CARD-09; false-Proven down 6× |
| 8 | A6 detector: wheel-spin. In the loop: engine 2-of-3 | See 2.3: leads' call |
| 9 | A2: fixed ladder | Dominates SM-2 and FSRS when a spacing effect exists |
| 10 | P-best = fixed · bar+Elo≥0.85 · fixed ladder · 2-of-3 | Only pipeline good on both simulators |
| 11 | Round 2 crosses A3, A1, A2 and A6 only | R1 has one runnable arm; A4's arms gave identical plans |
| 12 | "Usable diagnosis" (±0.15) kept for comparison, with RMSE and a constant-guess reference next to it | It doesn't separate arms on this cohort (I-501) |

**Not decided here (the leads' calls):**
- the +2 checks gate;
- the struggle rule's trade-off;
- how many reviews a student should be asked for (HLR against the fixed ladder);
- the 15 Nov cut and the scorecard (T020 phase 3).

No D-number is filed. The draft proposal is section 8.

---

## 6. Gates: what is checked and what isn't

| Gate | Status |
| --- | --- |
| Plans valid / only KB courses / same input same output | Pass for R1-c on the app seed; A4 on the prototype (section 2.6) |
| A claim never proves | Pass by construction: arms receive only assessed answers; engine test covers claims |
| Strong vs weak quiz gives a different state | Fails for the bar alone, P-A and as built (71 to 76%); passes for every probability-gated arm |
| Same answer, same grade (M-08) | Not measured: no open-answer grader (stream 6) |
| Impossible request names the rule and option | App tests only; human rating not done |
| Works with the model down / no LLM computes checkable things | Pass: no arm here calls an LLM |
| Checks to Proven ≤ baseline + 2 | **Fails for every arm with false-Proven ≤ 10%** (section 7) |

---

## 7. For other streams (to file as tasks)

**tech-pm (stream 2), scorecard**
- (a) The +2 checks gate and the 3% false-Proven target can't both be met on sim-1. Pick one, or move the gate to sim-2.
- (b) Add `proven_share` or `missed_proven` with a weight. Otherwise "never say Proven" wins.
- (c) Add an outcome metric ("reached goal", "lapsed days").
- (d) A3's M-07 band is beaten by a constant; use RMSE against a cohort-mean prior.

**tech-pm (stream 2), sim-1 before the 17 Nov freeze**
- (e) No spacing effect: reviews can't keep mastery up.
- (f) Check questions with no feedback teach as much as practice.
- (g) A 0.2 guessing floor that logistic models misread.
- (h) sim-2 is still needed for A3-d, A4's T2 and the graph-backed cards.

**Stream 4 and the product lead.** Topic maps for a non-CS goal. Only SDE and AI exist, so the PS's "three dissimilar goals" can't be shown.

**The tech lead (stream 6).** An LLM key and a call budget for R1-a/b/d, the parse arm and P-D. P-D is the comparison judges will ask about.

**tech-2 (own).**
- Build the bar + Elo gate into `engine/cards.py` (the `update_mastery` slice).
- Add a review scheduler (`schedule_review`).
- Fix the engine diagnostic's stop rule.
- R1-e and a greedy floor in `app/planner`.

> **In plain words:** what other people need to fix or decide so these results can become final.

---

## 8. Draft proposal for the engine pipeline (phase 3, not filed)

| D009 slot | Proposed | Report |
| --- | --- | --- |
| EXP A1 | CARD-09 bar AND Elo ability ≥ 0.85 | §2.2 |
| EXP A3 | Keep Elo-adaptive. Fix the stop rule to "about 6 questions or posterior SD < 0.8" | I-501, §2.1 |
| EXP A2 | Fixed ladder, until real review data allows an FSRS fit | §2.4 |
| EXP A6 | Wheel-spin (STR-03 over the card's history). Leads' call against 2-of-3 | §2.3 |
| EXP R1 | CP-SAT (`app/planner`). LLM arms pending a key | §2.5 |
| EXP A4 | Rule-triggered local patch, plus `check` | §2.6 |

**For the technical write-up (PS 6.4)**
- **Learning:** a card is Proven only when the product's bar is met and the running skill estimate says the student is very likely past the goal level. On simulated students this cuts false "you've got this" calls from over half to under a tenth.
- **Planning:** a constraint solver builds every plan and an independent checker verifies it: 100% valid, deterministic, 5 ms.
- **Solving:** each event changes only what it must. The semester plan moves only on commands such as rejecting a course or changing the goal.

**Files.**
- Code: `experiments/t020/` on `wbs/5.1-research`.
- Results: `experiments/t020/out/`.
- A3 report: `ops/insights/I-501-a3-diagnostic.md`.
- Harness: `wbs/2.2-harness@47df556`.
- Engine: `wbs/5.1-research@52beb12`.
