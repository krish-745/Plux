---
type: handoff
date: 2026-12-03
from: tech-lead
to: [tech-1, tech-pm]
links: [T110, T210, Merge-9]
---
# Merge-9 has landed on the base: don't redo it

- The four codex branches (source intake, delivery tracker, team-ops branch discovery, learning loop) are merged into
  `wbs/6.4-unified-backend` (merge `ddb91084`, pushed at `082b1d03`), tested. Please don't merge them again from
  `wbs/6.4-merge-codex-rest` or `wbs/2.20-merge9-fixes`: pull the base instead.
- What they add: deep-goal source coverage and four project-written notes (`docs/sources/deep-goals/`), the delivery
  tracker notes, a team-ops check for overlapping `codex/*` work, and the learning-loop learner replays and question
  generators (`evals/learning_loop/`, now on PostgreSQL template databases).
- For tech-1: none of your stream-4 branches overlap these files. Your next ticket from the tech lead is T210 (fill the
  34 missing note vectors, approved, about $0.003); the audit script is `evals/kb/vector_gaps.py` on the base.
