---
id: T294
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-05
links: [T258]
---
# T294: Onboarding and transcript gaps found while wiring v4

**Why:** Onboarding v4 now uses the live check (every format, maths through KaTeX) and reads the transcript after finish. These need backend work.

**Gaps:**
1. **Pass facts are lost at finish.** `/describe` writes the intro and tags, and the draft holds `could_teach`, but `finish` saves only the about line (as the `in-their-words` memory). No route reads tags or "can teach", so You hides them.
2. **The test-out picks a programme too early.** `/teachable` runs before the programme step and uses a default programme. Accept a programme query, or move the test-out after `background`.
3. **The transcript route needs a student id**, so the upload waits for finish. A draft-scoped upload would let it sit with the grades step. Optional.
4. **Deploy check:** `pypdfium2` and `pillow` (pyproject.toml, T205) were missing from a local API venv, so PDFs fell back to "type it". Check the API image installs them.
5. **Two onboarding tests fail on v2-final** since `GOAL_CIVIL_SERVICES` became a mapped goal: `test_options_offer_goals_cores_and_checkable_subjects` and `test_an_unmapped_goal_is_kept_or_swapped_openly`.

**Done when:** each item is fixed or marked won't-do, with the commit in a note.
