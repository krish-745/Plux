---
id: T241
type: task
owner: tech-2
status: open
stream: 3
approver: tech-lead
links: [T033, T199, T233, R-349, R-381, DQ-06, DQ-12]
feeds: [5]
assigned_by: tech-3
updated: 2026-12-05
---
# T241: The rest of the ordinance as rule rows, on course aliases

**Why:** T033 gave the planner the four rules the guidelines name: credit limits, minor CGPA, online credit and prerequisites. The ordinance has more rules the planner must respect, and today they exist only as text in `docs/rules/BTech_Ordinance.md`. `rule.jsonl` has 337 rows, but 278 of them are open-elective rows, and the rest cover just 15 rule kinds. So a plan can still give a student 4 summer courses, or plan a 13th semester, and nothing stops it. Also, the rules tables still carry the institute's real course codes, while `kg/` uses aliases. T233 maps course rows at load time. The rule and minor rows need the same treatment, so the two sides can be joined.

**Add these as rows**, each with `clause_ref`, `quoted_text`, `as_of` and `verified_by`:

| Rule | Ordinance clause |
| --- | --- |
| At most 3 summer theory courses and/or supplementary exams, combined | §9 |
| CPI below 5.00 needs DAPC recommendation and IAPC approval to continue | §§10–12 |
| Normal length is 8 semesters; at most 12 with permission, and approved withdrawal counts | §§10–12 |
| Open, science and HSS electives run with at least 10 registrations; departmental electives with 6 | §7.4 |
| 75% attendance per course | §§4, 14–17 |
| Grade points AA to F = 10 to 0; DD passes; a repeat counts the new grade in SPI and the better grade in CPI | §§8.7, 13 |
| A failed elective can be swapped for another in its group | §§8.5–8.7 |
| Extra-academic activities are done in the first four semesters, PP/NP, outside SPI and CPI | §8.9 |
| Branch change: not available (the transcription leaves out §6) | §6, marked "not published" |
| Overload: from semester 5, CPI 8.00 or more, one extra course (already a row; check it) | §8.4(c) |

**Do:**
1. Add the rows through `seed/rules/check.py`'s schema. Any value we can't quote word for word gets `status: not published`, never a guess.
2. Run every course code in `rule.jsonl`, `minor.jsonl`, `open_elective.jsonl` and `elective_syllabus.jsonl` through `pipeline/codes.py` `to_alias()`. List codes with no alias; never invent one.
3. Note the new rule kinds on T199, so the planner can read them.

**Check:** `uv run --project kb pytest seed/rules/test_check.py`, plus one new test: each rule kind in the table exists, and no real course code is left in an exported row.

**Done when:** the test passes on `wbs/3.6-rules-on-base`, and a person has checked every new value against its quoted clause (DQ-06; one line each in the T196 sheet).

**Note (tech-3, 2026-12-04):** step 1 done on `wbs/3.6-rules-on-base` (7a32516d). Most of the table already existed (R009–R011, R025, R026, R030, R031, R033–R036). New: R060–R068, quoted word for word from the ordinance PDF. All 3 overload rows and R030 match the PDF. In the table, §7.4 and §8.9 are swapped: registrations are §8.9, EAA is §7.4. R036 keeps "unavailable" as a team call, but the PDF's §6 does allow branch change in special cases after semester 2, and the note now says so. The tests pass (16 pass, 1 skipped). Step 2: there are 332 distinct real codes across the 4 files. The alias test skips without `pipeline/course_aliases.json`. Ask for tech-1: run `pytest seed/rules/test_check.py` where the table exists, to list codes with no alias. Still open: a person's DQ-06 check of R060–R068 in the T196 sheet.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Handed over (tech-3, 5 Dec):** tech-2 now owns this ticket's last step: check each new value in R060–R068 against its quoted ordinance clause, one line each in the T196 sheet (DQ-06). The rows are on `wbs/3.6-rules-on-base` (7a32516d). Watch the §7.4/§8.9 swap and the R036 branch-change note above. The alias list (step 2) is still with tech-1.

**Verification (tech-2, 5 Dec):** confirmed all nine rules R060–R068 for DQ-06. Each result is recorded in the [T196 sprint record](../../evals/labels/T196-SPRINT.md#dq-06-ordinance-checks-for-t241-5-dec-2026). The course alias check is with tech-1.
