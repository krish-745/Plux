---
id: T142
type: task
owner: product-lead
status: doing
stream: 2
approver: tech-pm
replaces: [T037]
links: [T103]
assigned_by: product-lead
updated: 2026-12-03
---
# T142: Learner replay receipts on the base

**Built (3 Dec):** pushed on `wbs/2.12-learner-replay-receipts` 2df0293e. Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** Codex's learning loop (`1d3e1a6f`) found that 93 of 132 first-week plans had a prerequisite with zero eligible questions. That is a reachability finding, not a learning claim.

**Do:**
1. Port the cohort replay, route matrix and bank comparison through adapters on the base, against the T103 release.
2. Report fixture hashes, not rows. Never claim learning from simulated students.

**Done when:**
- The replay runs on the base, reproduces twice, and its receipt names the release, seed and policy.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.12-learner-replay-receipts`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T037 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
