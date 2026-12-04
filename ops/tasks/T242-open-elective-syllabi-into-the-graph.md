---
id: T242
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T033, T233, T126, R-234, DQ-10, DAT-06]
feeds: [5, 1]
assigned_by: tech-3 (proposed; tech lead confirms)
updated: 2026-12-04
---
# T242: Put the open-elective syllabi into the graph

**Why:** the guidelines say: "Include open electives and minors from other departments that students of those branches can take." Persona 1 in the PS, the ChemE student going into software, lives on open electives. On the base, 63 of the 66 interdisciplinary electives (IDE) in `kg/common` are empty stubs: a name, no modules, no skills. So the planner can't price them in skills (DAT-06, R-234), and it can't say what a student would learn. We don't need to collect anything. `seed/rules/elective_syllabus.jsonl` already has 279 parsed syllabi from the curriculum PDFs, with objectives, outline, outcomes and reading.

**How complete that file is:** outline is there for 228 of 279 rows, objectives for 194, outcomes for 192. Prerequisites are there for only 27, and mode for 210.

**Do:**
1. Map each `course_code` to its alias with `pipeline/codes.py` `to_alias()`. List codes with no alias.
2. For each stub IDE course, turn the syllabus outline into modules (topics), the same way the core courses were built.
3. Tag skills against the existing taxonomy. Reuse a skill where it exists (for example, an IDE on statistics reuses the CS statistics skills). If nothing fits, mark the skill "unmapped". Never fail silently; this is the guidelines' new-course rule.
4. Keep the syllabus source and page on each course, as T233 does.
5. Do the same for ECE and EE electives that CSE, AI&DS, ME or Econ students can take, if the `open_to` field in `open_elective.jsonl` says so.

**Check first:** a test that every IDE course on the base has 1 or more modules, or a `not published` reason.

**Done when:** at least 60 of 66 IDE courses have modules and skills, the rest are listed with a reason, and a ChemE profile's plan shows "Teaches {n} skills your goal needs" on at least two open electives.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
