---
id: T135
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
replaces: [T066]
assigned_by: product-lead
updated: 2026-12-03
---
# T135: Short first check and restart that keep real mastery

**Built (3 Dec):** pushed on `wbs/5.19-t135-first-check-restart` b484160a. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** A new or returning student needs a short check that sets the plan without wiping evidence they've earned.

**Do:**
1. Build the short diagnostic and restart (old T066) on the live engine (N5), with the live proof rule (F4).
2. Use prototype 2's onboarding experiments on `5.1-research` as reference only.

**Done when:**
- A test shows restart keeps earned proof and changes only what the new check says.
- Same input gives the same plan twice.
- The long-gap restart fires at R-048's 14 days, or the tech lead signs another number. `prototype/api/engine2/triggers.py` uses 21 today.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.14-first-check`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T066 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
