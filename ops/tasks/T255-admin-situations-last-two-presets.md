---
id: T255
type: task
owner: tech-pm
status: open
stream: 6
approver: tech-lead
links: [T059, T140, T188]
assigned_by: tech-lead
updated: 2026-12-04
---
# T255: Admin Situations: check all ten presets run, finish the last two

**Why:** On 17 Nov the Situations page ran 8 of 10 presets; 2 needed the behaviour simulator
(`ops/handoffs/2026-11-17-tech-pm-p11-console-done.md`). Nobody has recorded their status since.

**Do:**
1. Run all ten presets on the current base and list each: runs, fails, or blocked (with the reason).
2. Finish the two that need the behaviour simulator, or mark them blocked with what's missing.

**Done when:**
- A status note on this ticket lists all ten presets with their result on the current base.

**Base:** `origin/wbs/6.4-unified-backend`. Merges through the windows with the tech lead's yes (E18).
