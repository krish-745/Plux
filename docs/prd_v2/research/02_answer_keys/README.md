# Answer-key check, 2026-11-19

The evidence behind section 5.4 of `../02_knowledge_graph.md`.

| File | What it holds |
| --- | --- |
| `sample.jsonl` | The 715 sampled question ids, with department, type, source and format. Seed 20261119, drawn from `kg_answers` in the `common` and `cs` seeds on `wbs/4.1-knowledge-graphs` at `cb07478` |
| `strata.json` | For each department, type and source group: questions in the bank, questions sampled |
| `PROTOCOL.md` | The first pass (Haiku): solve blind, then compare, one of six verdicts |
| `results/bNN.jsonl` | First-pass verdicts, 29 batches |
| `ADJ_PROTOCOL.md`, `selection.json` | The second pass (Sonnet): all 75 flagged items, plus 100 random items the first pass called correct |
| `senior/aN.jsonl` | Second-pass verdicts. These are final |
| `score.py`, `score_out.txt` | How the weighted rates and 95% Wilson intervals were computed, and its output |

Question text, keys and solutions are **not** in this folder, because `kg/SCHEMA.md` keeps exam and notes text out of git until the team decides otherwise. To re-run `score.py`, rebuild the batch files (`batches/bNN.jsonl`, with each item's `id`, `dept`, `type` and `source`) from the seeds, using `sample.jsonl`.

Both passes were done by models. No person has checked these verdicts.
