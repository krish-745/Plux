---
id: T183
type: task
owner: tech-pm
approver: product-lead
status: done
stream: 1
replaces: [T036]
assigned_by: product-lead
updated: 2026-12-03
---
# T183: Student survey and usefulness check

**Why:** PS deliverables: the quantitative survey and `survey_summary.pdf`. Any usefulness or learning claim needs real students.

**Do:**
1. Run the survey (old T036): R-353 asks for N ≥ 60 in 3 days, reported as marginals. Old T036's subgroup minima are recruitment guidance unless the product lead adopts them.
2. Run the usefulness check (old T092's student half). People only; no interview answers go into a session.
3. Name an event source, denominator and report owner for each real-use measure (M-20 to M-25b, M-28). No claim goes out without them.

**Done when:**
- `survey_summary.pdf` exists, every claim in it cites its numbers, and each real-use measure has an owner.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T036 (kept for history, marked superseded).

**Note 2026-12-03 (product lead):** reassigned to tech-pm, with the product lead approving. People run the survey and the usefulness check. No interview answers go into an agent session. The adoption of subgroup minima and the wording of any usefulness claim stay with the product lead.

**Note 2026-12-03 (tech-pm):** T183 meets its done criteria. The approved survey PDF cites the aggregate counts, and all eight real-use measures have confirmed owners, event sources and denominators. The work is on `wbs/1.21-t183-survey-summary` in commits `814e7aab` (counts), `c25fc009` (PDF, usefulness kit and measures) and `3bca6e05` (charts). People still need to run the usefulness check and bring back aggregate results for product lead approval. Merge into the integration base waits for the tech lead's window.

**Note 2026-12-03 (tech-pm):** Refreshed [I-508](../insights/I-508-student-survey-counts.md) from 97 submissions. The usable sample is 92 after excluding 5 without affirmative consent. This meets the numerical target of 60. The subgroup minima remain recruitment guidance. The [survey PDF](../../evals/survey/survey_summary.pdf) and [builder](../../evals/survey/summary.py) are ready. The [facilitator protocol](../../evals/survey/usefulness-protocol.md) and [blank tally](../../evals/survey/usefulness-tally.md) are ready for a human-run check. The [real-use measures](../../evals/survey/real-use-measures.md) list sources, denominators and confirmed owners. The usefulness check, event validation and reporting, and product lead approval are pending.

4 Dec: the survey summary landed on the base (merge 0112954b): survey impact on PRD v2, real vs synthetic cohort deltas for DQ-16, and the real-use measures. The usefulness check itself is still for people to run.
