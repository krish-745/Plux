# T121 handoff: data behind the Adobe cases (tech-1, 3 Dec)

**State (3 Dec, 06:00):** course-facts layer, case 3 blocked, reply guard helper built and tested (28 tests pass). Minors still parked. Branch `wbs/4.8-adobe-case-data` is cut from the base tip `e1bab411`; `scripts/base-check.sh` says OK.

**Decision (product lead, 3 Dec):** leave minors for now. Cases 2 and 3 report blocked until T033's rows are on the base. tech-3's rows are on `wbs/3.6-rules-tables` (`1a455d68`, 62 rows, none verified by a person) and are not cherry-picked.

**Found on the base:**
- `seed/*.csv` is invented sample data (its README says so): 18 courses, 77 offerings, 5 rules. Real institute data goes in new files.
- The real catalogue is `seed_data/kg/*/kg_courses.json` (cs: 372 rows, 59 internal). It has code, semester, course_type, credits, ltpc, summer. It has no delivery mode, effective date, official prerequisites or masked source (`kg/SCHEMA.md` says official prerequisites have no table yet).
- Course-code guards already exist: `app/validator/check.py:151`, `app/llm/schemas.py:67`, `app/planner/problem.py:181`, `prototype/api/main.py:441`. Each needs checking against which catalogue it reads.
- Two data worlds: `app/` reads SQL from the sample CSVs; `prototype/api` reads the `kg_*` tables. The Adobe case tests in `app/planner/tests/test_adobe_cases.py` use the sample CSV world.

**Open:**
1. Which backend serves the Adobe cases (read `docs/backend/ARCHITECTURE.md`). If `app/`, file a task to tech-2 for guard changes (stream 5).
2. Goal graphs and bank trust: leave to T103 (one stream 4 release onto the base). Do not push v34 alone.
3. `scripts/overlap-check.sh` crashed with no module `yaml`; fix before the first code commit.
4. Credit scale: use tech-3's R001 (28) and R002 (16); tech-3 confirms against the ordinance PDF.

**Next:** write the checks first (missing row returns "not published"; unknown course code rejected; unknown stays unknown, never a numeric default), then add the missing course facts as new sourced rows.

## Built (3 Dec)
- `seed_data/course_facts.json` (217 internal courses, six graphs): semester stated; Odd/Even derived from it with basis; delivery mode and effective date `not published` (no local file carries them); prerequisites derived from skill edges (125) or `not published` (92); registry source ids. Built by `kg/build_course_facts.py`, read through `kg/course_facts.py` (`fact`, `is_known`; unknown code raises `KeyError`). Kept outside `seed_data/kg` because `kb/tests/test_seed.py` walks every json there.
- `kg/course_guard.py`: `unknown_codes(text)` for the reply path. Stream 6 wires it in (not done here).
- `app/planner/cases.py`: `Minor` edit (case 3) returns blocked, "not published", until a `minor_min_cpi` rule row exists. Edit in stream 5's file authorised by the product lead.
- Baseline before edits: app cases 11 passed; prototype_1_3 tests 228 passed, 23 skipped; `evals data_quality` INCOMPLETE (DQ-10, 13, 14 fail, existing).
- Not run: the Postgres round-trip test (`kb/tests/test_seed.py::test_seed_round_trip`); path set checked statically instead. Run it before merge.
- `scripts/anonymity-check.sh` exits 1 on existing history and tracked files (git identity, co-author lines, private terms), not on the new files.

## Still open
- Wire `unknown_codes` into the reply path (stream 6, tech lead): task needed.
- Delivery mode, effective date: no local source. Needs tech-3's snapshots or a person.
- Minors and rules (T033) parked; goal graphs and bank trust wait on T103.
