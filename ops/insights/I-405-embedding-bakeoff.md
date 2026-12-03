---
id: I-405
type: insight
date: 2026-11-19
stream: 4
owner: tech-1
feeds: [2, 5, 6]
links: [T030, D020, D002]
---
# Embedding bake-off: text-embedding-3-large at 256 dimensions, RRF k = 30

**Outcome (2026-11-19, tech-1).** Hybrid search (word match plus vectors, fused by RRF) beats word match alone by 4 skills and 10 notes out of 42 questions (at 256, k = 30). Cutting `text-embedding-3-large` from 3072 to 256 numbers loses nothing on this set, so the app uses 256. Its vectors ship in `kg/seed/vectors.openrouter_openai_text-embedding-3-large@256.gz` (14 MB), so a judge running that model embeds nothing at start.

**Set by it** (on `wbs/2.5-prototype-1-1`):
- `EMBEDDING_MODEL=openrouter/openai/text-embedding-3-large`, `EMBEDDING_DIMENSIONS=256` in `prototype/.env.example` and `prototype/README.md`;
- `RRF_K = 30` and `KEEP_SKILLS = 10` in `kb/src/kb/retrieve.py`.

## Scores (k = 30)

| Setting | Skill recall@5 | Skill MRR | Note recall@5 | Note MRR | Page hit |
| --- | --- | --- | --- | --- | --- |
| Word match only | 83.3 | 0.738 | 64.3 | 0.448 | 17 of 23 |
| large @ 3072 | 92.9 | 0.812 | 85.7 | 0.624 | 21 of 31 |
| large @ 1536 | 90.5 | 0.819 | 85.7 | 0.621 | 21 of 31 |
| large @ 1024 | 90.5 | 0.805 | 83.3 | 0.603 | 21 of 30 |
| large @ 512 | 90.5 | 0.819 | 81.0 | 0.599 | 21 of 30 |
| **large @ 256** | **92.9** | **0.800** | **88.1** | **0.602** | **21 of 31** |
| small @ 1536 | 90.5 | 0.802 | 78.6 | 0.649 | 20 of 29 |
| large @ 3072, skill rows without the L2 name | 92.9 | 0.785 | 88.1 | 0.625 | 21 of 31 |

- One question is 2.4 points. Every vector setting sits within one question of the others on skills, so the pick rests on notes and size.
- **Size.** The rule was the smallest size within about 2 points of 3072. 256 matches or beats 3072 at k = 30 and 60 (at k = 10 it finds 2 fewer notes), and stores 12 times less.
- **RRF k.** k = 10, 30 and 60 were scored. At 256, k = 30 found 2 more right notes than k = 60 and never fewer; at the other sizes it tied or won by one.
- **Skills kept.** Recall of the right skill reaches 95.2% at 6 kept and 97.6% at 18. `KEEP_SKILLS` stays 10: the note scores above were measured at 10.
- **The L2 name on skill rows** (D020) raises skill MRR from 0.785 to 0.812 at 3072 and changes nothing else, so it stays.
- **Page hit** counts notes found whose cited page is the gold page. More notes are found with vectors, so the share falls while the count rises (17 to 21).

## How measured

`PYTHONPATH=kb/src uv run --project kb python -m kb.eval.embed_bakeoff` on the seed at `wbs/2.5-prototype-1-1` with 4.1 at cb07478 (all six graphs, 25,129 searchable rows). The corpus was embedded once at 3072 and cut to each size by keeping the first N numbers and re-normalising, which is what the API's `dimensions` parameter returns. Results: `work/bakeoff/results.json` (gitignored).

- **Cost:** about $0.50, of which $0.43 for -large at 3072 (3.3M tokens).
- **Gold: 42 rows, and the weak point.** 4 rows are tech-3's (`evals/kb/gold/queries.jsonl`, `topic` and `multi_page` rows whose page holds a note, the rule in `evals/sources/fts_settle.py`); 16 of tech-3's rows name a page no note covers. 38 rows are Claude drafts in `kb/src/kb/eval/retrieval_gold_extra.jsonl` (14 cs, 8 me, 6 common, 5 founder, 5 design), marked `review: draft`. They need a human review, and a third written by someone other than the graph's builder, before these numbers are more than a direction.

**Open.**
- Review the 38 draft rows, then rerun (the vectors are cached; a rerun costs nothing).
- Rerun when the gold set grows past 50; with 42 rows a one-question swing decides between sizes.

## Rerun at 768 (2026-11-30, tech-1)

The endterm guidelines fix 768 dimensions (T034 A.1), so the sweep was rerun at 768 from the same cached vectors (no API calls): -large cut from 3072, -small from 1536.

| Setting (RRF k = 30) | Skill r@5 | Skill MRR | Note r@5 | Note MRR | Page hit |
| --- | --- | --- | --- | --- | --- |
| large @ 3072 | 92.9 | 0.812 | 85.7 | 0.624 | 21 of 31 |
| **large @ 768** | **90.5** | **0.807** | **85.7** | **0.590** | **21 of 31** |
| large @ 256 | 92.9 | 0.800 | 88.1 | 0.602 | 21 of 31 |
| small @ 768 | 88.1 | 0.788 | 81.0 | 0.637 | 20 of 29 |

- **Chosen: large @ 768.** It is one question behind 3072 on skills and level on notes. Small stays weaker.
- RRF k = 30 still holds at 768: k = 10 and 60 each find one fewer right note.
- **Shipped** on `wbs/4.1-knowledge-graphs` (197f18a7) as plain JSON, `seed_data/vectors/text-embedding-3-large@768/` (25,147 rows). Rows are keyed by model name without the provider route, so `openai/` and `openrouter/openai/` both load it. Rows added since the sweep were embedded at 768 through LiteLLM.
- The open items above still apply: the 38 draft gold rows need a review before these numbers are more than a direction.
