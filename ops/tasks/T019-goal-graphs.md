---
id: T019
type: task
owner: tech-1
status: superseded
superseded_by: [T126]
stream: 4
feeds: [1, 5, 6]
assigned_by: tech-1
links: [D016, D014, T015, T007, T006]
updated: 2026-11-14
---
# T019: Add external resources and goal skills to the CSE graph; build the Founder and Design graphs

> **Superseded on 2 Dec 2026 by [T126](T126-graphs-for-every-programme-and-goal.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

Build what D016 sets: external material from `External Scrapped Data/` linked into the CSE skill pool for SDE and AI, and two standalone graphs for Founder and Design.

| Part | What | Check |
| --- | --- | --- |
| 0 | D016 and this task | Files on main; the tech lead and the product lead have seen D016 |
| 1 | Prep, no model: drop junk and duplicates, set roles, pair solutions and transcripts, map courses to goals, write the off-goal list | Every manifest and links row is kept or dropped with a reason; pairs are 1:1 |
| 2 | Graph names in `pipeline/paths.py`; `kg/cs/ext/`, `kg/founder/`, `kg/design/` | The existing CSE and ME course files are unchanged |
| 3 | Tag external files against the CSE skills; list the files that fit none | Every skill id exists; at most 4 per file; weights sum to at most 1 |
| 4 | New skills (area → topic → skill, `requires`) for the unmatched files; tech-1 reviews; tag those files | Ids unique; no cycles; every new skill has a parent |
| 5 | Founder and Design: skills from their data, then tagging | Same checks, inside each graph |
| 6 | StackExchange tag-to-skill map; keep at most the top 10 answered posts per skill | Each tag mapped once; targets are skills |
| 7 | `needs` from `goal_software_engineer` and `goal_ai_engineer` to every relevant skill; importance for Founder and Design | `pipeline/check_goal_links.py` passes |
| 8 | Postgres: the `origin` column, the `resource` kind and file fields; load; seed | `kb/tests` pass; no edge joins two graphs |
| 9 | Coverage and gap reports per goal; `kg/SCHEMA.md` updated | Reports written; `scripts/anonymity-check.sh` passes |

**Done when** `kg/build.py --graph cs|founder|design` passes, the existing CSE and ME course files are unchanged, the database loads with an `origin` column on every non-skill, non-goal node, every new skill has been reviewed by tech-1 along with 30 sampled tags per goal, and a gap report per goal is written.

## Notes

- 2026-11-14 (tech-1): opened with D016. The architecture diagrams were drafted outside the repo. They move into `kg/` with Part 9.
