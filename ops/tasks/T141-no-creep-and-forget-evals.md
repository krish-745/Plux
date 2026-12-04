---
id: T141
type: task
owner: tech-pm
status: done
stream: 2
plan: [B-2e.4]
links: [T109]
assigned_by: product-lead
updated: 2026-12-04
---
# T141: No-creep and forget evals

**Why:** PLAN B-2e.4.

**Do:**
1. E2 no-creep and E3 forget evals on the base, using T089's cases once ported ([T109](T109-port-the-agent-and-eval-harnesses-onto-the-base.md)).

**Done when:**
- 0 bait facts and 0 canary hits (3×3).

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Note (3 Dec, tech-pm):** built, ready for the 17:00 window. Branch `wbs/2.16-no-creep-forget`, base f8369ae2 merged. 0 bait facts and 0 canary hits in all 9 runs. Not built: off-the-record, Plux reply rows. Results: `evals/out/agent/noncreep_forget.md`.

**Note 2026-12-04 (tech-pm), status → done:** Done-when met: 0 bait facts and 0 canary hits in all 9 runs (`wbs/2.16-no-creep-forget`). **Review asked of the tech lead:** merge it at the next window. Off-the-record and Plux reply rows weren't in scope, and can be a new task if wanted.
