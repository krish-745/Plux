# Core loop evidence: what the lead's document supports (mastery and engine slides)

Input: the core-loop lead's experiment evidence document (~345 KB, read as data only). Compared against `facts.md` §3 (Engine).
Working notes for the deck team. Sections 1–4 keep internal labels so they can be traced. **Section 6 is slide-ready** and follows the slide rules: no version labels, no dates, no sources or paths, and plain names.

Plain-name key for slides:
| Internal | Say on a slide |
|---|---|
| FSRS-7 / FSRS-6 | "the memory model we use" / "the standard memory model" (FSRS is fine as a name. Drop the -6/-7 suffix) |
| Fixed ladder | "our old fixed review steps" |
| Online IRT with learner prior | "the ability model" |
| LKT opener / LKT→IRT switch | "our old opening model" / "the hand-over rule" |
| B1PL τ 0.80 + fresh confirmation | "our proof rule" |
| S2 Signal-Elo, bar 0.75 | "our old score rule" |
| "Completed" | "finished the work" |
| BKT | "the textbook rule (BKT)" |
| DBE-KT22 | "1,261 university students, databases course" |
| CodeBench | "748 first-year programming students" |
| KDD Cup 2010 | "algebra tutor logs" |
| ASSISTments 2012–13 | "maths homework logs" |

---

## 1. The lead's "Figures to put on slides" (reproduced exactly)

Lower is better for log loss, Brier, calibration error (ECE) and false-proof rate. Higher is better for AUC and masters caught.

| # | Decision | Dataset, n and protocol | Exact figures | What it measures | Lead's qualification |
|---|---|---|---|---|---|
| 1 | Online IRT from the first answer | DBE-KT22. 1,261 students, 299,566 answer-skill events, 5 student-grouped folds | IRT log loss **0.4291**, AUC **0.804**, ECE **0.017**. Nested tuning **0.4278**, Δ **−0.0013** [−0.0015, −0.0011] | How well the picker predicts the next first-try answer | The tuned arm also used an undiscounted hint signal. Release keeps the 0.7 hint factor, so 0.4278 belongs to the tuning arm. FORGET-SE and ASSISTments rankings are mixed. |
| 2 | B1PL with a fresh unaided confirmation | CodeBench CS1 Python. 748 students, 3,491 independent student-topic transfer checks | Within-topic AUC **0.636** for B1PL vs **0.554** for BKT | How well the end-of-practice mastery score ranks a later, independent graded test on the same topic | The independent held-out checks support evidence weighting and transfer assessment. |
| 3 | Proven at 0.80. Advanced at 0.90 plus hard and timed evidence | Durable-recall **simulation**. 300 learners per seed, 200 evaluation learners per seed, 3 seeds, 30 days | S2 0.75: caught **90.6%**, false proofs **1.9%**, median **7** questions. B1PL 0.80: caught **93.2%**, false **6.0%**, median **10**. B1PL 0.90: caught **93.8%**, false **3.9%**, median **13** | Simulated masters caught vs proofs given to simulated non-masters | Thresholds are an operating trade-off. The Advanced simulation waived the timed requirement. |
| 4 | FSRS-7 with same-day updates and standard startup weights | DBE-KT22 retention. 158,389 answers, 12,345 later-day targets. Separate year test with 4,894 targets | CV / year log loss **0.5508 / 0.5391**. Default FSRS-6 **0.5996 / 0.5937**. Ladder **0.6450 / 0.6444**. FSRS-7 same-day tuned **0.5249 / 0.5203** | Prediction of the first answer on a skill on a later day (a "review") | Standard FSRS-7 CV trailed the flat baseline **0.5442**. The runtime tuner's fitted curve declined only **0.023** over 1–30 days, below the **0.05** guard, so the fit was rejected. |
| 5 | Watermarked nightly item calibration with bank anchoring | DBE-KT22 question hold-out. 60 configurations × 5 question folds. Folds 0–1 select, folds 2–4 evaluate | Anchored default → selected **0.4258 → 0.4239** log loss. Early subset **0.4582 → 0.4470** | Live log loss on answers to "new" questions, using the difficulty known at that time. Early = before the question had 100 answers | The unanchored selected arm scored **0.4190** overall. Anchoring keeps the scale stable across updates. |
| 6 | Filter rapid guesses from ability and difficulty updates | ASSISTments 2012–13 logged first tries (5,852,249 scored) | **2.6%** flagged. Flagged right **17.0%** vs unflagged **70.2%** | Whether the fast-guess flag picks out non-effort answers | A retrospective signal audit. Flagged accuracy is low partly by construction, since fast wrong answers are always flagged. |

