---
id: T142
type: task
owner: product-lead
status: open
stream: 2
approver: tech-pm
replaces: [T037]
links: [T103]
assigned_by: product-lead
updated: 2026-12-02
---
# T142: Learner replay receipts on the base

**Why:** Codex's learning loop (`1d3e1a6f`) found that 93 of 132 first-week plans had a prerequisite with zero eligible questions. That is a reachability finding, not a learning claim.

**Do:**
1. Port the cohort replay, route matrix and bank comparison through adapters on the base, against the T103 release.
2. Report fixture hashes, not rows. Never claim learning from simulated students.

**Done when:**
- The replay runs on the base, reproduces twice, and its receipt names the release, seed and policy.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.12-learner-replay-receipts`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T037 (kept for history, marked superseded).
