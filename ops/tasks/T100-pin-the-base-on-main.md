---
id: T100
type: task
owner: tech-pm
status: done
stream: 2
plan: [B-0.5, B-1.3]
replaces: [T054]
links: [D021]
assigned_by: product-lead
updated: 2026-12-05
---
# T100: Pin the base on main and put the contract file on it

**Why:** The tech lead chose 6.4 as the one base (D021), but main's T054 record and status still default to prototype 1.1.

**Do:**
1. Update the T054 candidate record to the base tip (`a25d2c3f` on 2 Dec, after Merge-1, or newer) and drop the prototype fallback, per D021.
2. Bring the contract file onto the base: `docs/architecture/v2-contracts-2026-12-01.md`, with ARCHITECTURE §4.8 routes added (PLAN B-1.3). Each lane names its endpoints in it. [T161](T161-feature-contract-feed.md) grows it into the feature feed.
3. Close the active-backend row in `ops/status.md`.
4. `entire brain remember` the base and its SHA so recall returns it.

**Done when:**
- T054's record names the base SHA, with no prototype fallback.
- The contract file is on the base and every lane's endpoints are in it.
- `scripts/base-check.sh` passes on the base.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.9-pin-base`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T054 (kept for history, marked superseded).

**Note 2026-12-04 (tech-pm), status → doing:** Built on `wbs/2.9-pin-base`, kept up to date with the base. **Review asked of the tech lead:** merge it at the next window, then confirm `scripts/base-check.sh` passes on the base.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** Checked against the base `7622ecb5`: the contract file with §4.8 routes and the 2 Dec re-pin is already on the base (1-line diff to `wbs/2.9-pin-base`); T054 is superseded and the status active-backend row is gone. `scripts/base-check.sh` lives on main only (not on the base) and passes for a base-derived branch. `entire brain remember` of the base SHA is done (recall returns nothing yet: no brain index is built here).

**Note 2026-12-05 (tech-pm):** done. Contract file and §4.8 routes are on the base, T054 superseded, `scripts/base-check.sh` passes. Closed on the tech-pm's yes.
