---
id: T164
type: task
owner: product-lead
status: open
stream: 1
replaces: [T064]
links: [T143]
assigned_by: product-lead
updated: 2026-12-02
---
# T164: The admin and eval lab reads the bundle and the engine

**Why:** The `/mvp` admin lab shows presets, before and after, the change card, levers, the clock, the bank by trust, the proof rule beside its shadow, the model grid and held-out. Today it reads sample data.

**Do:**
1. Each panel reads T143's bundle or an engine route, never frontend logic.
2. The product-owned presets and weak/strong split (old T064) stay product-owned.

**Done when:**
- Every admin panel's data comes from a route or the bundle.

**Frontend:** built by the product lead with Claude. Codex may research and inventory; it never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/1.15-mvp-on-backend`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T064 (kept for history, marked superseded).

## Note (tech lead, 4 Dec)
- The eval registry and bundle (T143, `wbs/2.15-eval-registry`) are being pre-merged for tonight's window on
  `int/6.52-evals`. Once they're on the base, the admin's Measure pages (Checks, Cost and speed, Coverage) can read
  them instead of sample data. tech-pm has capacity and owns T143: the tech lead suggests tech-pm takes the backend
  half of this ticket; the product lead keeps the frontend half. New admin tickets: T256 (course changes screen), T257 (agent view), T255 (Situations); renumbered from T253 and T254, which tech-3 also used.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
