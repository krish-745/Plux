---
id: T151
type: task
owner: tech-lead
status: done
stream: 6
plan: [B-2a.10]
links: [T150]
assigned_by: product-lead
updated: 2026-12-04
---
# T151: Cut over from the Professor to Plux

**Why:** PLAN B-2a.10, ARCHITECTURE §4.9.

**Do:**
1. `/api/professor/turn` and `/turn/stream` forward to Plux, and the Professor leaves the turn.
2. If the gate isn't green, the tech lead signs a §6 row choosing the fallback: PLAN §5 ships the Professor with Plux behind its route, and D022 freezes the agent part only when its gate is green. Phase L lanes build against a pinned Plux interface behind flags meanwhile, so they don't wait on cut-over.

**Done when:**
- The cut-over gate is signed in DECISIONS §6 and the web app works unchanged.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

4 Dec: the cut-over switch landed (`tests/test_cutover_switch.py`); `PLUX_CUTOVER` is on by default in compose, and 0 falls back to the Professor. Merge 45f2a7e3.
4 Dec: cut-over actions landed (merge 665a4086): an agent's plan change gets the Professor's Change card, a typed "go ahead" or "no" answers the open card in code, and the agent's shows reach the web app as actions.
