---
id: T106
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
replaces: [T063]
links: [T103]
assigned_by: product-lead
updated: 2026-12-02
---
# T106: Port the course-skill mapper onto the base's course-change pipeline

**Why:** The base already runs the course-change pipeline (E15, `6959c0a9`). The mapper on `4.1-course-skill-mapping` targets the old path and conflicts in 6 places.

**Do:**
1. Propose the mapping diff from `c9df3096`, `eab085e8` and `5b4fff8e` against the base runtime. Don't merge the branch whole.
2. Check a graph move, preview and apply, reset and replay, and the goal-impact report against the T103 release.
3. Adding brand-new courses stays on hold (Q-NEWCOURSE, PRD `10`) unless the product lead reopens it. This ticket covers edits through the existing pipeline (E15).

**Done when:**
- Those checks pass on the base; the tech lead reviews the seam.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T063 (kept for history, marked superseded).
