---
id: T233
type: task
owner: tech-2
status: done
stream: 4
approver: tech-lead
links: [T033]
assigned_by: tech-3
updated: 2026-12-04
---
# T233: Load the new course columns into `kg_courses`

**Why:** T033 step 3 adds five fields to every course: mode, course_type, semester_offered (odd, even or both), a masked source locator and as_of. The data is built in stream 3. The course table is yours, so this ticket asks you to load it, not us to edit `kg/`.

**Data:** `seed/rules/course_columns.jsonl` on `wbs/3.6-rules-on-base` (3bc24b17). It has 782 rows, one per (course_code, programme): 463 Core, 229 DE, 48 IDE, 18 HSS, 23 SPEC (BS Economics tracks), and 1 that appears only in a minor. Codes there are real. `minor_of` lists the minors that use each course. `source` is a `sources.csv` key whose locator is already masked. Mode is `not published` everywhere because the PDFs don't state it. 10 rows have `verified_by: tech-3` and the rest are `proposed`. The format is described in `seed/rules/README.md`.

**Do:**
1. Map `course_code` to the alias with `pipeline/codes.py` `to_alias()`. List any codes with no alias; never invent one.
2. Add `mode`, `semester_offered`, `source_locator` and `as_of` to `kg_courses` (a migration, plus the `build.py --load` step). Keep `verified_by` so the UI can show which values are proposed.
3. `course_type` already exists (`Core/DE/IDE/External`). Your call on HSS, SPEC and minor: per SCHEMA, HSS maps to IDE. Note what you pick.

**Done when:** every kg course with a matching row has all five fields, a test checks it, and `build.py` still finds no real code or URL in `kg/`.

**Notes:** a course taught in different semesters by different programmes keeps one row per programme. `semester_offered` is the union across programmes.

## Note (tech-2, 2026-12-04)

- Implemented on `wbs/4.2-t233-course-columns` (`b355c258`, off `origin/wbs/6.4-unified-backend`; `scripts/base-check.sh` passed).
- Migration `kb/migrations/022_course_columns.sql` adds `mode`, `semester_offered` (`odd`/`even`/`both`), `source_locator`, `as_of`, and `verified_by` (`tech-3` or `proposed`) to `kg_courses`.
- `kg/load_pg.py` (`course_columns_by_alias()`, `rows()`, `load()`, `SEED_TABLES`) maps `course_code` via `pipeline/codes.py` `to_alias()` (falling back to `prototype/api/seed/course_alias.json` when the private `pipeline/course_aliases.json` table is absent, and listing unmapped codes without inventing aliases; `kg/build.py --load` prints the full unmapped list), unions `semester_offered` across programmes, and preserves the masked `sources.csv` locator.
- `course_type` mapping (`map_course_type()` and `kg/SCHEMA.md`): `Core -> Core`, `DE` and `SPEC` -> `DE`, `IDE`, `HSS`, and `minor` -> `IDE`, `External -> External`.
- Verified: `kg/test_build.py` (35 tests) and `kg/build.py --graph cs|me|econ` pass (including `real_course_codes`); `pytest -q kg/ kb/tests/` passed 143 tests (100 skipped because Postgres/DB is absent here). On this checkout without `pipeline/course_aliases.json`, 64 unique codes (11 `common`, 53 `cs`) matched `seed_data/kg/*/kg_courses.json` and 470 codes had no alias; re-run `kg/build.py --load --reset --export-seed` with `pipeline/course_aliases.json` and Postgres to populate the rest and run DB schema/round-trip tests.
- Merge-conflict checks (`git merge-tree`) against `origin/wbs/6.4-unified-backend`, `origin/wbs/4.2-t125-on-64`, and `origin/wbs/4.4-graphs-all-goals` are clean (0 conflicts). Confirmed done by `tech-1`.
