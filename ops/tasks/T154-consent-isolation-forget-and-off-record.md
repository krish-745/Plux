---
id: T154
type: task
owner: tech-lead
status: done
stream: 6
approver: tech-3
replaces: [T084, T086]
assigned_by: product-lead
updated: 2026-12-03
---
# T154: Consent, isolation, forget and off the record

**Why:** 04c's off-record lane and 03f's forget cascade. The base already has a recursive forget (`forget.py`).

**Do:**
1. Off the record stores nothing. Forget reaches rows, turn text and vectors. One student never sees another's data (old T084).
2. The student can view, change and forget what Plux knows (old T086); the screen is [T162](T162-wire-mvp-to-the-backend.md).

**Done when:**
- 0 canary hits after forget across every derivative (rows, turn text, vectors, summaries, notes, cards, the arc, traces) and every delayed job, 0 rows written off the record, and an isolation test passes.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T084, T086 (kept for history, marked superseded).

## Status note (3 Dec)
- Forget reaches every copy; off the record stores nothing; isolation checked; evals/privacy. On the base as 7624ca5e (direct commit). Left: nothing.
