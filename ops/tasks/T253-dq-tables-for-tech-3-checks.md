---
id: T253
type: task
owner: tech-3
status: review
stream: 3
approver: tech-lead
links: [T033, T123, T237, T241, T243, T254]
assigned_by: tech-3
updated: 2026-12-04
---
# T253: The data behind tech-3's DQ checks (code map, prerequisites, reconcile, mode, sources)

**Why:** the DQ scorecard blocked DQ-02, 03, 04 and 05 because there was no map from real codes to the graph's X-codes and no prerequisite rows. DQ-10 was short on mode, and DQ-13 and 14 had no licence or as_of on the rules sources.

**Built on `wbs/3.12-dq-fixes`, from `wbs/3.6-rules-on-base`, all in `seed/rules/`:**
- `course_code_map.csv`: all 474 graph courses map to their real code, matched inside each programme. 450 map to one code, and 24 to a paired first-year code (CE1101/CE1201: either code can fall in either semester, by section). 8 title variants are settled by hand in `course_code_map_overrides.csv`, each with its reason.
- `course_prereq.jsonl`: the ordinance has one prerequisite rule, R008 (8.4(a)): first-year courses before third-year ones. That rule becomes 407 enforced rows. A course page's "Prerequisite" line is kept as advice, never enforced (24 rows). All codes resolve, there are no cycles, and every prerequisite comes in an earlier semester.
- `reconcile.csv`: the PDF and the graph agree on semester and credits for all 474 courses. 6 titles differ in wording only.
- `core_syllabus.jsonl`: course pages for 221 of 256 core courses. Mode is now set on 650 of 787 course rows; the other 137 have no course page and say "not published".
- `sources.csv`: licence and as_of on all 19 sources. Every row in every rules file resolves to a source and has an as_of.
- Extractor fixes: the 4 AI&DS semester VI cores were missing, HS4299's title was cut short, paired first-year codes now cover both semesters of the year, and a course in two elective lists notes the second one.
- `check.py --evidence` writes `dq_evidence.json`, so the suite can read all of this.

**Asks:**
- tech-pm: have `evals/data_quality.py` read `seed/rules/dq_evidence.json` for DQ-02, 03, 04, 05, 10, 13 and 14 (today they're hard-coded BLOCKED).
- tech-1: diff `course_code_map.csv` against `pipeline/course_aliases.json`, which only you hold.
- tech lead: merge `wbs/3.12-dq-fixes` into the unified backend (with T237).

**Not covered here:** `kg_resources`, `documents` and `kg_question_sources` provenance (T243); campus data (T244); DQ-09 and DQ-16 (other owners). `elective_syllabus.jsonl` names textbook authors that the name check flags (5 lines).

**Check:** `python3 seed/rules/check.py --release --evidence` and `pytest seed/rules` (41 pass). Commits: 7e27513c, c033917e, f24c8c2b..

**Done when:** merged into the base, and the suite reads the evidence file.

**Decision (tech lead, 4 Dec): yes, merge.** `wbs/3.12-dq-fixes` goes into the unified backend together with T237 at the 22:00 window, after the tech PM's eval branches.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
