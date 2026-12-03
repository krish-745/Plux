---
id: T201
type: task
owner: tech-lead
status: done
stream: 6
approver: tech-lead
plan: [G-1, G-3, G-8, L.3]
links: [T172, T150, T151]
assigned_by: tech-lead
updated: 2026-12-03
---
# T201: Agent redesign: talk and role-play become the agent's tools, and the rest of G

**Why:** The agent redesign (DECISIONS §6, 2 Dec, G-1) says every typed message goes to one agent, and talk and
role-play are tools or add-on instructions, not routes. T172 (tech-3) was built as lanes through Plux's router. On
3 Dec the tech lead accepted the lanes as they are, behind `PLUX_LANES_L` (off), so T172 isn't blocked, and moved the
redesign here.

**Do:**
1. Turn the talk and role-play lanes into tools or add-on instructions of the one agent (G-1). Keep T172's rules:
   role-play ends on End, 12 student turns or 15 minutes, no write tools in role-play, the switch rehearsal.
2. G-3: full context for the agent (the session within E4's 50K, profile, plan, memories, habits).
3. G-8: explain the plan's forward path now; the back path waits for G-EDGE (O6).
4. Do it at or after the cut-over from the Professor (T151), so the live path changes once.

**Done when:**
- T172's lane tests pass with talk and role-play as tools, and the router has no talk or role-play route.
- A context test shows the G-3 blocks and sizes within E4's caps.

**Base:** `origin/wbs/6.4-unified-backend`. `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat
any line here.

## Status note (3 Dec)
- One agent with 14 tools; no talk or role-play route; G-3 context via context.gather; ON by default via D2 (695cb3a9). Merged efb2f428. Left: nothing.
