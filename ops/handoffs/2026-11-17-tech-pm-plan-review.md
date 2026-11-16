# Handoff: tech-pm, 2026-11-17 (prototype 1.1 plan review)

**Changed**
- The prototype 1.1 plan has a new Part 8: a review against the PS and against other learning products. It lists the weak points, classes 55 PS lines as covered (16, 10 of them built), partly covered (29) or missing (10), walks one student through four moments, recasts the admin console as eight questions with one button each, and gives edge cases and acceptance criteria.
- tech-pm decided three things on 17 Nov:
  1. Part 8's order replaces Part 7's. By 23 Nov: repair, model door, sources on every item, side questions answered from notes. By 29 Nov: planner from Postgres, onboarding v2, six small student-facing changes, harness and an injection set. By 4 Dec: `/admin` built once, behaviour capture.
  2. Hybrid (vector) search is built only if its own sweep beats keyword search by more than one reachable gold row. Side questions ship on keyword search first.
  3. The Mechanical planner (C0) stays after core.
- Part 4 gained P6 (what the student sees for each behaviour). Part 5 opens on a "Who needs attention?" list and flags a drift with D016. The graph rule (R1) now names a Mechanical student with a Software or AI goal.
- An open question is in `ops/status.md` for both leads: the PRD's lead student is a Mechanical student who wants a software job, and 1.1 plans her degree on CSE courses until C0.
- No code changed.

**Half-done**
- `evals/onboarding/__main__.py` still has the uncommitted, unrun seed edit. It must be run twice and committed before onboarding v2 is compared with v1.
- The new order is about 16.5 days of work against about 14, and its first slice is 7 days in 6.
- The 10 PS lines with no step have no owner or task yet: timed mock tests, "not possible, here is the best valid option", milestones beyond coursework, minors and online-credit rules, the survey, the README data guide, the video, the technical write-up, the product rationale, a statement on scale.
- S1 to S6 and P6 are product proposals. They haven't gone to the product lead through D008.
- The competitor rows are leads from search summaries. The pages weren't opened.
- No tasks were filed for the new steps.

**Do first next time**
1. Step A1 (R0): make `prototype/api/db.py` load `common`, `cs`, `me`, `founder`, `design` in order; add `tenacity==9.2.1` to `prototype/api/requirements.lock`; sync `kb/`, `kg/` and `pipeline/` from `wbs/4.1-knowledge-graphs` together; write down per-graph counts and time per event.
2. In the same step, check whether embeddings work with only the PS's four variables, and leave `llm_openrouter.py` out of the api image.
3. Ask the tech lead for the yes on tech-3's model door (step A2) and for D019, which blocks showing Proven in a demo.

**Checks at the start of this session**
- `scripts/overlap-check.sh` fails on a duplicate D007 on `wbs/3.1-kb-ingest`.
- `scripts/decisions-index.sh --check` passes on main. It fails on `wbs/2.5-prototype-1-1`, which carries D001, D002, D006 and D010 from stream branches that aren't on main.

**Feeds:** 1 (S1 to S6, P6, the lead-student question), 4 (R1 line, the D016 drift, the question-bank gap list), 5 (C0, D019, "Don't know" marker), 6 (model door, total timeout cap, "not possible" replies), 7 (README data guide, fresh-clone start).

Paths: `docs/architecture/prototype-1-1-README.md` (start here), `docs/architecture/prototype-1-1-part8-review-and-revised-order.md` (section F is the order, H the acceptance criteria). Commits: `8a7ca02c` on `wbs/2.5-prototype-1-1`, `b3e0d088` on main.
