---
id: T102
type: task
owner: tech-lead
status: open
stream: 6
links: [D021]
assigned_by: product-lead
updated: 2026-12-02
---
# T102: Retire the duplicate and superseded backend branches

**Why:** `6.6-backend-base` stayed at `a084a0de`, 426 commits behind 6.4 after Merge-1. `6.4-merge-codex` is the same commit as 6.4. `6.5-course-change-pipeline` is already on 6.4. Extra names for one base send lanes to the wrong place.

**Do:**
1. Retire `wbs/6.6-backend-base` and `wbs/6.4-merge-codex` once every checkout targets 6.4.
2. Retire `wbs/6.5-course-change-pipeline` after reset and replay pass on 6.4 (patches match `41af2eca`, `e30f9fc4`; `6959c0a9` adds the unified pipeline).
3. Confirm `shared/anonymity-check-roll-email` and `shared/t003-attribution-off` are in 6.4 and their check still runs, then archive them.
4. Tag before deleting (`archive/<name>-<date>`), and update `ops/branches.md`.

**Done when:**
- The refs are gone from origin, an archive tag holds each tip, and `ops/branches.md` lists none of them as live.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
