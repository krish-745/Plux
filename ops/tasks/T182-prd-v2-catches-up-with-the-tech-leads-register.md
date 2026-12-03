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

**3 Dec:** step 1 and step 3 done on main (`fc66bc9d`: every listed drift fixed, 04i on main and indexed). Step 2: the round count is settled by the tech lead's Loop-2 (4 model calls, 5 tool calls) and the PRD now says so. Still open for the tech lead: does the 5 GB cap count the Postgres image (E13 vs D013 vs `04g`)?
