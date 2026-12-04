# PPR spike: provisional result

The existing frontier fuse wins this limited comparison: skill MRR **0.8904** versus **0.8895** for personalised PageRank (PPR), and skill recall@5 **100.0%** versus **94.7%**. Word-only retrieval without a frontier scored 0.7380 MRR and 84.2% recall@5. Retain the frontier fuse pending a representative evaluation.

## Measurement

- The 38 draft rows in `kb/src/kb/eval/retrieval_gold_extra.jsonl`, against a freshly loaded seed in a private scratch database. A topic or course hit counts if it contains a gold skill, as in the retrieval bake-off.
- Both rerankers received the first visible gold skill as their single frontier seed. This is an oracle simulation: it leaks the answer and can favour either method differently from a real student frontier.
- Both methods fused the same word list with their respective frontier lists using RRF k=30; query and corpus vectors were not used. The baseline used the word list alone. The frontier list used `ground.neighbourhood`.
- PPR used the skill graph's bidirectional `requires` edges and topic-sibling links, restart probability 0.15 and 20 iterations. Dangling mass returned to the seed. The top 50 skills formed the third list. Python computation averaged 23.28 ms and took at most 107.16 ms per query on this run; this includes neither database retrieval nor graph construction.

## Limits

The four other rows of the original 42-query evaluation were unavailable because `evals/kb/gold/queries.jsonl` is absent. The 38 rows are unreviewed drafts, and no independently simulated student frontiers or query embeddings were available. Passage recall and the 768-dimensional hybrid comparison were not measured. These numbers do not establish the PRD's retrieval bars or a production winner; rerun on the complete reviewed set with realistic frontier profiles and the same 768-dimensional vectors before choosing PPR.
