---
id: T033
type: task
owner: tech-3
status: open
stream: 3
feeds: [4, 5, 2]
assigned_by: product-lead
priority: top
links: [R-349, R-350, KG-08, Q-HOST]
updated: 2026-11-29
---
# T033: Minors, open electives, academic rules and online credit as sourced tables

**Why:** the endterm guidelines and Appendix A persona 1 ("a CS minor if eligible… stay within credit limits") need these rules. Today the graph has 0 minor rows and 0 rule rows. PER-01, DEMO-22 and a twin pair use a minor cut-off we have no source for, and the planner's credit cap is a placeholder (`experiments/prototype_1/rules.py`, `max_credits_per_sem: 8`). PRD v2: `04` KG-08, `05d` R-349 and R-350, `10` §10.1c.

**What exists:** on `origin/wbs/3.2-site-scraper` and `origin/wbs/6.1-integration`, under `scraping/src/`:
- `minors_extract.py`: minor course lists with slot, option, semester, code, title, L-T-P, credits, source_url, page and fetched_at. Its docstring says the PDF states no eligibility rule.
- `rules_extract.py`: ordinance clause chunks labelled credit_limit, minor_eligibility, online_credit, prerequisite or other, found by keywords.
- `syllabus_html.py`: mode, course_type, prerequisites, objectives, source_url and fetched_at.

Their output isn't in git.

**Do:**
1. Run the extractors and commit the outputs as seed data, with each `source_url` replaced by the masked locator and the snapshot's SHA-256. Snapshots and real URLs stay gitignored, in the private manifest, because they name the institute.
2. Load these tables into the kg seed (with tech-1, who owns `kg/*`):
   - `minor`: minor_id, title, offering_dept, eligible_programmes, excluded_programmes, cgpa_min, min_credits, slots (required and choose-k), earliest_start_sem, max_seats if stated, source, page, as_of.
   - `open_elective` (IDE, HSS, OE): course_code, offering_dept, open_to, excluded_for (own department), slot, semester parity, credits, mode, prerequisites, seats if stated, syllabus_text, learning_objectives.
   - `rule`: rule_id; kind, which is one of credit_min_sem, credit_max_sem, overload_cgpa, minor_cgpa, online_credit_cap, online_credit_allowed_slots, backlog_repeat, graduation_total or attendance; value, unit, applies_to, clause_ref (page and clause), quoted_text, as_of, verified_by.
   - `online_course`: NPTEL or SWAYAM id, title, weeks, credits recognised (if any), mapped skills, licence, as_of. Fetch it during development and save static files only, with no runtime fetch.
   - On `course`, add mode, course_type (core, DE, IDE or OE, HSS, minor), semester_offered (odd, even, both), the masked source locator and as_of.
3. **Needs a person, not a script:** check every `rule` value against its quoted clause (about 30) and fill in `verified_by`. If the institute publishes no minor CGPA cut-off, write `not published`. Never guess one. The student or admin then enters it.
4. Write `sources.csv` under the agreed citation rule (brain `constraints.data.institute`): title, section or page, retrieval date, the snapshot's SHA-256, and the locator with its host masked (`<institute-host>/…`). Real URLs go in the private manifest only. `scripts/anonymity-check.sh` must pass.
5. Hand the planner the `rule` table (tech-2): every credit, overload and online-credit limit is read from it, with no constants.

**Done when:**
- DQ-12 shows 4 of 4 (credit limit, minor eligibility, online credit, prerequisite), each present or marked `not published`.
- Every `rule` row has `quoted_text` and `verified_by`.
- The minor-eligibility twin and PER-01 read the cut-off from a row.
- DQ-01, DQ-02 and DQ-14 pass on the new tables.

**Not in scope:** new-course processing (on hold), and the data quality suite itself (stream 2, R-347).

## PRD v2 delivery check

**Source rules and hand them to the planner**

**Rows:** R-349 R-350. **Owner of record:** tech-3; tech-1 loads typed seed, tech-2 consumes, product lead and tech lead confirm active owner/date.
- Goal/boundary: no invented credit, elective-slot, minor or online-credit permissions. Reuse the offline extractors identified in the task and Nov 30 handoff; person verifies the actual clause, code validates type, applicability and effective term; no source payload leaves local tools. Keep unknown, unpublished, inapplicable and zero distinct.
- Paths/base: stream 3 `scraping/*`, `docs/sources/*`; loader stays in stream 4. Feed T044/T057, T035 census. Block DQ-dependent cases until acknowledged, loaded and verified. Product lead owns organizer answer on masked locators (Q-HOST); online source fetching remains as decided, not assumed approved.
- Check S+H: every hard rule has the clause/page, date, masked locator, hash and human verification; DQ-01/02/06/12/14 pass, DQ-12 4/4 present or explicitly unpublished. Version the dataset; reject a synthetic stale/out-of-programme clause, wrong source hash and unlabeled unknown. A 7.5 synthetic row tests compare mechanics only, never makes case 3 pass.
- Handoff: Data/Personalisation. Give read-only schema, masked manifest hash, coverage by kind/programme and an explicit unknown list. Independent fallback if private snapshots unavailable: schema and synthetic import/unknown test; no harvest or fake academic values.

## Archive intake, 2026-12-01

The archive has three entries with identical bytes for one ordinance PDF. The existing `rules_extract.py` on `cee91fb6` found 36 candidate chunks on the deduplicated file. The keyword classifier returned six credit-limit, one prerequisite and 29 other candidates. It found no minor-eligibility or online-credit candidates in this file.

The filename did not match a known programme in the extractor. The private draft retains the quoted text, page number and snapshot SHA-256. Applicability, effective date, official source locator and human verification are still pending. The Adobe-case checks continue to require verified rows.
