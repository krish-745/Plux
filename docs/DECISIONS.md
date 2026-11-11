# Planner build decisions (SpiderMan branch)

Choices made while building the baseline Personalise pipeline from the tech-2 build brief. Each one says what was chosen and why. Team-level decisions live in `ops/decisions/`; where this branch departs from one, that is flagged under Drift.

## Drift from team decisions (for the tech lead to resolve before merge)

| Team decision | This branch | Why it differs | To reconcile |
| --- | --- | --- | --- |
| D005 (2026-11-11): the KG lives in Postgres + Apache AGE | The planner reads relational tables and builds the graph in NetworkX at start-up. No AGE | The brief named NetworkX. At sample scale (16 courses, 47 skills) an in-memory graph rebuilds in milliseconds | Keep NetworkX as the planner's working copy, built from whatever tables or AGE graph the KB ends up with. Only `GraphStore.from_session` would change |
| D001/D004 (`origin/kb/v1`): raw-SQL migrations, a multi-level KG with `layer` and `status` on every edge | SQLAlchemy models + Alembic, and a smaller schema (skill levels domain/macro/micro, `tag_source` and `confidence` on tag edges) | The brief named this stack and these tables | Map `course`, `course_prereq`, `course_skill` and `goal_skill` onto kb/v1's catalogue tables, or write a view that serves them |
| `ops/decisions/` is where decisions go | This file | The brief asked for `docs/DECISIONS.md` | Promote anything the team adopts to a `Dxxx` file |

## Data

1. **Sample data only.** `seed/` was empty, so it holds an invented CSE catalogue (16 courses, 41 macro skills, 3 goals, 2 synthetic students). Every file is marked SAMPLE DATA.
2. **CSV per table**, loaded in foreign-key order. JSON columns hold JSON text. `skill_state` isn't seeded; it is derived from `evidence` so the two can't disagree.
3. **Mastery is derived from evidence, deterministically.** A passed course (score ≥ 0.4) gives its skills mastery equal to the score; a quiz gives its score; a claim is capped at 0.3. A skill is mastered at ≥ 0.7. Claims never master (product principle 1, "proof over claims").
4. **Terms are integers 1..8**, mapped to names and dates in `calendar`. A course's `min_year` is checked against `ceil(term / 2)`.
5. **Timeslots are a table** (`days`, `start_hour`, `end_hour`), and an offering points to one. Online courses have no slot and never clash.
6. **Milestones** name a goal skill that should be taught by a course planned within `within_terms` terms of the plan start. When they are enforced: see 12.
7. **Local tests run on SQLite and compose runs on Postgres.** The models use only portable types (JSON, not JSONB). The dev machine had no Docker, so the compose path hasn't been run here yet.

## LLM edge

8. **LiteLLM's network price-map fetch is disabled** (`LITELLM_LOCAL_MODEL_COST_MAP=True`, set in `app/config.py` and the Dockerfile). Without it, importing LiteLLM makes an outbound call that isn't to the model provider.

## Planner (CP-SAT)

9. **Test-out counts.** A course whose every skill the student has already proven is never planned, and it counts as passed when it is another course's prerequisite. This is the "no already-mastered content" rule; a real institute may need a formal waiver, so revisit with real rules.
10. **Core courses are hard** when they are offered in the planning window: an unpassed core course must be planned. A core course the student can't take (CGPA, year) makes the plan infeasible, and the conflict says why.
11. **Filler courses exist only for minimum credits.** Without a `min_credits_per_term` rule, courses that teach no goal skill are pruned. With one, the eligible courses stay in as fillers with a penalty, because a goal plan alone can't always reach the minimum load. The sample catalogue is small, so the sample minimum is 6 credits.
12. **Milestones are hard only when reachable.** If some eligible offering could meet a milestone, it is enforced. If none can (no eligible course teaches the skill by the deadline), the plan still comes back, and the milestone is marked `unreachable` with the reason. One ineligible course shouldn't erase the whole plan.
13. **Student rules can only tighten.** They are added to the institute rules, never in place of them, so "max credits 99" doesn't lift the institute cap.
14. **Online credits** are capped across the planned window only; earlier online credits aren't counted yet.
15. **Objective** (integer weights, set per request in `Weights`): +coverage × goal-skill weight for each gap skill covered; +format for each course in a preferred format; −risk × difficulty × (10 − CGPA, at least 1); −time × terms of delay; −filler for each filler course. A focus skill adds 2 to its weight.
16. **Determinism.** One worker, seed 0, a deterministic time limit (`SOLVER_DETERMINISTIC_TIME`, default 10) and no wall-clock limit. Variables, groups and outputs are built in sorted order, and the plan is serialised as canonical JSON. Two separate processes gave the same SHA-256.
17. **Constraint groups.** Every relaxable hard constraint (each rule, the hours cap, each core course, each prerequisite edge, each milestone, each kept item) gets its own enforcement literal and is passed as a CP-SAT assumption. The same model then explains infeasibility (Phase 5). Being offered, taking a course at most once, and timeslot clashes are always on, because they are facts and not rules.

