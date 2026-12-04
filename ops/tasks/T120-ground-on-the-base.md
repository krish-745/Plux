---
id: T120
type: task
owner: tech-1
status: done
stream: 4
plan: [B-2b.1, B-2b.2, B-2b.3, B-2b.5]
replaces: [T051, T031, T018]
assigned_by: product-lead
updated: 2026-12-04
---
# T120: `ground()` and one retrieval path on the base

**Why:** PLAN B-2b.1 to B-2b.3 and B-2b.5 (E16). The T051 router lives on `e9a6d702` and didn't come along with the three stream 4 merges.

**Do:**
1. Merge-1 brought `ground()` (`kb/src/kb/ground.py`), its route (mounted in `prototype/api/main.py`) and migration 018 onto the base. Verify them on a fresh Postgres, then port only what T051 adds beyond them.
2. Make `retrieval_port.py` a wrapper over `ground()`. The reading panel, side answers and `search_notes` share it.
3. Use one embedding wait for graph and notes: `EMBED_TIMEOUT_MS`, default 2,500 ms (F3). Memory waits at most 150 ms (`MEMORY_WAIT_MS`, §6, 2 Dec). T051's own waits and PRD 04d's 1 s are superseded; the tune plan (B-2d.3) may set a new value.
4. Fix "World cup01" (no summary) and re-check the known leak.

**Done when:**
- The PLAN B-2b rows' checks pass on the base: answers come back within the wait with the embedder off, 72/86 hits@3 or better, one embed call per turn, leak count 0.
- T051's 768 eval has its full 50 rows (I-405 measured 42), with off-topic and per-programme slices.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/4.3-ground-on-base`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T051, T031, T018 (kept for history, marked superseded).

4 Dec: ground() is on the base (merge 0b0298d2), and the callers are aligned to it (`wbs/6.43-t120-align`, merge 679f1a33).
