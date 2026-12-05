---
id: T298
type: task
owner: product-lead
status: done
stream: 1
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-06
links: [T296, T297]
---
# T298: The pinned Notebook screen against PRD v2 §3.15

**Why:** Checked `/riffs/notebook/v1` on wbs/1.11-prd-v2-build against NB-01 to NB-09 (docs/prd_v2/03-experience.md:274-334). Most of it is there. These parts aren't, or work against the PRD:
1. **Remove deletes a student's own note and wipes its versions** (`Notebook.tsx` Remove, `store.ts` remove). NB-05 says every change is kept and a student block is never deleted without a yes.
2. **The Notebook doesn't close during checks** (NB-06). The design system has `NotebookEmpty state="closed"`, but the screen never uses it.
3. **No unit level** (NB-03). `Skill.unit` exists in the data, but nothing groups by it. Courses with 0 saves still show as books; the PRD says one book per course touched.
4. **Saving what Plux said in the main lane is missing** (NB-01). So is edit-by-asking in the dock: the hint "Ask in the dock: make the trees part shorter" has no handler.
5. **Mistakes coming back** (NB-07) is only a static `due` label here. The real reminder lives in the old `/mvp` deck.
6. **A sixth block kind, `side`,** isn't in NB-02's list (text, scene, question, citation, own). Either add it to the PRD or file side answers as `citation`.
7. **The empty state** says what to save but not where the button is (small rules in §3.15).

**Done when:** each item is fixed in a new riff version, or marked won't-do here with a line why.

**Done 2026-12-06** as `/riffs/notebook/v2` (pinned; every Open Notebook link goes there). 1: Remove asks first and is a new version, so History brings it back. 2: closed during rapid fire, checks and timed mocks (`mvp/notebook-lock.ts`). 3: course, unit and skill (no unit goes to "Other"); only courses with saves show. 4: no `side` kind; side answers are citations. 5: Plux turns are saved word for word; edit-by-asking gives one proposal (at most 8 blocks, out-of-date ones dropped). The proposal maker is a labelled sample until the backend route exists (T302). 6: due uses engine data when present, else labelled sample. 7: empty states, "Not saved yet", and Download my notebook. The NAV-05 side pane opens on the Board, from the dock and on Arena results.
