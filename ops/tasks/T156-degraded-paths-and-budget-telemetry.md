---
id: T156
type: task
owner: tech-lead
status: done
stream: 6
replaces: [T087]
assigned_by: product-lead
updated: 2026-12-03
---
# T156: Degraded paths and budget telemetry

**Why:** E7: a fallback everywhere. F2: the door's 500 calls a day; the 300,000 tokens per student isn't built.

**Do:**
1. Every call type has a tested fallback. The admin status shows degraded counts, spend and the cap (old T087).

**Done when:**
- A test per call type with the model off; `/api/admin/status` shows the counts.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T087 (kept for history, marked superseded).

## Status note (3 Dec)
- A model-off fallback test per call type; embedding fallbacks counted; /api/admin/status has a budget block. Merged 9ec86a67 (follow-up 9461191e L2b). Left: nothing.
