# Handoff: DE slot fix, prototype gap review, goal-graph review (tech-pm)

## What changed
- Synthetic students: one DE per slot. `evals/students/generate.py` skips a second course in a used DE slot (CSX35/CSX36 share DE-II); `check.py` fails on it. Fixed S043 and S020 (S020 was missed by the scan: late joiner, transcript under `withheld`). Pushed on `wbs/2.2-harness`.
- Reviewed the PS working-prototype list against our plan (no files changed). Gaps once built as planned: Adminer edits and student edits (ADM-03) don't trigger re-processing; Docker, the 5 GB check and the egress test land 4 Dec, too late; graph seed is `.gz`, not CSV/JSON, and nobody has said how vectors ship; nothing tests a second model provider; embedding model undecided; no clean linux/amd64 run; README, licence list and demo video have no owner.
- Reviewed tech-1's goal-KG draft (with Fable 5.2). The team keeps the four separate graphs. Proposed to tech-1: `layer`/`status` on every edge (D004); people set `needs` weights; a shared skill keeps one id across graphs; Founder and Design point to institute courses; a dedupe gate on new skills; load checks (no cycles, no orphans, no reused ids).

## Half-done
- No task file exists for the DE-slot fix. tech-2 still needs to re-pull and run the prototype tests.
- The DE slot map has only DE-II. Ask tech-2 for the CSX31 and CSX46 slots.

## Do first next time
1. Offer to own the egress test and the clean-machine size/time check in slice 1 (stream 2), and file the tasks.
2. Write graph gold checks in evals (SDE plan order; a skill proven once counts for both goals) if tech-1 agrees.
3. Continue T018.

## Feeds
- Stream 5 (tech-2): re-pull profiles.
- Stream 4 (tech-1): graph review points.
- Stream 7: the prototype gaps.
