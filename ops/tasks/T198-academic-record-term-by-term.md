---
id: T198
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
links: [T133, T199, T186]
assigned_by: product-lead
updated: 2026-12-03
---
# T198: The academic record, term by term

**Built (3 Dec):** pushed on `wbs/5.17-t198-academic-record` b534f114. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** The organisers say a student can enter each semester's courses, credits and scores. The PRD had nowhere to put past terms or grades (PRD `10b` P3, R-380).

**Do:**
1. Backend (Codex lane): an `academic_record` table and API. Each row has course, credits, grade scale, result, term, backlog or repeat, and where it came from (student, transcript, admin). Edits keep history.
2. The record feeds credits left, eligibility ([T199](T199-real-rules-and-honest-gaps.md)) and the CGPA runway. A grade moves the plan's start and time, never proof ([T133](T133-a-grade-is-not-mastery.md)).
3. Admin and the bundled viewer can edit it, and the next request reads the change ([T186](T186-database-viewer-edit-loop.md)).
4. Frontend (product lead with Claude): a "Your record" form on You. Chat check-ins stay as they are and store no marks (KNW-20).

**Done when:**
- Three terms entered for a profile change credits left, eligibility and the runway; each row shows its source; a test shows a grade never marks a skill Proven.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.24-academic-record`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
