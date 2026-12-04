---
id: T182
type: task
owner: product-lead
status: doing
stream: 1
replaces: [T011]
links: [D021]
assigned_by: product-lead
updated: 2026-12-02
---
# T182: PRD v2 catches up with the tech lead's register

**Why:** A dated decision beats an older doc line, but the PRD and old tickets still carry the stale ones.

**Do:**
1. Fix each drift in `docs/prd_v2/`:
   - 04c and 04g: 8,000 tokens → the 50K ceiling (E4, 04i).
   - 04 and 04e: model-judged open answers → the code recipe (E8, M1).
   - Register `10`: Q-ENGINE "prototype 2" → the current engine (N5); prototype 2 is shadow only (F5).
   - Q-VOICE → E14.
   - Q-CAP 300K → not built (F2).
   - 04d and 04g: 1 s embedding wait → F3 plus the memory wait.
   - Q-MODEL → E10's Terra id.
2. Ask the tech lead about two calls the register leaves open: does the 5 GB cap count the database (E13 vs D013 and 04g), and is the round count "four tool rounds" (E2) or four model calls (as built)?
3. Bring `04i` onto main from `6.3-prd-v2-agent-memory` (`67c563f0`).
4. Rewrite `ops/status.md`'s stale rows (done in `wbs/1.14-team-realign`).

**Done when:**
- No PRD line contradicts a DECISIONS row, and `scripts/context-budget.sh` passes.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T011 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
