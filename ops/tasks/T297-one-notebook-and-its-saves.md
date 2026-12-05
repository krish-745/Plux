---
id: T297
type: task
owner: product-lead
status: done
stream: 1
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-06
links: [T296, T295, T298]
---
# T297: The Notebook across the places: one store, and each screen saves into it

**Why:** wbs/1.11-prd-v2-build has two Notebooks.
- The pinned screen `/riffs/notebook/v1` runs on sample data. Its header says it calls no server. Saves from other places exist only as dev-bar buttons (`data.ts` `INCOMING`, `store.ts` `receive`).
- The older `/mvp` store (`mvp/notebook.ts`) is what the Board, Arena and the dock really write to, in the browser only.

A student who saves something never sees it on the pinned screen. On wbs/3.14-integration (8b29d949) the pinned screen reads and writes the server (`/api/students/{sid}/notebook`), and the dock and Arena saves reach it. Reuse that client: `riffs/notebook/v1/api.ts` `saveExternal` and `captureExternal`.

**Place by place (PRD v2: NB-01, NB-04, NB-07, NAV-02, NAV-03, NAV-05):**
1. **Today v2:** a wrong deck answer says "Saved to your notebook", but nothing is saved (`riffs/today/v2/Play.tsx:159`). Save it as a question block (item, the student's answer, the right one). When the skill is due, show the saved mistake first, then a fresh question from the same family (NB-07; the old `mvp/deck.ts:78-80` already does this).
2. **Board:** "Save to notes" (a line) and the whole scene go to the old store (`LearnBoard.tsx` around 1438 and 2465). Send them to the pinned Notebook. Mark a line "Saved" once it's kept. Label the drawer's "From the class notes" by origin.
3. **Arena:** after the mock ends, flagged and wrong questions offer Save (`riffs/arena/v1/Mock.tsx` around 128-176). Keep "no saving during the mock" (NB-04), and send the saves to the pinned Notebook.
4. **Dock:** "add to my notebook: …" files a block (3.14 does this live now). The dock also reads the selected Notebook block and answers about it (NAV-02). Edit-by-asking ("make the trees part shorter") gets one proposal (NB-05); today it's only a hint line with no handler.
5. **The side pane (NAV-05)** isn't built anywhere. It should open on the Board, from the dock and on Arena results, and close during rapid fire, any check and any timed mock (NB-06).
6. **The changes tray (NAV-03)** should list Notebook edits with Accept and Undo, next to plan changes and memories.
7. **Plan:** nothing in the PRD asks Plan to save to the Notebook. It only shares the changes tray (item 6). No work here unless the product lead wants it.
8. Retire `mvp/notebook.ts` as a second store once 1–4 write to the pinned one.

**Done when:** a Board line, a deck mistake and an Arena wrong answer each show on `/riffs/notebook/v1` after a reload with no dev-bar button; the pane opens on the Board and on Arena results and stays shut during a check; a Notebook edit shows in the changes tray.

**Done 2026-12-06** on `wbs/1.12-notebook-prd`, merged into `v2-final`. One save path, on the tech lead's shared helper: Board line, scene and /btw, Today v2 wrong answers, Arena results (typed answers too), dock "add to my notebook" and Plux turns all write to the server. A failed save stays "Not saved yet" and retries. Saving twice keeps one block, and a removed block comes back as a new version. NB-07: a due skill deals the saved mistake first, read from the server. Notebook saves and edits list in the changes tray with Undo. The side pane (item 5) shipped with T298. Not live: the reminder pulls once per deck; unsent Board saves show on Notebook v2 only once they reach the server; source ids follow `item-<id>` and `q.id`, not v2-final's earlier `today-q-`/`arena-q-`. Tests: unit tests on a mocked server (no backend run).
