---
id: T187
type: task
owner: product-lead
status: open
stream: 1
links: [T183, T184]
assigned_by: product-lead
updated: 2026-12-02
---
# T187: Product rationale and an anonymised research note

**Why:** PS §3 and §6 want users, survey, personas, requirements, objectives, mastery criteria, metrics, evaluation and trade-offs. [T183](T183-survey-and-usefulness-with-students.md) runs the survey but doesn't own this write-up.

**Do:**
1. One document that answers each PS §3 element, citing PRD v2 and the survey with denominators.
2. Anonymised: no names, roll numbers or quotes that identify a person (`docs/anonymity.md`). Interview answers never go into an agent session.
3. Feeds the report in [T184](T184-submission-pack.md).

**Done when:**
- Each PS §3 element has a section and a cited source or denominator; the anonymity check passes.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
