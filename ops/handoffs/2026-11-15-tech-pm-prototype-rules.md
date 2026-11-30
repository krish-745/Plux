---
id: handoff-2026-11-15-tech-pm-prototype-rules
type: handoff
owner: tech-pm
updated: 2026-11-15
feeds: [5, 7]
---
# tech-pm, 2026-11-15: prototype follows the institute's rules; API hardened

## What changed (wbs/2.4-prototype-v1: 262b16c, 56df624, c84313a)
- Plans were wrong because `experiments/prototype_1/data/real/course_alias.json` (git-ignored) was missing: every completed course was dropped, so cores for semesters 5 to 8 and the DE slots were pushed out. Built it. The API now refuses to start without it, and `prototype/up.sh` builds it.
- New rule: the first plan of a semester registers its courses. No swap, drop or add (electives and IDE included) until the semester ends. Later semesters still re-plan for the goal. This is a hard constraint in `macro.py`, plus a `verify.py` check, and `reject_course` refuses.
- New check: an IDE can't come from the student's own department (checked from the code letters; AIDS counts as CSE).
- tech-1's stress-test fixes in `prototype/api/main.py`: duplicate answers count once; answer and body size caps; 503 during reset; 404 or 422 instead of 500; `/history` is no longer quadratic.
- API tests now run inside the container (conftest uses DATABASE_URL). 238 engine tests and 20 API tests pass.

## Half-done or open
- The edits to `experiments/prototype_1/` are tech-2's stream (stream 5). They need porting to `wbs/5.1-research`. No trail finding was posted yet.
- Student YAMLs and the alias map hold real-shaped codes (CS1101). Fine for the demo, but they block submission. Fix: rewrite stream 2's profiles to alias codes once.
- The IDE pick is always CBX01/02/03 (ties broken by course code), not chosen for the goal.
- The server handles one request at a time (an engine-wide lock), which is slow under concurrency. Raise it with stream 7.
- N02 and S020 have no transcript shared, so their plans have gaps. This is expected.

## First thing next time
Get the product lead's yes, then post a trail finding on #3 for tech-2 about porting the lock and the IDE check.
