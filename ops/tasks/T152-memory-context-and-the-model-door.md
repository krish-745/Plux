---
id: T152
type: task
owner: tech-lead
status: open
stream: 6
plan: [B-2d.2e, B-2d.3, B-2d.4, B-2d.5, B-2d.6]
replaces: [T008, T016]
assigned_by: product-lead
updated: 2026-12-02
---
# T152: Memory, context and the model door: the open rows

**Why:** PLAN B-2d. Memory search is on (§6, 2 Dec). The tune plan and the context blocks are open.

**Do:**
1. B-2d.2e (harder test set, decide yes or no), B-2d.3 (LiteLLM tune plan, $5 or less, N4), B-2d.4 (context blocks 6 and 7), B-2d.5 (why-answers cite notes), B-2d.6 (session goal).
2. Trace every LiteLLM call through the door, dev only (old T016, D015).

**Done when:**
- The PLAN B-2d rows' checks pass, with a tune table per call type.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T008, T016 (kept for history, marked superseded).
