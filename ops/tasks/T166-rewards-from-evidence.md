---
id: T166
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
replaces: [T078, T079]
assigned_by: product-lead
updated: 2026-12-03
---
# T166: Stamps, chalk, streaks and challenges that come only from evidence

**Built (3 Dec):** pushed on `wbs/5.26-t166-rewards` 86a8796c, `wbs/5.28-t166-challenges` 42274ff8, `wbs/5.32-t166-eco09-awards` 11bd7d17. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** PRD v2's You screen. Rewards must never mint proof.

**Do:**
1. Backend for stamps, chalk tiers, streaks, the shop with its limits and the comeback (old T078).
2. Optional daily challenge, stop line, ghost run and confidence bet (old T079), behind flags.
3. A test shows no reward path writes proof.

**Done when:**
- Routes and tests are on the base, and the You screen reads them.
- The 70-day economy simulation (ECO-14) passes for steady, light, irregular, lapsed and cramming students, with a fixed config and a replay receipt; prices match the PRD's ranges.
- The daily deck is seeded by student and date (the same day gives the same 3–5 cards), the stop line holds, and confidence calibration starts at 20 judgments and moves the engine only after 50.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.18-rewards`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T078, T079 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