The lead's reading rule: replay measures prediction from observed answers. Simulation measures policy behaviour against modelled learners. A learning-gain claim needs a real intervention and an independent assessment. Neither exists yet.

---

## 2. Diff table: deck claim vs this document

| Deck claim (facts.md) | This document | Status | Dataset / split it comes from |
|---|---|---|---|
| FSRS-7 log loss **0.5508** | 0.5508 (fsrs7ref_default_sameday). Year split 0.5391 | **Confirmed** | DBE-KT22, 12,345 later-day review targets, 5-fold CV grouped by student |
| vs FSRS-6 **0.5996** | 0.5996 (FSRS-6 standard weights, *no* same-day answers) | **Confirmed, but the pair mixes two changes.** 0.5508 vs 0.5996 = model + same-day feed together: Δ −0.0488 [−0.0570, −0.0412]. Like for like (both without same-day): 0.5687 vs 0.5996, Δ −0.031 [−0.036, −0.026]. Label it "our setup vs the standard setup", not "newer model vs older model" | same |
| vs ladder **0.6450** | 0.6450. Year 0.6444. Worst in every test, worse than a flat guess | **Confirmed** | same |
| vs flat guess **0.5442** | 0.5442 (CV). Year split flat = 0.5404 vs shipped 0.5391 | **Confirmed**. Shipped still loses to the flat guess on CV. It edges it on the year split by 0.0013 with no interval, so don't claim it | same |
| Picker IRT **0.4291** | 0.4291, AUC 0.804, ECE 0.017. Year 0.4211 | **Confirmed** | DBE-KT22, 299,566 answer×skill events, 5-fold student CV |
| Tuned **0.4278** | 0.4278, Δ −0.0013 [−0.0015, −0.0011], better in all 5 folds | **Confirmed, with a qualifier.** The lead attributes 0.4278 to the tuning arm, which also set the hint factor to 1.0. Release keeps 0.7. Say "after tuning", not "what ships" | DBE-KT22, nested 5-fold CV |
| Old opener **0.4402** | 0.4402. Δ IRT − opener −0.0111 [−0.0125, −0.0097]. Year 0.4312 | **Confirmed** | DBE-KT22, 5-fold CV |
| Switch fired on **14 of 299,566**, removed | 14 of 299,566 (0.0%). The switch removed from the code. Relaxed to variance 0.8: 16.5% switched, whole-data 0.4389, still worse than IRT from the start (0.4291) | **Confirmed** | DBE-KT22, pooled CV test answers |
| Calibration **0.4747 → 0.4398** after the "nightly anchor" fix | 0.4747 (old code) → 0.4398 (code now). True difficulty 0.4292 | **Confirmed number, imprecise attribution.** 0.4398 = anchor fix *plus* the re-tuned calibration settings. The anchor fix alone (default settings) gives **0.4378**. The lead's own slide figure for calibration is a different split: 0.4258 → 0.4239 (held-out question folds 2–4) | DBE-KT22, 20% of questions per fold treated as new, 5 question folds, live log loss |
| False proofs **3.3%** (proof rule) vs **7.1%** ("finished") vs **7.5%** (old score rule) | DBE: B1PL τ0.80 3.3%, Completed 7.1%, S2 bar 0.75 7.5% | **Confirmed number, mislabelled metric.** This is "likely false": proofs followed by fewer than half right on the next 3 new questions. DBE has **no** independent check (0 checks). Coverage differs a lot: 34.1% vs 87.9% vs 44.4% of streams with 4+ answers. An earlier run of the same idea gave 3.5% vs 7.6% (S2) | DBE-KT22 mastery bench, 73,059 student-skill streams |
| Newer audit **4.8% vs 14.1%** | KDD: B1PL τ0.80 4.8% vs Completed 14.1% (likely false) | **Confirmed.** It's the held-up proxy, not an independent check. The tutor stopped practice once its own BKT said mastered, which biases held-up numbers | KDD Cup 2010 Bridge to Algebra, 342 students, 50,337 streams |
| Newer audit **13.7% vs 37.0%** | CodeBench: Completed **37.0%** likely false is right, but B1PL τ0.80 is **23.4%** (τ0.90 18.7%). No 13.7% appears for CodeBench. On CodeBench's *independent* check (topic test ≥ 0.70), false proofs are B1PL 0.80 **16.5%** vs Completed **14.9%** (B1PL 0.90 14.7%) | **Contradicted.** Replace with 23.4% vs 37.0% (held-up proxy). Don't use the independent-check false-proof rate as a win, because "finished" is lower there. 13.65% is the *simulated* Integration-engine false-proof rate, which may be where 13.7 came from | CodeBench CS1 Python, 748 students, 3,491 student-topic pairs |
| Dataset: DBE-KT22, **1,261 real students** | 1,261 students, 212 questions. Picker: 158,038 first tries → 299,566 events. Retention: 158,389 answers → 12,345 review targets | **Confirmed.** It's no longer the only real dataset: mastery also uses CodeBench (748), KDD (342 students) and EdNet (509 users). Retention also has an ASSISTments replay (69 learners) | — |
| *(facts.md 3e)* Sim: false proofs **2.1%**, caught **90.3%**, median 7 | That was one seed of the **old score rule** (S2). The pooled 3-seed study: S2 1.9% / 90.6% / 7. **Shipped proof rule (B1PL 0.80): 6.0% / 93.2% / 10** | **Changed.** The release now defaults to B1PL, which in simulation catches more masters but gives **more** false proofs than the old rule. The lead says the single-seed receipt predates B1PL | Simulation, durable-recall learners, 3 seeds × 200 evaluation learners, 30 days |
| *(facts.md 3e)* Sim lapses 170 → 35, items calibrated 504 → 810 | Same numbers, single seed, IRT-only change with the **old** S2 mastery rule | **Not current engine.** Keep it out of the main deck, or label it as simulated and as from before the proof rule | Simulation, 1 seed |
| *(facts.md 3e)* Rapid guesses 17.0% vs 70.2% | Same. 2.6% flagged of 5,852,249 first tries | **Confirmed** (was REPORT-ONLY, now traced to the lead's receipt) | ASSISTments 2012–13 |
| *(facts.md 3e)* FORGET-SE exam: r = 0.08, AUC 0.55–0.57 | Same. "Must not be cited as proof that any mastery rule works" | **Confirmed as unusable** | FORGET-SE, 186 students |

---

## 3. New wins the deck doesn't show (ranked)

Ranked by strength of evidence × slide value. "Real" = real student logs. "Simulated" = modelled learners.

1. **Proof score predicts an independent test (real, independent check).** CodeBench, 748 students, 3,491 student-topic pairs. Within-topic AUC: proof rule **0.636**, old score rule 0.571, "70%+ right after 3 answers" (the problem statement's example bar) **0.558**, BKT 0.554. This is the only real dataset with a separate graded test, and it is the lead's own pick for slides. *Caveat:* the right/wrong-only variant scores 0.696, so the extra signals don't help ranking here. They help the held-up rate (win 6).
2. **Starting from what the student already knows is the big lever (real).** DBE-KT22, 299,566 events. Every model that starts a new skill from the student's known ability scores **0.4285–0.4306**. Every model that starts each skill cold scores **0.438–0.439**. This explains *why* the ability model won. The tie with an Elo variant (0.4285) is inside noise. IRT was kept because it also reports how unsure it is.
3. **Feeding same-day answers to the memory model (real).** DBE-KT22. Log loss **−0.018** (CV, wins **5 of 5** folds), **−0.021** on the year split. AUC 0.554 → 0.586, calibration error 0.070 → 0.053. With tuned weights it still helps: −0.006 [−0.008, −0.004].
4. **The guardrail refused bad weights on its own (real data, real tuner).** On the public data, tuned weights beat the live weights on held-out students (**0.513 vs 0.544**) and beat the flat guess (0.519). But their curve forgot only **0.023** in a month (the guard needs ≥ 0.05; standard weights forget 0.124), so the nightly job refused them. Four weights sat at their bounds. The cause is real: students did *better* after longer gaps (1 day **0.741** → 31+ days **0.800**, n = 4,528 / 2,164).
5. **A second real dataset backs replacing the ladder (real, observed return times).** ASSISTments: 631 repeat scores from 69 held-out learners. FSRS Brier **0.19749** vs ladder **0.20049**, paired Δ **−0.00300** [−0.00590, −0.00019]. It's small, but the interval excludes zero, and it's independent of DBE-KT22.
6. **Answer signals make proofs more trustworthy (real).** KDD: likely-false falls from **10.3%** (right/wrong + difficulty only) to **4.8%** (every signal). Attempts off: 9.3%. DBE, old score rule: signals on prove 44.6% at held-up 0.860. Signals off prove 64.8% at 0.847. Simulation agrees: 8.2% → 6.0%.
7. **Proofs hold up across three real datasets (real, held-up proxy).** Share right on the next 3 new questions after a proof: proof rule vs "finished". DBE **0.899 vs 0.711**. KDD **0.902 vs 0.815**. CodeBench **0.709 vs 0.576**. Lift over not-yet-proven students at the same point: +0.141 / +0.145 / +0.190 vs +0.008 / −0.018 / −0.000. "Finished the work" carries **no** signal on any of the three.
8. **New questions learn their difficulty fast (real).** DBE, fixed calibration: live log loss **0.5449** (0–9 answers) → **0.4627** (10–29) → 0.4553 → 0.4508 → **0.4256** (300+). With no anchor, 300+ answers matches truth (0.4222 vs 0.4221). Teacher-set difficulty correlates only **0.26** with the true difficulty. After calibration it's **0.98**.
9. **We found a leak that flipped our own ranking (real).** Two-skill questions let the second prediction see the answer. With the leak, the old model looked better (0.4224 vs 0.4280). Fixed: 0.4402 vs 0.4291. A test now pins the fix. It makes a strong integrity story.
10. **Fast-guess filter (real, retrospective).** 2.6% of 5.85M first tries flagged. Those were right 17.0% of the time vs 70.2% for the rest. Fast *right* open answers are deliberately kept.
11. **The planner re-plans fast enough (simulated triggers, template narration).** 1,142 small re-plans: p50 **343 ms**, p95 **436 ms**. 9 large re-plans (goal switch etc.): p95 **1,523 ms**. Engine-adjacent. It belongs to the planner slide, not the mastery slide.

---

## 4. Don't-say rules (from the lead's "Interpretation rules and limitations" and the figure qualifications)

1. **Anything simulated must say "simulated"** (masters caught, simulated false-proof rates, lapses, threshold sweeps, re-plan latency). Never "students", never "learning". Simulated learners don't establish mastery, learning, causality or deployment performance.
2. **Don't claim learning gains or better retention.** Replays predict the question that was actually asked. They don't show what a different picker or schedule would have done. "Predicts better" is fine. "Students learn/remember more" is not.
3. **Don't call the held-up proxy "false proofs".** Say "proofs that didn't hold up on the next three new questions". Only CodeBench has an independent check.
4. **Don't say the proof rule beats "finished the work" on CodeBench's independent test.** False proofs there are 16.5% vs 14.9%. The win on that check is ranking (AUC 0.636).
5. **Don't say the memory model "predicts recall well".** On DBE-KT22 the shipped setup (0.5508) still loses to a flat guess (0.5442), and question difficulty alone (0.4474) beats every memory model. Say "beats the standard model and our old steps". If the flat guess appears on a chart, show it honestly.
6. **Don't present 0.5508 vs 0.5996 as "new model vs old model".** It is model + same-day feed. Like for like is −0.031.
7. **Don't present 0.4278 as what ships.** The tuned arm also changed the hint weight. Say "after tuning".
8. **Don't say the anchored calibration is the most accurate.** No-anchor scored better on the test (0.4190 vs 0.4239 selected, 0.4342 vs 0.4378 default). Anchoring was chosen for scale stability.
9. **Don't call the composite ASSISTments score "first-answer correctness".** It mixes scoring and assistance.
10. **Don't let small cells drive a claim** (e.g. the n = 15 prefix-8 cell, the 14 switch answers with interval [−0.05, +0.15]).
11. **A confident ability estimate is not a proof.** Mastery needs the separate evidence gates and the fresh confirmation question.
12. **Don't claim a universal winner among IRT, Elo-style, LKT or hand-over.** Rankings are mixed on FORGET-SE and ASSISTments. Say "won on our closest real dataset".
13. **Don't use the FORGET-SE final exam as evidence** (quiz → exam r = 0.08, every rule 33–50% false).
14. **Don't claim the Advanced level is validated.** In simulation, timed evidence was waived. On DBE, Advanced = Proven (median 2 questions per skill). On CodeBench's final-exam check, Advanced 0.480 vs Proven-only 0.481.
15. **Day one is weak.** With teacher-set difficulty only, every model ≈ flat guess (0.5392 vs 0.5395). Say so if asked about cold start.
16. **One course decides the picker and the memory model.** Settings (0.5, 0.01, calibration settings) were tuned on one course and aren't re-tuned nightly yet.
17. **Accuracy denominators differ** (per assigned vs per attempted question). Never compare across them.
18. **Don't cite the single-seed simulator comparison (2.1%, lapses 170 → 35) as the current engine.** It predates the proof rule becoming the default.

---

## 5. Final control flow of the loop (chalk-diagram version, 8 steps)

1. **Answer in.** The app grades the answer and hands it to the engine.
2. **Guess check.** A very fast answer (under 2 s or 15% of the expected time) that is wrong or guessable skips the ability and difficulty updates. It is still logged for mastery and review.
3. **Update ability.** The student's skill ability and its uncertainty move. A new skill starts from the student's overall ability. Each hint counts 0.7×, and a revealed answer counts half.
4. **Update mastery belief.** Weighted evidence (right/wrong, hints, retries, time, resources) updates how sure we are the student clears the bar. It slowly fades if the student stays away.
5. **Proof gate.** At least 80% sure, plus 2 unaided passes on different question types, plus 1 fresh unaided confirmation, gives **Proven**. Advanced needs 90% sure, 2 hard passes and a timed hard pass.
6. **Pick the next question.** Order: review confirmation → due review → mastery confirmation → practice. Practice aims at about a 70% chance (0.50–0.90) and prefers less-seen questions. Review aims at about 90%.
7. **Review after proof.** The memory model sets each review's due date. One miss triggers a confirm question. A second miss is a lapse, and the skill goes back to practice.
8. **Every night.** Re-estimate new questions' difficulty from fresh answers, keeping the bank anchored. Refit the memory model only if all three checks pass (≥ 1,000 reviews, ≥ 0.002 better on held-out students, still forgets ≥ 0.05 in a month).

Side branches for the diagram: mastery state → help and stuck triggers. Review state → exam and weekly planners.

---

## 6. Content plan: mastery and engine slides (slide-ready, plain names)

### Main slide 1: Proof
- **One message:** "A badge means they can do the next question they haven't seen, not that they finished the work."
- **Chart form:** left, a horizontal dot plot with a dashed chance line at 0.5: "How well each rule ranks a later graded test". Right, three small paired bars: "Share of badges that didn't hold up on the next three new questions", our rule vs "finished the work", one pair per dataset.
- **Exact numbers:**
  - Left (748 first-year programming students, 3,491 student-topic checks): our proof rule **0.636** · our old score rule **0.571** · "70% right after 3 answers" **0.558** · textbook rule **0.554** · chance 0.5.
  - Right: university databases course (1,261 students) **3.3% vs 7.1%** · algebra tutor (342 students) **4.8% vs 14.1%** · programming course (748 students) **23.4% vs 37.0%**.
  - Footer rule, in words: "Proven = 80% sure, two clean passes on different question types, one fresh confirmation."
- **Copy guard:** call the right panel "didn't hold up", not "false proofs". Use no simulated numbers here.

### Main slide 2: We replaced our own ideas
- **One message:** "We tested our own first ideas against real students, and four of them lost, so we replaced all four."
- **Chart form:** four stacked dumbbell rows (before ● → after ●), each on its own scale, with a dashed reference tick where one exists. A one-line "why" sits under each row.
- **Exact numbers:**
  1. Review timing: old fixed steps **0.6450** → our memory model **0.5508** (error, lower is better). The standard memory model, 0.5996, sits as a grey middle dot. "A flat guess scores 0.5442: these students barely forget." 12,345 later-day answers.
  2. Next question: old opening model **0.4402** → ability model **0.4291** (after tuning 0.4278). "Our hand-over rule fired on 14 of 299,566 answers." Why: "Start from what the student already knows."
  3. New-question difficulty: old nightly reset **0.4747** → fixed **0.4398**. True difficulty is **0.4292** (dashed). "Our nightly reset was erasing what each question had learned."
  4. Proof: old score rule **7.5%** → proof rule **3.3%** of badges not holding up (1,261 students).
  - Footer: "One bug we caught in our own test flipped the ranking. We fixed it before deciding."

### Appendix slides
| # | Slide | One message | Chart form | Exact numbers |
|---|---|---|---|---|
| A1 | Memory model, every option | "Our setup beats the standard one, and a guard stops it learning nonsense." | Horizontal bars, lower is better, with a flat-guess line. Plus an inset line chart of "right on review by days away" | Old steps 0.6450 · standard 0.5996 · standard + same-day 0.5811 · ours without same-day 0.5687 · **ours 0.5508** · flat guess 0.5442. Same-day answers −0.018, better in 5 of 5 folds. Inset: 1 day 0.741 → 31+ days 0.800. Guard: tuned curve forgets 0.023 in a month, below the 0.05 floor, refused |
| A2 | Ability model, every option | "Starting from what a student already knows beats every cold start." | Bars grouped as "uses student history" vs "starts cold" vs baselines | History: 0.4285–0.4306 (ours 0.4291) · cold: 0.438–0.439 · old opening model 0.4402 · difficulty only 0.4443 · textbook rule 0.5279 · flat 0.5395. 1,261 students, 299,566 answers |
| A3 | Hand-over rule | "The hand-over never helped: the ability model was better from answer one." | Small table or step chart | Fired on 14 of 299,566. Relaxed: 1.9% / 9.0% / 16.5% handed over → 0.4399 / 0.4395 / 0.4389, vs 0.4291 with no hand-over |
| A4 | New questions warm up fast | "A new question is a guess for about 10 answers, then it's close to true." | Line chart of error by answers per question, with dashed truth | 0–9: 0.5449 · 10–29: 0.4627 · 30–99: 0.4553 · 100–299: 0.4508 · 300+: 0.4256. Teacher's difficulty vs true: correlation 0.26 → 0.98 after calibration |
| A5 | Proof threshold trade-off (**simulated**) | "Stricter proof catches about the same masters and gives fewer wrong badges, at the cost of more questions." | Two-panel bars: masters caught / wrong badges, per setting | Old score rule 90.6% / 1.9% / 7 questions · proof rule at 80% 93.2% / 6.0% / 10 · at 90% 93.8% / 3.9% / 13. 300 simulated learners × 3 runs, 30 days. Title must say "simulated" |
| A6 | Signals make proofs stricter | "How a student answers, not just whether, halves bad badges." | Paired bars | Algebra tutor: right/wrong only 10.3% → every signal 4.8% didn't hold up. Old score rule on the databases course: 64.8% proven at 0.847 held up (signals off) vs 44.6% at 0.860 (signals on) |
| A7 | Fast guesses | "Answers that are too fast to be real don't move ability or difficulty." | Two bars | 2.6% of 5.85 million first tries flagged. Right 17.0% (flagged) vs 70.2% (rest) |
| A8 | Second dataset for reviews | "On a second dataset, the memory model again beats fixed steps." | Single dot with a 95% interval against a zero line | Brier difference −0.0030 [−0.0059, −0.0002]. 631 repeat answers, 69 held-out learners. Predicts recorded scores; it doesn't test schedules |
| A9 | What we can't claim yet | "Prediction, not learning: here is what still needs real students." | Plain list | Day one ≈ flat guess (0.5392 vs 0.5395). One course sets the picker and memory model. No learning-gain test yet. The final-exam check was unusable (quiz → exam r = 0.08). Advanced is untested on real timed data |

Slide-rule check for this section: no version suffixes, no dates, no file or source lines, and plain names throughout. Keep "simulated" in the title of A5.
