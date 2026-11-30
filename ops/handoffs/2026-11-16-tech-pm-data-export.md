---
type: handoff
date: 2026-11-16
handle: tech-pm
feeds: [2]
links: [T027]
---
# Handoff: decisions index fixed, prototype data exported

**What changed**
- `docs/references/decisions.md` regenerated; the index check passes again.
- The prototype's git-ignored data was copied to a zip outside the repo for sharing: the two base graphs (`experiments/kg/base/cs/{cse,aids}/out/graph.json`), the synthetic students (`experiments/prototype_1/data/real/students/`) and `course_alias.json`. Nothing was committed. `course_alias.json` holds real course codes, so treat it as anonymity-sensitive.

**Still open**
- Overlap check FAILs: cross-stream merges on 6.1-integration, 2.4, 5.1, 5.2, 6.1-llm-tracing, 7.1, 1.2, 1.3; duplicate D007 on `wbs/3.1-kb-ingest`. Owners need to rebuild those branches.
- `wbs/2.5-prototype-2` exists locally with no commits yet.

**Do first next time**
1. File the 16 Nov meeting priorities as tasks (see `2026-11-16-tech-pm-meeting-kg-mastery.md`).
2. Fresh-clone fix: commit the graphs, students and course_alias (minus real codes) or load the graph from Postgres.
