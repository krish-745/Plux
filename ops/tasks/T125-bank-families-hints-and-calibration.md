---
id: T125
type: task
owner: tech-1
status: open
stream: 4
replaces: [T047, T048, T091]
links: [T103]
assigned_by: product-lead
updated: 2026-12-02
---
# T125: Bank item families, premade hints and item calibration

**Why:** Families exist on `4.1-knowledge-graphs` (AI Units, CS GATE DS/Math) and on `e9a6d702` (quant_units, cs_core2), but they aren't in a release.

**Do:**
1. Put every family into the T103 release and run the bank gates on each.
2. T047's acceptance: 20 pinned seeds, 1,000 solve/check seeds, readiness counts, no network.
3. Add premade hints for the premade questions (old T048).
4. Item calibration and the G7 budget (old T091) are stretch work; they don't block the core.

**Done when:**
- The families are in the release manifest with their gate receipts, and T047's checks pass.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T047, T048, T091 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
