---
id: T300
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-05
links: [T295, T299]
---
# T300: Notebook rules the backend doesn't enforce yet

**Why:** `prototype/api/notebook.py` is clean storage: versions are appended, saves are locked per student, there's no model call, and it never writes evidence. Make me notes (`POST /draft`) is code only and honest about gaps. These PRD v2 rules have no server side yet. Routes already asked for in T295 (restore, mixes, search, `propose_change` kind `notebook`) aren't repeated here.
1. **Saving the same thing twice keeps one block** (§3.15 small rules). `POST /notebook` always makes a new block. Dedupe on `source_id` per student.
2. **Filing by course, unit and skill in syllabus order, with Loose** (NB-03). `GET /notebook` orders by save time. The screen does the filing on sample data.
3. **Mistakes come back on the review ladder** (NB-07). There's no link from saved mistakes to the deck.
4. **No saves during a timed mock, check or rapid fire** (NB-04, NB-06). This is only enforced in the frontend. A server guard would refuse a save while an attempt is open.
5. **Make me notes** follows the order of the skill ids passed in. NB-09 wants weak skills first and the student's saved blocks folded in.

**Done when:** each is built or marked won't-do here, with the commit in a note.
