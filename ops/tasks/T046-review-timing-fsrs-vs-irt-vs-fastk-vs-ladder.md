---
id: T046
type: task
owner: tech-2
status: superseded
superseded_by: [T136]
stream: 5
feeds: [2, 1, 7]
assigned_by: tech-pm
links: [D017, D019, I-502, I-505, T020, T028, Q-PROOF, Q-SHADOW, M-27]
updated: 2026-12-01
---
# T046: Compare the fixed ladder, FSRS, IRT-style updates and fast-K, and test a guarded mix

> **Superseded on 2 Dec 2026 by [T136](T136-decision-packet-for-levels-proof-and-review-timing.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** two goals pull against each other.
- Mastery wants almost no fake Proven (bar 5%, M-27).
- The fixed ladder (D017) scored 0 false Proven but asks for too many reviews, and it is the same for every student. FSRS asks for fewer reviews and adapts, but in I-505 it let recall fall below 0.85 on more card-days.

**What the repo already shows (read the sources, do not trust this summary):**
- e12 / D019: V7 gate 19 to 33 false Proven per run; plain bar + Elo 0 false but 16.5 to 17.1 checks per proof; fast-K 0 to 5 false and 8.8 to 10.4 checks. Simulated students only.
- I-505: the ladder kept recall above 0.85 on about 100% of card-days at about 7.7 reviews; FSRS-6 defaults 78 to 91% at 18 to 32% fewer reviews. A fitted FSRS did worse, probably because ladder-driven logs only have short gaps. The simulator is our own, and the ladder's lead partly reflects its growth rule.
- `04e` §1 and §8: fast-K ships; prototype 2 (IRT-style, FSRS-6) runs in shadow; the ladder schedules and FSRS-6 only logs.

**Do:**
1. Build a simulator for review timing with students who forget at different speeds and with deliberately varied gaps, so FSRS can see long gaps. Have it designed or reviewed by someone other than the author of the ladder's result.
2. Compare these arms on the same students: ladder; FSRS-6 defaults; FSRS fitted per student; a guarded mix (the ladder as a floor, FSRS allowed to stretch or shorten within a stated limit); and, for proof, plain bar + Elo, fast-K and the prototype-2 rule (arm d in e12).
3. Report per arm: false Proven, recall above 0.85 and 0.70 by card-days, reviews per student per week, and reviews for fast against slow learners.
4. Try the limit: FSRS may move a due date by at most one rung. Report what the limit costs and gains.
5. Recommend one setup to the tech lead. Do not change `engine/review.py` or the proof rule; the switch is a decision (D017's owner is tech-pm).

**Done when:** a table of all arms with the numbers above is in an `ops/insights/` file, with held-out students untouched, a plain-words recommendation, and a clear statement that results are from simulated students.

**Note (tech-2, 2026-12-01):** table, recommendation and limits in `ops/insights/I-506-review-timing-and-proof-arms.md` (branches `wbs/5.3-t046-review-timing`, `wbs/5.3-t045-level-sweep`). Simulated students only. Recommendation for the tech lead: keep the ladder and fast-K; prototype 2's rule stays in shadow (45.8% false Proven, carried by an overconfident course-grade prior: grade prior alone gives 48.1% false).

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T028](T028-log-every-review.md) logging and [T052](T052-wire-the-engine-in-shadow.md) shadow seam, live switch only after real review bar

**Retention and proof-policy comparison**

**Rows:** R-170 R-213 R-251. **Owner:** tech-2; tech lead approves ship/retain, product lead approves meaning of lost levels and labels.
- Goal/boundary: due reviews catch faded capability without inventing failures. Reuse T028/T020/e12, ladder and I-505; a separate sensitivity cohort deliberately differs from the assumed learner model. Code schedules; model explains.
- Paths/base: `experiments/*`, stream 5 review code, T052; no shared proof switch or live fit without approval.
- Check B→S: same inputs/seeds across ladder, default/fitted FSRS and approved mix; report both simulated cohorts, false Proven ≤5% where required and checks/proof. Shadow writes recall for both policies and never changes due action. FSRS switch needs 1,000 real reviews and lower held-out log loss. Stretch R-213: skip a due review in a fixed clock and check one level drop under the approved interpretation; retained proof provenance, no duplicate drop on replay. Don't equate an unattempted review with failed work; product lead resolves the wording/behavior conflict.
- Handoff: Mastery. Cost/accuracy report and signed policy versions, no real-learning claim. Fallback keep ladder and compare on dev, report missing real reviews.
