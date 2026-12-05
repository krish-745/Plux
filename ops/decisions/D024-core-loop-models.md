---
id: D024
type: decision
owner: tech-2
status: agreed
stream: 5
links: [D021]
updated: 2026-12-05
---
# D024: The core loop's models

**Decision, 2026-12-05:** The core loop uses:

- **Reviews:** FSRS-6 at 0.90 retention, with the two-strike rule for proven skills. Weights are refit nightly behind a guard.
- **Opening questions:** pooled LKT, with weights fitted on other learners, so it works on a learner's first day.
- **Later questions:** 1PL IRT with a learner prior. It runs in the background on calibrated items and takes over a skill only when a nightly gate shows it predicts at least as well as LKT.
- **Item difficulty:** seeded from the authored 1–10 and recalibrated nightly into numbered versions (prototype_2's maths).
- **Mastery:** S2 Signal-Elo at a 0.70 cut. A skill is proven only after a fresh, unaided confirm question.

**Why:**

- On real held-out learners (XES3G5M, 3,613 learners), pooled LKT and learner-prior IRT predict best: Brier 0.1284 and 0.1290, against Fast-K 0.1416 and plain IRT 0.1425.
- In simulation, S2 at 0.70 gives 2–3% false proofs and catches 87–90% of masters.
- FSRS beats the fixed ladder on a real ASSISTments replay: Brier 0.1975 against 0.2005.

**Context:** The package is `experiments/core_loop_final` on `wbs/5.1-research`, built to drop into the unified backend. Making it the live engine replaces `prototype_1_3` (backend N5) and needs the tech lead's sign-off. It can run in shadow first. Two open points:

- Simulated review load is about 2.7 times the old loop's.
- The 0.70 mastery bar is product-facing, so the product lead should see it.
