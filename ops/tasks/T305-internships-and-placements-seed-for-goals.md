---
id: T305
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T034, T303, T304]
assigned_by: tech-pm
updated: 2026-12-06
---
# T305: Internship and placement openings in India as a dated seed, matched to goals (extra credit)

**Why:** The guidelines reward external data shipped as static seed with source and "as of" date (Data and KB 15%), and plans that follow the student's goal and calendar (Personalisation, Adaptation). Public India-only data was collected 5 to 6 Dec: 52 internship rows and 98 placement rows for 6 goals, a 34-row internship hiring calendar (mostly inferred) and a 32-row placement calendar, with sources. Decision D11: static seed in `seed/dated/`, no database migration; link by `goal_ids` only. Files and the plan: [handoff](../handoffs/2026-12-06-internships-seed/HANDOFF-tech1.md), [proposal](../handoffs/2026-12-06-internships-seed/proposal.md), [decisions D1 to D11](../handoffs/2026-12-06-internships-seed/decisions.md).

**Do (after the required deliverables, never before the 23:59 deadline):**
1. Map the six goals to the seed's `goal_ids`.
2. Set `valid_from` = as_of and `valid_to` = as_of + refresh_days so the dated loader accepts the rows (D4).
3. Add fields company, city, stipend or CTC text, apply_url, target year (3 internship, 4 placement).
4. Map the 76 unmapped skills with a lookup file (D5).
5. A Today change-card "Applications for <goal> open in <month>" (D6), as-of label (D7), dedupe on company + role + city (D8): front end work for the product lead.
6. Anonymity pass on every shipped file (see the handoff note), and a test that no row lacks source_url or as_of.

**Done when:**
- The rows load through the dated loader with no rejects, and a focused test passes.
- No named institute appears in any shipped file, and the anonymity check passes.
- A note lists which rows were dropped and why.

**Caveats:** programme months and licence verdicts are not verified against sources; 13 internship rows match no goal; 5 "Remote" rows are ambiguous (D3); designer placements are thin (2 rows). Open decisions D3 to D8 are for tech-1, the tech lead and the product lead.
