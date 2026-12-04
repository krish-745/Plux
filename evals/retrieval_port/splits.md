Dev: `kb/src/kb/eval/retrieval_gold_extra.jsonl` + `evals/retrieval_port/offtopic.jsonl`.
Test: `evals/retrieval_port/gold_v2.jsonl` + `evals/retrieval_port/offtopic_v2.jsonl`.
Dev is the floor-tuning split, so `--write` is restricted to it.
Test is held out to report generalisation without re-choosing floors.
The runner reports all rows and reviewed-only rows for each split.
