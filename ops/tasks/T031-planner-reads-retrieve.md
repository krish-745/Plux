---
id: T031
type: task
owner: tech-2
status: superseded
superseded_by: [T120]
stream: 5
feeds: [4]
assigned_by: tech-1
links: [T030, D018]
updated: 2026-11-19
---
# T031: The planner reads goal skills, prerequisites and courses from retrieve.py

> **Superseded on 2 Dec 2026 by [T120](T120-ground-on-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** the retrieval plan, step 7. The graphs now live in Postgres with the graph rules enforced there (T030). `graph.json` is a build output and can drift from what an admin edits in the database.

**Do:** read goal skills, prerequisites and the courses that hold a skill through `kb/src/kb/retrieve.py` (`goal_skills`, `prereqs`, `skill_courses`; every call takes a `graph`) instead of `graph.json`.

**Done when:** the planner's tests pass with the graph loaded from `kg/seed/kg.seed.gz` and no `graph.json` read in the planner.

**Not in scope:** the retrieval functions themselves (stream 4); ask for a new one through a task.
