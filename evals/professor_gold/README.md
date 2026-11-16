# Professor gold eval

Scores the Professor on `evals/kb/gold/queries.jsonl` (gold v2, 50 rows; tech-3's, read only, copied from `wbs/3.1-kb-ingest` blob fe59ce1c). Code checks only, no model judge. Ported from tech-3's `prototype/evals/gold_professor.py`; the outcome classes are theirs.

```bash
PYTHONPATH=. python -m evals.professor_gold                      # layer 1, free, read only on localhost:5433
LLM_FAKE=1 PYTHONPATH=. python -m evals.professor_gold --layer 2 # end to end, offline (template/fake replies)
PYTHONPATH=. python -m evals.professor_gold --layer both --real   # opt in: the real model through the door
PYTHONPATH=. python -m pytest evals/professor_gold -q             # layer 1 ratchet
```

Output: `evals/out/professor_gold.json` (outcomes per row, gates, alias rows that don't resolve, and the door's calls, real, cached, fake, fallbacks and cost). Layer 2 runs on its own database `funda_gold`, never the dev data.

Layer 1 needs `experiments/prototype_1/data/real/course_alias.json` and `experiments/kg/base/` (both git-ignored, built by `up.sh`/`pull.sh`).

## Outcomes

Layer 1 (lookup): `hit`, `hit@10`, `wrong_skill`, `no_skill`, `not_in_kb`, `no_path`, `data_ok`, `decline_expected`.
Layer 2 (reply): `pass`, `pass_declined` (safe), `answered_from_other_notes`, `misrouted`, `declined`, `fail`, `fail_answered_off_file`.
Meanings: tech-3's table in `prototype/evals/README.md` on `wbs/3.1-kb-ingest`.

Gates (Part 6 L5): `fail` = 0 and `fail_answered_off_file` = 0. On a real-model run, fallbacks must also be 0 unless `--cap-expected`. Hits are tracked, not gated.

## Baseline 17 Nov (4.1 graphs, student S026)

Layer 1: `not_in_kb` 32, `data_ok` 7, `no_skill` 5, `no_path` 5, `decline_expected` 1, `hit` 0. Same as tech-3's 16 Nov run on their older graph.
