---
type: insight
date: 2026-12-01
handle: tech-2
feeds: [2, 1, 7]
links: [T046, T052, D017, D019, I-502, I-505, M-27, Q-ENGINE]
---
# Review timing and proof: ladder, FSRS, a guarded mix, and prototype 2's rule

**Every number here comes from simulated students.** 132 dev profiles, 3 seeds each, offline. The held-out 30 were never generated or read. Two harnesses: a new review-timing simulator (branch `wbs/5.3-t046-review-timing`, `experiments/t046/`, frozen protocol in `SPEC.md`), and the e12 proof harness (branch `wbs/5.3-t045-level-sweep`, `experiments/t045/`).

**Independence (T046 step 1).** The ladder's earlier lead (I-505) came from a simulator written by this stream. This time a different model (a Codex helper, not a different person) wrote the spec and reviewed I-505 for bias first. It found three ways I-505 favoured the ladder:

- **Shared growth rule.** The hidden memory and the ladder grew stability the same way on each pass.
- **Short gaps only.** The FSRS fits were trained on ladder histories with only short gaps.
- **Scoring after review.** Card-days were scored after each review, which rewards the arm that reviews more.

A third model (Antigravity) built the new simulator from that spec. The new simulator differs in five ways:

- **Different memory model.** It uses a two-trace memory that neither scheduler shares.
- **Varied forgetting.** Forgetting speeds vary by student and by card.
- **Long gaps.** It adds 15% missed days and a 14-day holiday.
- **Fair calibration.** It runs a common calibration block that includes gaps of 28 to 56 days.
- **Scoring before review.** It scores every card-day at the start of the day.

## Review timing: the ladder still leads

Share of card-days with hidden recall at 0.85 or above (and at 0.70 or above), and reviews per student per week. Means of 3 seeds; every seed shows the same order.

| Arm | 10% budget (frozen) | 20% budget (post-hoc) | No cap (post-hoc) |
| --- | --- | --- | --- |
| Ladder (D017) | 34.0% / 53.4% / 9.6 | 45.7% / – / 12.0 | 49.8% / 67.5% / 12.7 |
| One-rung limit | 32.1% / 51.7% / 9.5 | 43.1% / – / 11.9 | 47.0% / 65.3% / 12.9 |
| Guarded mix (2 rungs) | 30.0% / 49.1% / 9.2 | 39.4% / – / 11.4 | 42.2% / 60.0% / 11.9 |
| FSRS fitted per student | 28.3% / 45.8% / 9.3 | 37.9% / – / 12.0 | 42.6% / 59.3% / 13.6 |
| FSRS-6 defaults | 26.9% / 44.3% / 8.9 | 35.4% / – / 11.2 | 38.1% / 55.5% / 11.9 |

- **The ladder keeps the most card-days above the bar at every budget.** It also does so per review spent (0.148% of card-days per review against 0.127% for fitted FSRS). With no cap, fitted FSRS spends more reviews than the ladder (13.6 a week against 12.7) and still trails by 7 points.
- **Fast against slow learners (by profile pace) and fast against slow forgetters (by half-life) keep the same order.** The ladder's lead is largest for slow forgetters (49.7% against 38.1% for fitted FSRS). For fast forgetters every arm is within about 1 point (17 to 18%).
- **Reviews per week, slow against fast learners (by profile pace):** ladder 8.3 and 10.9; one-rung 8.2 and 10.9; guarded mix 7.9 and 10.6; fitted FSRS 7.8 and 10.7; FSRS defaults 7.6 and 10.2. Fast learners get more reviews under every arm because pace raises their weekly review slots in the simulator.
- **The one-rung limit (T046 step 4).** Against unconstrained fitted FSRS it gains about 3.9 points of recall for 0.25 more reviews a week. Against the ladder it costs about 2 points and saves under 1% of reviews. A two-rung limit doubles that cost.
- **The fit was not starved by its search grid.** A quarter of fits sat at the grid's lower edge. Widening the grid (post-hoc) moved every number by under 0.1 point.
- **Every scheduler under-reviews these students.** No arm keeps half its card-days above 0.85, but reviewing every card on every attended day keeps 99.95% above it (20 students, one seed, audit). So the low levels are a timing loss that all five arms share, partly from aiming at 0.90 recall at the due date rather than every day in between. Read the order of the arms; the levels say a 0.85-every-day bar costs far more reviews than any arm spends.

