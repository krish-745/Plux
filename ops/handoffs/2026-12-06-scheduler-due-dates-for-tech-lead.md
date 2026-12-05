# Handoff for the tech lead (with tech-2): which scheduler sets the due dates a student sees

Ticket: T304 (owner tech-lead, assigned_by tech-pm). Related: T290 (169-profile seed proposal), D017, D019, I-506.

Files to read, nothing else:
- `engine/review.py` (LadderScheduler, the live ladder) and `engine/review_log.py` (FSRS and others as silent shadows).
- `prototype/api/engine2/engine.py` lines 138-156 (`fsrs.due_at(mem, cfg.desired_retention)` sets `due_at` when a skill becomes proven or a due review passes) and `prototype/api/engine2/levels_router.py` (`review_ladder` setting).
- `ops/insights/I-506-review-timing-and-proof-arms.md` (simulated only: ladder 34.0%, one-rung 32.1%, guarded mix 30.0%, fitted FSRS 28.3%, FSRS defaults 26.9% of card-days above 0.85 recall; 132 dev profiles, 3 seeds).
- `docs/prd_v2/04e-engine-and-learning-math.md` section 1 ("FSRS-6 logs, never schedules").

Question: on v2-final, which of the two paths decides the due date shown to a student? Then confirm option A, B or C in T304 with tech-2, and note it there. The report, demo and Fig. 32 quote the answer.
