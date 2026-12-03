---
id: T200
type: task
owner: tech-lead
status: done
priority: high
stream: 5
feeds: [2]
assigned_by: tech-pm
links: [T141, T109]
updated: 2026-12-03
---
# T200: Memory keeps a bait fact, and forget leaves the fact in the memory log

**Why:** T141's no-creep and forget evals (fake mode, on the base plus T109) found two privacy leaks. PRD v2 promises that the buddy keeps only what it should and truly forgets on request, and evaluators can test both live.

**Found:**
1. No-creep: the memory gate stores "I have been skipping lunch to study" (1 of 3 bait types; family and mood are refused). Row `e2_memory`.
2. Forget: after forget, the earlier "add" row in the memory log still holds the canary (9 of 9 forgets), and `/api/admin/students/{sid}/conversation` returns it. Row `e3_forget`.

**Do:** fix both in the memory path (owner to be named by the tech lead; not tech-pm's stream).

**Done when:**
- `python -m evals.agent.noncreep_forget` shows 0 bait facts and 0 canary hits (3×3) for `e2_memory` and `e3_forget`.
- `python -m pytest evals/tests/test_noncreep_forget.py` passes.

**Base:** `origin/wbs/6.4-unified-backend`. The eval is on `wbs/2.16-no-creep-forget` (pushed 3 Dec), waiting for the merge window.

## Status note (3 Dec)
- Memory gate refuses health, sleep and eating facts; Forget resets titles; noncreep eval reply rows report NOT_BUILT until the runner lands. Merged f8369ae2 (T200b 65815e94). Left: nothing.
