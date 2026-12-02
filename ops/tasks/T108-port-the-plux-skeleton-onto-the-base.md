---
id: T108
type: task
owner: tech-3
status: done
stream: 3
approver: tech-lead
plan: [B-2a.1]
replaces: [T050]
links: [T150]
assigned_by: product-lead
updated: 2026-12-03
---
# T108: Port the Plux skeleton onto the base

**Why:** PLAN B-2a.1 (N2). The skeleton on `wbs/6.4-plux-agent` forks from the old line (209 conflicts whole). The base has no Plux package or mount.

**Do:**
1. Port `prototype/api/plux/` from `236bb452` by path. Reuse the base's door, memory, context, threads, proposals, retrieval and engine bridge as libraries, with no copies.
2. Remove the skeleton's own LiteLLM call (`plux/door.py`) and go through the base's model door.
3. Context ceiling is 50K (E4, 04i §2), not 04c's 8,000.
4. The 12 tools are 04h §3's list (F7, E17). `check_change` and `look_up` stay as code functions.
5. On 2 Dec the 3.1 line changed the tool set: `ebbbd87f` folds `check_change` into `propose_change(dry_run)` (14 typed tools, 16 with voice), and `652cdb14` raises the caps to 17 tools and 2,600 tokens. That's a change to F7 and E17. Bring it to the tech lead as a proposal (T149 item A3); until a §6 row says otherwise, 04h's 12 stand on the base.
6. Before taking any 3.1 feature (`3.1-kb-ingest` contains the other two 3.1 tips), compare it and pick paths with the tech lead. Speech waits for E14 ([T176](T176-phase-l-voice.md)).
7. Keep `/api/professor/turn` until cut-over ([T151](T151-cut-over-from-the-professor.md)).

**Done when:**
- `POST /api/plux/turn` answers in fake mode on the base.
- The `evals.plux` code tier runs.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/3.6-plux-on-base`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T050 (kept for history, marked superseded).

## Notes

- 2026-12-03 tech-3: done on `wbs/3.6-plux-on-base` (pushed, not merged; the merge waits for the tech lead's window). `POST /api/plux/turn` answers in fake mode on the full app, and the Professor route still answers. `python -m evals.plux` code tier runs with no env vars: 7 pass, 2 live only, 1 fail (memory_context 0 of 3, same on the old skeleton; it needs history blocks, B-2a.8 and B-2d.4). Plux tests 33 of 33. The base suite gives the same 17 failures with and without this branch (992 pass).
- What changed: Plux calls the model only through the base's `ModelDoor` (no LiteLLM in `plux/`); `plux/memory.py` is gone and the base's `prototype/api/memory.py` does the rules and index; the 12 tools are 04h's list, unchanged; the 50K ceiling stays. The evals copy is 236bb452's, which is newer than `wbs/3.5-plux-evals`.
- Drift, flagged on T149: memory has 4 types on the base, 04h wants 8 (T149 M4, M8); the side call is `side` in 04g and `side_question` in the base registry (Plux uses the base name).
- Not done: `entire trail link` failed (this login can't see the project's trails).
