---
id: T304
type: decision
owner: tech-lead
status: open
stream: 6
approver: tech-lead
links: [D017, D019, I-506, T046, Q-ENGINE]
assigned_by: tech-pm
updated: 2026-12-06
---
# T304: which scheduler sets the review due dates a student sees in Plux on v2-final?

**Please answer first; talk to tech-2 (author of I-506 and the ladder) before you decide.** The report, the demo and a figure (Fig. 32, I-506) will quote your answer, so they wait on it.

**Why this is open:** the unified backend has two review-date paths, and the docs say only one of them.
1. `engine/review.py` `LadderScheduler` (1, 3, 7, 14, 30, 60, 120 days; pass up, miss down two). `engine/review_log.py` runs FSRS and others only as silent shadows. This is what D017, `04e` and I-506 describe.
2. The mastery path in `prototype/api` (second engine module) sets `due_at` from an FSRS-style memory model (`due = fsrs.due_at(mem, cfg.desired_retention)`) when a skill becomes proven or a due review passes. There is also a `review_ladder` setting used for the levels display.
Both are wired in `main.py`. From code alone I cannot tell which one a student's "due" comes from on v2-final.

**Evidence we have (all simulated):** I-506, 132 dev profiles, 3 seeds: share of card-days above 0.85 recall at a 10% budget: ladder 34.0%, one-rung 32.1%, guarded mix 30.0%, fitted FSRS 28.3%, FSRS defaults 26.9%; reviews a week 9.6 vs 8.9. Every scheduler under-reviews. The simulator's forgetting model was built by us, so it can favour the ladder. **No real student review data exists yet**, so nothing here shows what helps real students.

**Options:**
- **A. Ladder live, FSRS shadow (what D017 says).** Simple, explainable, deterministic, tested; weakest on real-life personalisation. Needs path 2 to be made to agree or be labelled.
- **B. FSRS-style live.** Better grounded in real human review data from other products and personalises with many reviews, but a student in a short demo has few reviews, defaults beat nothing in our own sim, and it is less explainable. Riskier at the deadline.
- **C. Ladder live now, with a rule to promote fitted FSRS when real logs show it predicts recall better.** The shadow log (`score_rows`) was built for exactly this. Cost: needs real logs after launch.

**My suggestion (orch-profiles, a view, not a decision):** C for the submission. Keep the ladder as the answer judges can read, keep FSRS logging, and say in the report that the evidence is simulated and the promotion rule uses real student logs. Make sure path 2 does not contradict it.

**Do:** (1) say which path sets the visible due date on v2-final; (2) confirm A, B or C with tech-2; (3) note it here so the report can quote it.
