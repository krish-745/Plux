---
date: 2026-11-13
handle: tech-pm
stream: 2
branch: wbs/2.3-architecture-v1
task: none
feeds: [1, 5, 6, 7]
---
# Handoff: Professor turn v1 (box 4B) proposal

## What changed
- `docs/architecture/ProfessorTurn_v1.md` on `wbs/2.3-architecture-v1` (commit 8c5eb72, pushed). It's a proposal for the Professor turn built on D009 §3 and the product rules.
  - **The seven steps:** each one in plain English, marked "agreed" or "proposed".
  - **The rest:** guiding when a goal is vague, context and memory layers, the Board state machine (BRD IDs), autonomy tiers, the list of model calls, evals, a seven-phase build plan and 10 open questions with an owner each.
- **Research inputs:** deep-research ideas we kept are a Socratic default, a leak check, spotlighting, a cache-friendly prompt order, a turn trace and "Why?" view, and editable session notes. Unchecked numbers are left out.
- **A copy is in the local Downloads folder,** with the other architecture v1 files.

## Half-done
- Nothing in the doc is decided. Its open questions go to these owners:
  - **Tech lead (stream 6):** questions 5, 7, 9 and 10.
  - **Product lead:** questions 1, 2, 3, 4, 6 and 8.
  - **Stream 5:** shares question 2.
- `ops/streams.yaml` lists no owner for `docs/architecture/*`. Add a glob for it (probably stream 2).
- The doc is 35 KB, over the 20 KB aim and under the 40 KB fail line. Split it if it grows.
- Two citations aren't checked yet: the source behind the 1.5 s first-words target, and the venue of the Bastani paper.

## Next
1. **Open question 10, the most urgent.** In the prototype, the Board's answer code runs in browser TypeScript (`frontend/src/scenes`, `Part.secret`, on `wbs/1.1-ui-prototype`). A server-side leak check and grading can't trust that. It needs a decision from the tech lead and the product lead under T008.
2. **Ask both leads to read §11 of the doc and answer the open questions.** Then fold the answers into part 3 §8.
3. **T005:** continue the work still open there.

## Standing
- `scripts/anonymity-check.sh` FAILs on five old commits that carry Co-Authored-By trailers (01cada0, 9ba7ecf, 22cfc8d, 2d61429, a83367c). T003's fresh submission snapshot handles them, and today's commit is clean.
