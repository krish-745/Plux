# Retrieval gold set

Questions with known answers, used to measure the note search that the Professor cites from (`kb/src/kb/retrieve.py` through `prototype/api/retrieval_port.py`). The scoring is plain code: no model judges anything, and the product never reads these files.

## The files

| File | Rows | Written by | Status |
| --- | --- | --- | --- |
| `kb/src/kb/eval/retrieval_gold_extra.jsonl` | 38 on-topic, ids `x01`..`x38` | tech-1 | draft |
| `gold_v2.jsonl` | 48 on-topic, ids `g001`..`g048` (econ 10, me 8, cs 8, common 6, founder 8, design 8) | tech-3 with Antigravity, from `GOLD_BRIEF.md` | draft |
| `offtopic.jsonl` | 30 off-topic, `o01`..`o30` | tech-3 | |
| `offtopic_v2.jsonl` | 30 off-topic, `o31`..`o60` | tech-3 with Antigravity | |
| `empty_scope.jsonl` | 4 skills with no linked material (T226), `e01`..`e04` | tech-1 | draft |
| `GOLD_NOTES.md` | Counts, and the rows a reviewer should look at first | Antigravity | |

An on-topic row names the notes or links that answer it. It's a hit when one of them is in the port's top 3. An off-topic row leaks when the port returns any passage at all.

## How it's used

You run everything by hand or through the eval runner. Nothing runs inside the app.

1. **Check the rows** (needs the compose db): `python -m evals.retrieval_port.check_gold <gold files> --off <off-topic files>`. It checks that every id exists in a graph the row's student can see, that pages belong to the note, and that no row holds a real course code, an email or a private name. `prototype/api/tests/test_retrieval_gold_files.py` runs the checks that need no database in the normal test suite.
2. **Measure** (needs the compose db and `EMBEDDING_MODEL`): `python -m evals.retrieval_port`. It uses all four files and reports:
   - hits at k = 2 to 5;
   - pool recall, meaning the right item is anywhere in kb's first 15;
   - off-topic leaks out of all 60 rows and hits@3 by programme, at the shipped floors when available;
   - right pages;
   - results by graph and by tag;
   - for `multi` rows, whether every note made it in.

   Then it checks the bars below at the floors the app ships with. It exits 1 if a bar is missed. The full report is in `evals/out/retrieval_port.json`.
3. **Re-measure the floors:** `python -m evals.retrieval_port --write` writes the chosen floors to `prototype/api/retrieval_floors.json`. It refuses to write when the chosen floors leak on any off-topic row.
4. **Compare the LLM re-rank:** `python -m evals.retrieval_port --rerank`. It makes about 150 model calls, so check the key's spend first.
5. **Run it as a suite:** `retrieval_port` in `evals/suites.py`, through `python -m evals --suite retrieval_port`. It reports SKIP when there's no database or no vectors.

### Original 50 KB queries

Run `python -m evals.retrieval_port.legacy` for coverage by source line in `evals/kb/gold/queries.jsonl`. It reads the checked references and the seed files. `--replay` also scores rows with complete checked note and skill targets on a seeded database, using I-405's skill and item recall@5. `LLM_FAKE=1` makes that replay word-only. The report gives the scored denominator alongside the coverage of all 50 rows.

### Langfuse

Langfuse is optional. It's the team's dashboard for eval runs (`evals/langfuse/README.md`). If the three Langfuse keys are in `.env.local`, each `python -m evals.retrieval_port` run becomes one trace:
- one `retriever` observation per row, holding the query, the graph, the top 3 ids and the expected ids;
- each row scored `hit_at_3` and `in_pool`, or `leak` for an off-topic row;
- the run scored `hits_at_3`, `leaks` and `pass`.

That lets you compare two runs row by row, for example before and after a ranking change. Without keys nothing is sent and the eval runs the same. The rows are questions written for the eval and hold no student data, so they are fine to send to our own server.

## Bars

Measured 2026-11-30 at the shipped floors (note 0.43, link 0.59) on all four files: 86 on-topic, 60 off-topic. The rule is met twice, raise once (`evals/README.md`).

| Check | Bar | Last measured |
| --- | --- | --- |
| Right item in the top 3 | ≥ 72 of 86 | 69 (common 12/12, cs 21/22, me 13/16, econ 7/10, design 9/13, founder 7/13) |
| Right item in kb's first 15 | ≥ 80 of 86 | 80 |
| Off-topic rows answered | 0 of 60 | 1: `o45` |
| Right page cited (not a bar yet) | | 41 of 53 |
| `multi` rows with both notes in the top 3 (not a bar yet) | | 1 of 4 |

The acceptance bars for hits and leaks come from T120 (`docs/backend/PLAN.md`, B-2b.2 and B-2b.5). The last measurement's leak was `o45`, a live-price query that returned blockchain course notes.

## Before a number counts

Every on-topic row is still `"review": "draft"`. A teammate reads each row with its note or link (start with `GOLD_NOTES.md`, "Rows to double-check"), then sets `"review": "checked", "reviewed_by": "<handle>"`. Once checked rows exist, the report also scores them on their own (`checked_only`). Re-measure the floors with `--write` only after the review.

## What the misses say

At the shipped floors, 17 rows miss:
- **Links:** most misses are links in founder and design. Off-topic link cosines reach 0.58, the same range as good links, so lowering the link floor brings back the cricket leak (`o01`). This needs the link work planned in Part 2 of the recall plan, not a new floor.
- **Econ:** 7 of 10, the weakest graph with notes.
