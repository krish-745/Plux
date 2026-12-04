---
id: T033
type: task
owner: tech-3
status: doing
stream: 3
feeds: [4, 5, 2]
assigned_by: product-lead
priority: top
links: [R-349, R-350, KG-08, Q-HOST]
updated: 2026-12-04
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
   - On `course`, add mode, course_type (core, DE, IDE or OE, HSS, minor), semester_offered (odd, even, both), the masked source locator and as_of.
3. **Needs a person, not a script:** check every `rule` value against its quoted clause (about 30) and fill in `verified_by`. If the institute publishes no minor CGPA cut-off, write `not published`. Never guess one. The student or admin then enters it.
4. Write `sources.csv` under the agreed citation rule (brain `constraints.data.institute`): title, section or page, retrieval date, the snapshot's SHA-256, and the locator with its host masked (`<institute-host>/…`). Real URLs go in the private manifest only. `scripts/anonymity-check.sh` must pass.
5. Hand the planner the `rule` table (tech-2): every credit, overload and online-credit limit is read from it, with no constants.

**Done when:**
- DQ-12 shows 4 of 4 (credit limit, minor eligibility, online credit, prerequisite), each present or marked `not published`.
- Every `rule` row has `quoted_text` and `verified_by`.
- The minor-eligibility twin and PER-01 read the cut-off from a row.
- DQ-01, DQ-02 and DQ-14 pass on the new tables.

**Not in scope:** new-course processing (on hold), the data quality suite itself (stream 2, R-347), and the `online_course` list (NPTEL or SWAYAM courses), which T041 covers. The online-credit rules stay here, in `rule`.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — confirm active delivery, private source access under repo rules and Q-HOST

**Source rules and hand them to the planner**

**Rows:** R-349 R-350. **Owner of record:** tech-3; tech-1 loads typed seed, tech-2 consumes, product lead and tech lead confirm active owner/date.
- Goal/boundary: no invented credit, elective-slot, minor or online-credit permissions. Reuse the offline extractors identified in the task and Nov 30 handoff; person verifies the actual clause, code validates type, applicability and effective term; no source payload leaves local tools. Keep unknown, unpublished, inapplicable and zero distinct.
- Paths/base: stream 3 `scraping/*`, `docs/sources/*`; loader stays in stream 4. Feed T044/T057, T035 census. Block DQ-dependent cases until acknowledged, loaded and verified. Product lead owns organizer answer on masked locators (Q-HOST); online source fetching remains as decided, not assumed approved.
- Check S+H: every hard rule has the clause/page, date, masked locator, hash and human verification; DQ-01/02/06/12/14 pass, DQ-12 4/4 present or explicitly unpublished. Version the dataset; reject a synthetic stale/out-of-programme clause, wrong source hash and unlabeled unknown. A 7.5 synthetic row tests compare mechanics only, never makes case 3 pass.
- Handoff: Data/Personalisation. Give read-only schema, masked manifest hash, coverage by kind/programme and an explicit unknown list. Independent fallback if private snapshots unavailable: schema and synthetic import/unknown test; no harvest or fake academic values.

## Progress (tech-3, 2026-12-03)

Steps 1 to 4 and the hand check are done on `wbs/3.6-rules-tables` (pushed): 14 minors, 50 rules and 320 elective rows, all verified, and `check.py --release` passes with DQ-12 at 4 of 4. Step 5 and the kg load now sit with tech-2 and tech-1: see `ops/handoffs/2026-12-03-tech-3-t033-tables.md`. Still not built: `online_course`, elective syllabi and the new `course` columns.

## Progress (tech-3, 2026-12-03, evening)

- The tables now follow the latest ordinance reference (`Ordinances_Rules.md`, `wbs/5.1-research` fece95f6). Every minor has a start semester. 278 elective permission rows sit in `rule.jsonl` in the shape the planner reads. The team planner rules R051 to R059 are verified. Release check passes.
- On the base: `wbs/3.6-rules-on-base` (4e0b313f, from base 420052dc) carries `seed/rules` and `docs/rules/BTech_Ordinance.md`. The sample seed files are untouched.
- The minor CPI rule type is covered by T199: its loader reads all 14 minors and the 7.5 cut-off from these tables as verified. Once T199 and this branch merge, the twin and PER-01 read the cut-off from a row. That's the last Done-when line.
- 2026-12-04 (tech-3): the new `course` columns are built as `seed/rules/course_columns.jsonl` (782 rows, 10 hand-checked), pushed on `wbs/3.6-rules-tables` 74d6881e and `wbs/3.6-rules-on-base` 3bc24b17. The kg load is T233 (tech-1).
- 2026-12-04 (tech-3): elective syllabi are built as `seed/rules/elective_syllabus.jsonl` (objectives, outline, outcomes, prerequisites, mode, assessment and reading). 228 of 279 elective codes have a course page; the other 51 are marked `not published`. 105 rows are flagged for a person to check; they don't block the release. Pushed on `wbs/3.6-rules-tables` a32f8bdf and `wbs/3.6-rules-on-base` 02b9c72e.
- Left: T199 and this branch merging (the tech lead's yes), then the twin and PER-01 read the cut-off from a row. The kg load is T233 (tech-1).

4 Dec: the rules tables landed on the base (`int/3.6-rules-on-base`, merge fa240808). Still left: T199, then the minor-eligibility twin and PER-01 read the cut-off from a row.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
