# Knowledge graphs (experiment copy)

A copy of stream 4's graph work from `origin/wbs/4.1-knowledge-graphs` at `4e1b405` (2026-11-14), for experimenting on this branch. The branch stays the source of truth: changes made here do not flow back.

| Folder | What |
| --- | --- |
| `kg/` | The graph: per-course JSON trees (`kg/cs/{common,ide,cse,aids,ext}`, `kg/me`), `build.py`, `load_pg.py`, `ext.py`, the 3.5 MB seed `kg/cs/seed/kg.seed.gz`. Schema: `kg/SCHEMA.md` |
| `pipeline/` | OCR, clean, chunk, tag, link, difficulty, goals, aliases, external material |
| `kb/` | The 4.1 version of `kb/`: migrations `001`, `004_graph`, `005_external`, `006_same_as`, and the loader. It differs from this branch's own `kb/`; keep them apart |
| `docs/ref/` | Snapshots of D004, D013, D014, D016, I-401 to I-404, T006, T015 and T019 |

Paths resolve relative to this folder (`pipeline/paths.py`), so run commands from here:

    uv run --project kb python kg/build.py --graph cs                 # validate, write kg/cs/*/out/
    docker compose -f kb/compose.kb.yaml up -d
    uv run --project kb python kg/build.py --graph cs --load-seed     # fill Postgres from the seed

Tests are copied as they are on the branch but have not been run here. Not copied: `pipeline/course_aliases.json` (the private real-code table, never committed); 7 pipeline tests and any step that converts real codes need it.
