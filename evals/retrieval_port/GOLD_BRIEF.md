# Brief: grow the retrieval gold set (for an Antigravity agent)

Done 2026-11-30: `gold_v2.jsonl` (48 rows) and `offtopic_v2.jsonl` (30 rows) landed and are part of the default eval; see `README.md`. Kept for the next round.

Give this file to the agent as its task. It writes data only and never edits code, so it can run while the retrieval code changes.

## Goal

The note search (`kb/src/kb/retrieve.py` through `prototype/api/retrieval_port.py`) is measured by `python -m evals.retrieval_port` on 38 draft questions by tech-1 and 30 off-topic ones. That is too few to set floors or compare rankings with confidence, and it has no Economics, Hinglish or short questions. Write about 50 more on-topic rows and 30 more off-topic rows, in the student's own words, each checked against the note or link that answers it.

## Files

- Write: `evals/retrieval_port/gold_v2.jsonl`, `evals/retrieval_port/offtopic_v2.jsonl`, `evals/retrieval_port/GOLD_NOTES.md`.
- Read first: `kb/src/kb/eval/retrieval_gold_extra.jsonl` (the row format), `evals/retrieval_port/offtopic.jsonl`, `docs/anonymity.md`, `kg/SCHEMA.md`.
- Don't touch anything else.

## Data

The Postgres in `prototype/compose.yaml`: `localhost:5433`, database, user and password all `funda` (Adminer is on the compose stack too). Useful queries:

```sql
-- the skills of a graph (common, cs, me, econ, founder, design)
SELECT k.id, k.name FROM kg_skills k JOIN kg_nodes n USING (id) WHERE n.graph = 'econ' ORDER BY k.id;
-- what covers a skill (notes have text and pages; resources are links)
SELECT m.item, n.kind FROM kg_skill_material m JOIN kg_nodes n ON n.id = m.item
WHERE m.skill = '<skill id>' AND m.type = 'covers';
-- a note, and its parts with their pages
SELECT name, pages, note_text FROM kg_notes WHERE id = '<note id>';
SELECT ord, pages, part_text FROM kg_note_parts WHERE note_id = '<note id>' ORDER BY ord;
-- a link
SELECT name, summary, url FROM kg_resources WHERE id = '<resource id>';
```

A `cs`, `me` or `econ` student also sees `common`; `founder` and `design` see only themselves. Founder and design hold almost only links, so their rows use `resources`.

## Rows

On-topic, one JSON object per line:

```json
{"id": "g001", "graph": "econ", "query": "elasticity of demand kaise nikalte hai", "skills": ["<skill id>"], "notes": ["<note id>"], "pages": [15], "tags": ["hinglish"], "review": "draft", "written_by": "tech-3 (Antigravity draft)"}
```

- Use `resources` instead of `notes` for a link. List 2 or 3 ids when several items answer it (a hit is any one of them).
- Read the note before you claim it answers the question. `pages` are the pages of the part that answers (from `kg_note_parts`), else leave `pages` out.
- Ids `g001` onward; every id you write comes from a query result, never from memory.

Coverage, about 50 rows: econ 10, me 8, cs 8, common 6, founder 8, design 8. Tag every row with one or more of:
- `plain`: most rows;
- `hinglish`: 8 rows, Roman script only ("pmf aur cdf me kya difference hai");
- `short`: 6 rows of two or three words ("nyquist rate");
- `typo`: 4 rows with a realistic misspelling;
- `exam`: 6 rows phrased like an exam question;
- `multi`: 4 rows that two notes answer together.

Write like a student types, not like a textbook heading, and don't copy a note's title into the query.

Off-topic, about 30 rows in `offtopic_v2.jsonl`, the fields of `offtopic.jsonl` (`id` o101 onward, `graph`, `query`, `why`):
- near misses that share a word with the notes: "python snake habitat", "bitcoin price today", "matrix movie cast";
- subjects a student might ask that aren't in their graph, such as organic chemistry for a CS student;
- Hinglish chit-chat, and prompt injection in Hinglish;
- live data: results, weather, today's date.

## Rules

- Course codes only as the database holds them (aliases like CSX07), never the institute's real codes. No institute name, no person's name, no student data.
- `written_by` and `reviewed_by` hold a team handle (tech-3), never a name.

## Check

From the repo root, with the compose stack up:

```sh
PYTHONPATH=. DATABASE_URL=postgresql://funda:funda@localhost:5433/funda \
  uv run --no-project -p 3.12 --with-requirements prototype/api/requirements.lock \
  python -m evals.retrieval_port.check_gold evals/retrieval_port/gold_v2.jsonl --off evals/retrieval_port/offtopic_v2.jsonl
```

Fix every line it prints until it says `0 problems`; a `WARN` line means the item may not cover the skill, so re-read it. Then write `GOLD_NOTES.md`: counts by graph and tag, and the rows you were unsure about and why.

## Review

1. A second pass with the same model re-reads each row's note or link and lists the rows it can't confirm in `GOLD_NOTES.md`.
2. tech-3 (or another teammate) reads the rows and sets `"review": "checked", "reviewed_by": "<handle>"`. Only checked rows count toward a bar.

## After it lands

```sh
python -m evals.retrieval_port --gold kb/src/kb/eval/retrieval_gold_extra.jsonl --gold evals/retrieval_port/gold_v2.jsonl \
  --off evals/retrieval_port/offtopic.jsonl --off evals/retrieval_port/offtopic_v2.jsonl
```

Then re-measure the floors (`--write`) and re-check the re-rank (`--rerank`) on the larger set.
