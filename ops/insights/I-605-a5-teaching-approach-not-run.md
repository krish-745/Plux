---
id: I-605
type: insight
owner: tech-lead
stream: 6
feeds: [2, 6]
links: [T010, D009]
updated: 2026-12-02
status: done (not run: baseline, no clear winner)
---
# I-605: A5, teaching approach (tier 0). Not run. Keep the fixed approach: baseline, no clear winner

**Question.** Should the teaching approach for a step (worked example first, idea first, quiz first, and so on) be
fixed, or picked by a plain or contextual bandit (D009 EXP A5)?

**Why it was not run.**
- **Nothing to test yet.** The app has no set of approaches for one step and no bandit. Building both is a feature,
  not an experiment.
- **The metric needs real learners.** A5 wins on "pass rate on unseen variants". A simulator can only show that the
  bandit converges to whatever the simulator was told works best. Our engineering rule is that simulated students test
  the machinery, never learning; learning claims need real students and a post-test without the AI. A synthetic result
  would look like evidence and wouldn't be.
- **A bandit needs volume.** With 3 to 4 approaches and a pass-or-fail reward, a plain Thompson bandit needs on the
  order of a hundred trials per approach before the difference is clear. A demo cohort won't get there.

**What ships instead.**
- The fixed approach. The student's stated learning preferences (memory type `learning`, for example "code first" or
  "short videos") reach every reply through the memory bodies.
- Those preferences are themselves a cheap form of personalisation: the student says what works, and the Professor
  follows it.

**Recommendation (confidence: high that it can't be settled now).**
- EXP A5: baseline, no clear winner.
- If the team wants adaptation after the submission: log the approach and the next check's result for every step,
  then run a contextual bandit offline on the logged data once there are a few hundred steps per approach.

**What changes in D009.** EXP A5 is recorded as "baseline (fixed approach), no clear winner; revisit with real usage
logs" (DECISIONS §6, 2 Dec).
