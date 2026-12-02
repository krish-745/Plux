# T121 handoff: data behind the Adobe cases (tech-1, 3 Dec)

**State:** recon only. No code or data changed yet. Branch `wbs/4.8-adobe-case-data` is cut from the base tip `e1bab411`; `scripts/base-check.sh` says OK.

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
