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
6. **Milestones** are hard: a milestone's skill must be taught by a course planned within `within_terms` terms of the plan start.
7. **Local tests run on SQLite and compose runs on Postgres.** The models use only portable types (JSON, not JSONB). The dev machine had no Docker, so the compose path hasn't been run here yet.

## LLM edge

8. **LiteLLM's network price-map fetch is disabled** (`LITELLM_LOCAL_MODEL_COST_MAP=True`, set in `app/config.py` and the Dockerfile). Without it, importing LiteLLM makes an outbound call that isn't to the model provider.