## Proof: fast-K holds the bar, prototype 2's rule does not

e12 harness, first Proven per student, seed and topic. False Proven is hidden mastery below 0.80 at that moment.

| Rule | Topics proven | Checks per proof | False Proven |
| --- | ---: | ---: | ---: |
| b: plain bar + Elo | 563 | 18.8 | 0 (0.0%) |
| c: fast-K bar + Elo (ships, D019) | 1,454 | 11.5 | 47 (3.2%) |
| d: prototype 2's rule, corrected adapter | 358 | 2.8 | 164 (45.8%) |
| d: same, no grade or prerequisite prior (post-hoc) | 1 | 11.0 | 0 |
| d: grade prior only, no prerequisite prior (post-hoc) | 320 | 2.8 | 154 (48.1%) |

- **The first arm d run showed 45.5% false**, and its adapter had three wiring faults (`experiments/t045/ARM_D_CHECK.md`). After the fix, the rate stayed at 45.8% on every seed (43%, 50%, 45%). So the rate survives the wiring fix.
- **Prototype 2's rule proves after about 2.8 checks.** Its gate is a cautious bound of 0.80 or more, two different passes, and the last answer a pass. With an informed starting estimate, two passes are enough. With the grade and prerequisite priors both removed, the rule proved **1 topic in all 396 runs**. So its fast proofs, true and false, are carried by the starting estimate. With the grade prior alone (no prerequisite prior) it gives 320 proofs at 48.1% false, the same picture, so **the course-grade prior drives it**. The mechanism: a grade of 0.9 starts the skill at 82.5% expected success with variance 0.55, about 0.3 logits under the 0.80 bound, so two passes close it. So the grade prior is overconfident (`experiments/prototype_2/config.py`: `var_grade`), which would also break `PRN-01` (a grade is a hint, never proof). One mismatch is not ruled out: prototype 2 assumes a guessing floor by question format, while e12 generates answers from one shared curve.

## Recommendation for the tech lead (Q-ENGINE, D017's owner tech-pm)

1. **Reviews:** keep the fixed ladder (D017) as the scheduler. FSRS-6 keeps logging only, as `04e` §1 already says. Neither FSRS arm nor the guarded mix beat the ladder under a simulator built to give FSRS a fair chance.
2. **Proof:** fast-K bar + Elo stays (3.2% false, under the 5% bar). Prototype 2's rule fails the switch condition in `04e` §1 (5% or less false Proven) by a factor of 9. Keep it in shadow (T052 logs its verdicts) and do not switch.
3. **Before anyone retries prototype 2's rule:** its gate must not lean on the prior. One option: count only evidence since the start toward the cautious bound, or require the bound with the prior variance reset. Re-run arm d both ways. That is a stream 5 change to propose, not a decision made here.

**Audit.** A separate reviewer (a Sonnet subagent) checked the timing simulator against `SPEC.md`: ladder rungs and reset, FSRS-6 intervals identical to `prototype_2/memory.py`, scoring before reviews over 4,032 card-days, overdue only from missed days and the holiday, calibration gaps, seeds, clip bounds and fit grid. All passed (`experiments/t046/audit_checks.py`).

Nothing in `engine/review.py`, `engine/cards.py` or the live proof rule was changed.

**Limits.**

- **Simulated students only.** Both simulators are ours.
- **What the review sim leaves out.** It knows nothing about the bank or about students skipping a Revision block.
- **What e12 can't measure.** Its difficulty bands and timed passes are proxies, and arm d is measured on single topics, not multi-topic units.
- **Post-hoc runs.** The 20% budget, no-cap, wide-grid and flat-prior runs were added after the frozen tables were seen, and are labelled so.
