---
id: T306
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
assigned_by: tech-pm
updated: 2026-12-06
links: [T194]
---
# T306: Add India internships and placements to the dated seed

**Why:** 3rd-year students need internships and 4th-year students need placements, matched to their goal and the month. tech-pm collected 52 internships, 98 placements and two hiring calendars from public job-board APIs and an internal postings file. Decision D11 (based on origin/v2-final): keep them as static dated seed, with no DB migration.

**Files:** `ops/handoffs/internships-placements/` (README.md has the steps; decisions.md has D1-D11; proposal.md; overview.html is the local view).

**Do:**
- Move rows to `seed/dated/` as `internships.jsonl`, `placements.jsonl` and `hiring_calendar.csv` (a `kind` column for both calendars).
- Map the goals (`goal_software_engineer`, `goal_ai_engineer`, `goal_quant`, `goal_founder`, `goal_designer`, `goal_gate_cs`) to the seed's goal ids.
- Set `valid_from` to the as-of date and `valid_to` to as-of plus `refresh_days`, so the loader accepts the rows (D4).
- Add `company`, `city`, `stipend_or_ctc_text`, `apply_url`, `target_year` (3 or 4).
- Add a skill-id lookup for the 76 unmapped skills (D5). Dedupe on company + role + city (D8).

**Caveats:** programme months and licence notes are not yet checked against their sources; 13 internship rows match no goal; 5 "Remote" rows are ambiguous (D3); designer placements are thin (2).

**Done when:** the rows load through `seed/dated/loader.py`, loader tests cover undated-source rows, expired rows and duplicates, and the to-dos route can surface a row for a student by goal.