## Infeasibility explanation

18. **QuickXPlain over constraint groups.** When CP-SAT proves a request infeasible, its assumption core seeds the search. QuickXPlain then shrinks it to a minimal set, checking each subset with a fresh feasibility-only solve. Minimal means dropping any one group makes the rest satisfiable, and a property test checks exactly that. If the core isn't actually infeasible on its own, the search falls back to all groups.
19. **Repairs are verified, not suggested.** Each repair is re-solved before it's shown, and the result goes in `verified`. Only the student's own rules, the hours cap, milestones and kept items are `relax`. Institute rules, core courses and prerequisites are `request_exception`, because a student can't waive them. Extending the horizon by one term is offered when the calendar allows it.
20. **Words come from the data.** `Infeasibility.summary` is a deterministic template over the structured conflict and repairs. The LLM may only rephrase that data, with the checker from Phase 8.
21. **Timeouts aren't conflicts.** If no answer comes within the deterministic time limit, the status is `UNKNOWN`, the conflict is empty, and the response says so instead of blaming a rule.

## Validator

22. **Independence is enforced, not promised.** `app/validator/` reads the raw tables with its own queries and restates the few policies it needs (pass mark 0.4, auto-tag threshold 0.5, test-out, year = ceil(term/2)) instead of importing them. A test fails if it imports `app.planner`, `app.graph` or OR-Tools. Restating policy means a policy change has to be made in two places. That is the price of a second opinion, and the planner/validator agreement tests catch drift.
23. **What it checks:** catalogue membership, window, offering, timeslot and catalogue details (tamper), duplicates, already passed, mastered content, prerequisites (with coreqs and test-out), CGPA/year/programme eligibility, the hours cap, slot clashes, term summaries, every institute, stored and request rule, core courses, reachable milestones and kept items.
24. **Property test.** 40 seeded random requests (random students, goals, horizons and rule mixes): every plan the planner returns validates clean. Each violation kind also has a perturbation test that breaks a valid plan in one way.

## Re-planning

25. **Rolling horizon with a fixed end.** A replan keeps the previous plan's last term. When the clock advances (`current_term`), every earlier term freezes into history, and the rest is solved again from the new current term. New evidence goes into `evidence`, and `skill_state` is recomputed before solving.
26. **Frozen items without a grade are assumed taken, not graded.** They go in `PlanRequest.assume_passed`: they count as passed for prerequisites and are never re-planned, but they add no mastery, because no evidence exists. A frozen course with a failing grade is marked `failed` and goes back into the candidate pool. A core course comes back as a backlog; an elective comes back only if the goal still needs what it teaches.
27. **Every version is stored** with `parent_id`, the full request, the content hash and a diff against the parent's remaining terms: added, removed, moved, unchanged, skills gained and skills lost. Infeasible versions are stored too, so the history shows when a change broke the plan.
28. **One initial migration.** Adding `plan_item.reason` regenerated `0001` instead of adding `0002`, because no database had been deployed from it. From the first shared deployment on, every change gets a new revision.

## Explanations

29. **The LLM sees facts, not the database.** `plan_facts` builds a small JSON from the stored plan: goals, terms, courses with plain-word reasons, coverage counts, uncovered skills with reasons, milestones, frozen history and the diff. The narrative is written from that alone.
30. **The checker allows only what the facts contain.** Every course code (case- and hyphen-normalised) and every number in the text must appear in the facts JSON. That includes codes named in "not covered" reasons, so the text can say why CS304 is out of reach without suggesting it. The text gets one retry with the offending tokens named, then the deterministic template takes over. The template is built from the same facts, and a test checks that it always passes the checker.
31. **No LLM, no problem.** With `LLM_MODEL` unset, explanations come from the template and make no calls. The template is in-product copy, so it still needs a `/humanizer` pass before the demo.

## Pipeline

32. **One entry point.** `app/pipeline.py: personalise(student, text)` runs parse → plan or explain → validate → store → narrate, and counts LLM calls. A vague goal or an unknown course code stops at a clarifying question, and nothing is stored.
33. **Closed world is checked on the way out.** Any course-code token in the result that isn't in the catalogue raises `ClosedWorldBreach`. That guard caught two leaks while it was being built, and both were fixed at the source: clarifications no longer echo the unknown code, and rejected LLM narratives are kept only as a count.
34. **Skipped for now, at the requester's call:** the HTTP API (Phase 9), the admin page and the eval harness (Phase 10). The pipeline function is what they would call.
