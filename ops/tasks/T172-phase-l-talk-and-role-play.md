---
id: T172
type: task
owner: tech-3
status: done
stream: 3
approver: tech-lead
plan: [L.3]
replaces: [T082]
assigned_by: product-lead
updated: 2026-12-03
---
# T172: Phase L: talk and role-play lanes

**Why:** PLAN L.3. Builds now against a pinned Plux interface behind a flag (D022: phase L in parallel), and joins the live turn only after the cut-over is approved ([T151](T151-cut-over-from-the-professor.md)).

**Do:**
1. Talk and role-play lanes, modality routes and the switch rehearsal (old T082).
2. The role-play cap is 12 turns or 15 minutes (Q-ROLECAP), tuned after five students.

**Done when:**
- Lane tests pass on the base behind the flag.

Outside the core, still built (N3, D022). It runs on its own branch behind a flag, off by default, and never changes a core path without the path owner's yes. It merges after the core gate is green, with the tech lead's yes. The product lead sets the order.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/3.8-talk-role-play`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T082 (kept for history, marked superseded).

## Unblocked (tech lead, 3 Dec)
- **Lanes accepted as built**, behind `PLUX_LANES_L` (off). Turning them into the agent's tools under G-1 moves to
  [T201](T201-agent-redesign-lanes-become-tools.md) (tech lead). Nothing to rework here.
- **Merge now, switch off:** approved; it doesn't wait for the core gate (F11), because nothing reaches students
  while the switch is off. The base's merger tests and merges `wbs/3.8-talk-role-play`.
- **Role-play cap (Q-ROLECAP) 12 turns or 15 minutes:** being checked on a small synthetic set
  (`wbs/6.18-rolecap-check`, off this branch); accepted unless that check finds a problem.
- Keep pushing to `wbs/3.8-talk-role-play`; later fixes go through the same merger.

## Done (tech-3, 3 Dec)
- Merged into the base by the tech lead (420052dc), switch off. Lane redesign continues in T201; the role-play cap check runs on `wbs/6.18-rolecap-check`.

## Status note (3 Dec)
- Talk and role-play lanes merged behind PLUX_LANES_L (off) as 420052dc; since D2 the lanes are the fallback and T201's agent is the default. Owner's status kept.
