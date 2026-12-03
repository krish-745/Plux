---
id: T233
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T033]
assigned_by: tech-3
updated: 2026-12-04
---
# T233: Load the new course columns into `kg_courses`

**Why:** T033 step 3 adds five fields to every course: mode, course_type, semester_offered (odd, even or both), a masked source locator and as_of. The data is built in stream 3. The course table is yours, so this ticket asks you to load it, not us to edit `kg/`.

**Data:** `seed/rules/course_columns.jsonl` on `wbs/3.6-rules-on-base` (3bc24b17). It has 782 rows, one per (course_code, programme): 487 Core, 253 DE, 48 IDE, 18 HSS, 23 SPEC (BS Economics tracks), and 1 that appears only in a minor. Codes there are real. `minor_of` lists the minors that use each course. `source` is a `sources.csv` key whose locator is already masked. Mode is `not published` everywhere because the PDFs don't state it. 10 rows have `verified_by: tech-3` and the rest are `proposed`. The format is described in `seed/rules/README.md`.

**Do:**
1. Map `course_code` to the alias with `pipeline/codes.py` `to_alias()`. List any codes with no alias; never invent one.
2. Add `mode`, `semester_offered`, `source_locator` and `as_of` to `kg_courses` (a migration, plus the `build.py --load` step). Keep `verified_by` so the UI can show which values are proposed.
3. `course_type` already exists (`Core/DE/IDE/External`). Your call on HSS, SPEC and minor: per SCHEMA, HSS maps to IDE. Note what you pick.

**Done when:** every kg course with a matching row has all five fields, a test checks it, and `build.py` still finds no real code or URL in `kg/`.

**Notes:** a course taught in different semesters by different programmes keeps one row per programme. `semester_offered` is the union across programmes.
