---
type: handoff
date: 2026-11-16
handle: tech-pm
feeds: [2, 4, 5, 6, 7, 1]
links: [T027, I-503]
---
# Handoff: I-503 UI table, meeting notes on graph source and mastery

**What changed**
- I-503 has a new section under the deliverables table: each deliverable in plain words, where to see it in the app, and a status column (Pass, Partial, No, Not checked, Waiting).
- Meeting notes saved: `ops/insights/2026-11-16-meeting-kg-source-mastery.md`.
- Found in code: the planner reads a git-ignored `graph.json` copy; screens and the Professor read Postgres. That one fact is behind I-503's A2 (fresh clone crashes) and A13 (Adminer edits ignored).

**Half-done**
- Fresh-clone fix not started. Quick path: commit `graph.json`, `experiments/prototype_1/data/real/students/` and `course_alias.json`, then test from a clean clone. Sharper path: the planner loads the graph from Postgres (needs tech-2).
- T027's browser pass (B3, B6) is still open.

**Do first next time**
1. File tasks from the meeting's priorities to their owners (5: graph read path, onboarding sampling, thresholds; 6: repeated answers, NO_TRIGGER wording; 1: frontend, LaTeX).
2. Reproduce the walkthrough bugs: version change with no trigger, topics added and removed in one week.
