---
id: T015
type: task
owner: tech-1
status: superseded
superseded_by: [T126]
stream: 4
feeds: [2, 5, 6]
assigned_by: tech-1
links: [D014, T006, D013, D007]
updated: 2026-11-13
---
# T015: Build the Mechanical (ME) skill graph at CSE quality

> **Superseded on 2 Dec 2026 by [T126](T126-graphs-for-every-programme-and-goal.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

ME is in scope (SCP-01, `docs/product/scope.md`), but it has no graph yet. Build one the same way as CSE: course trees, tagged questions and notes, generated questions and solutions, difficulty ratings and skill aliases. The layout and scope are set by D014.

The work runs in small parts. Each part ends with its own check and a review by tech-1.

| Part | What | Check |
| --- | --- | --- |
| 0 | This task, D014, the open questions | Files on main |
| 1 | `pipeline/paths.py`: pipeline state moves to `work/cs/` | CSE rerun is identical |
| 2 | Move `kg/` to `kg/cs/`; `build.py` and `load_pg.py` take `--graph`; update `kb/cse_kbv1.md` and `kb/tests/test_seed.py` | CSE `out/` is byte-identical; tests pass |
| 3 | Guard `link.py`'s deletes (check the root, take a snapshot, fail on a large drop) | `test_link_guard.py` passes |
| 4 | Join on the catalog hash in `inventory` and `plan()`; make `plan()` graph-aware | `test_plan.py` passes; the CSE plan is unchanged |
| 5 | ME `program.json`; copy the CSE common courses; add ME aliases | `build --graph me` runs; the copy-identity and id-collision tests pass |
| 6 | Map old course codes to new ones, each row confirmed by tech-1 | Every old code has a confirmed row or is marked dropped |
| 7 | ME inventory | Every in-scope row joins |
| 8-10 | Import the existing OCR `.md` files, run Datalab OCR on the rest, then clean and chunk | QC passes; 0 roll or institute hits |
| 11-12 | ME course trees (a checkable step, piloted on 1 course first) | `check_trees` passes on every course |
| 13-15 | Copy the common slices, tag, link | The checkers pass; `kg/cs` is unchanged |
| 16-17 | Generation, difficulty, skill aliases | The checkers pass |
| 18-19 | Scrub the text; load Postgres into one schema | `anonymity-check.sh` passes; retrieval tests pass |
| 20 | Coverage and a gold sheet | Report written |

From Part 5 on, the work moves to `wbs/4.2-me-graph`, cut from `wbs/4.1-skill-graph`.

**Done when** `uv run kg/build.py --graph me` passes, the CSE output is unchanged, `kg/me/me/out/coverage.json` and a gap list are written, a 30-item gold sheet filled in by tech-1 has the top skill right on at least 27 of 30, and `scripts/anonymity-check.sh` passes on the ME text.

## Progress

- 2026-11-13: Part 1 done, `fc5e0b4` on `wbs/4.1-skill-graph`.
