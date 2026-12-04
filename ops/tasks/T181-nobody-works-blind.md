---
id: T181
type: task
owner: tech-pm
status: doing
stream: 2
replaces: [T013]
assigned_by: product-lead
updated: 2026-12-04
---
# T181: Nobody works blind: one branch map, refreshed every window

**Why:** Teammates and agents couldn't see each other's branches, so work was duplicated (three Plux eval copies, two stream 4 lineages).

**Do:**
1. Refresh `ops/branches.md` at every window from `scripts/branch-map.sh`.
2. `entire brain remember` each merge: what landed, which branch retired.
3. The team-ops start step reads `ops/branches.md` (done in `wbs/1.14-team-realign`).
4. Each handoff names its base SHA.

**Done when:**
- `ops/branches.md` is dated today at each window, and brain recall returns the base and the live branches.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T013 (kept for history, marked superseded).

**Note 2026-12-03 (tech-pm):** Refresh rule (tech-pm, to save tokens): at a window, refresh `ops/branches.md` and regenerate the T161 feed only if the base SHA moved since the last refresh (`git rev-parse origin/wbs/6.4-unified-backend` vs the SHA in the file). Otherwise skip.

**Note 2026-12-03 (tech-pm):** `ops/branches.md` refreshed for base `9deb8a30`: all 148 remote branches listed with merged-by-ancestry flag, stale tips and counts fixed. Needs another run after the 17:00 window if the base moves.

**Note 2026-12-04 (tech-pm), status → doing:** Ongoing by design: tech-pm refreshes `ops/branches.md` at each window when the base moves. No review needed.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** Base moved to `7622ecb5`. `ops/branches.md` header set to 5 Dec / `7622ecb5` and the tips of 23 single-branch rows re-read from origin; the hand-written "Fold into" cells and State counts are untouched (4 Dec). 65 branches new since 4 Dec are listed in the last section of `ops/branches.md` with "Fold into: not triaged" (tech-pm to triage).

**Note 2026-12-05 (tech-pm):** Triaged 65 newly listed branches by local remote-ref ancestry and last-commit age; merge candidates: none confirmed.
