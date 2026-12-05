---
id: T302
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-06
links: [T301, T295, T299, T300]
---
# T302: Backend side of the five Notebook gaps in T301

**Why:** T301 asks the product lead to settle five open points in PRD v2 §3.15. Each has a backend half. Items marked *(after T301)* wait for the product lead's call; the rest can start now. Restore, mixes, search and `propose_change` kind `notebook` are in T295, never-proof in T299 and dedupe and filing in T300, so they're not repeated here.

1. **Saving a Plux reply** *(after T301 item 1)*. `POST /notebook` should accept a turn as the source: `source_id` = the turn id, with the turn's citations copied into the block, and the skill chosen by code from the turn's retrieved skills. That needs a way to read a past turn's citations and skills by id. Today `TurnBody` drops `thread_id` (see T295), and no turn store is readable.
2. **Units** *(after T301 item 2)*. If the graph has a unit level, expose skill → unit (with order) on the route the Notebook files by. If it doesn't, say so on this ticket so the PRD can drop units.
3. **Limits on Plux's edits, enforced on the server** (inside `propose_change` kind `notebook`, T295):
   - a cap on how many blocks one proposal touches;
   - each proposal records the base version of every block it touches, and is voided if any changed before Accept;
   - a validator reject returns nothing to the student and is logged;
   - a per-student daily cap on unasked proposals;
   - never a delete op for Plux, and a merge keeps the student's text.
4. **Basics:**
   - **Retry-safe saves:** an idempotency key on `POST /notebook`, so a retried save (flaky network, offline queue) doesn't make two blocks;
   - **Export:** `GET /notebook/export` (all blocks, latest versions, JSON or Markdown), and include the Notebook in the memory export;
   - **Privacy:** a test that Notebook text never reaches memory, retrieval indexing, model prompts or request logs (the storage guard covers only imports). Decide whether the dock's sensitive-topic check runs on typed notes;
   - **Empty states:** the course list behind the books should say which courses have no class notes at all, so the screen can say so (`notes_draft` already returns `missing_skill_ids` per skill).
5. **The learning link** *(after T301 item 5)*:
   - a saved mistake raises that skill's review priority, only through the engine's existing review ladder (no second schedule, matching NB-07);
   - "you got this wrong twice" lines come from `evidence_log`, never model memory;
   - a test that nothing else in the engine reads the Notebook.

**Done when:** items 3 and 4 are built with tests; items 1, 2 and 5 are built or marked won't-do once T301 is settled; each has the commit in a note here.
