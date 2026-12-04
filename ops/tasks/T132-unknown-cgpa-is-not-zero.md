---
id: T132
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
plan: [B-2c.3]
assigned_by: product-lead
updated: 2026-12-03
---
# T132: An unknown CGPA is unknown, not zero

**Built (3 Dec):** pushed on `wbs/5.13-t132-unknown-cgpa` 67e306b3. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** The base treats an unknown CGPA as 0.0, so case 3 fails a student it knows nothing about.

**Do:**
1. An unknown CGPA gives a typed "unknown": ask the student, or report blocked.
2. Sweep the boundary inclusively at the stored precision.
3. 7.5 is test data until T033's rows (tech-3) are on the base.

**Done when:**
- The A3 rehearsal tests pass on the base, including unknown, equal and just below.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.11-blocked-shape`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
