# T010 results, 2 Dec 2026

The raw outputs of the four runs, copied from `evals/out/` (which git ignores) so the reports can be checked.
All on `openrouter/openai/gpt-5.6-terra`, synthetic students only.

| File | Experiment | Report |
| --- | --- | --- |
| `t010_p1.json` | P1, context per call | `ops/insights/I-602-p1-context-per-call.md` |
| `t010_p2.json` | P2, facts from conversation | `ops/insights/I-601-p2-facts-from-conversation.md` |
| `t010_p3.json` | P3, "why" explanations | `ops/insights/I-603-p3-why-explanations.md` |
| `t010_m1.json` | M1, open-answer grading | `ops/insights/I-604-m1-open-answer-grading.md` |

A5 (teaching approach) was not run: `ops/insights/I-605-a5-teaching-approach-not-run.md`.
Re-run any of them with `python -m evals.t010.<p1_context|p2_facts|p3_why|m1_grading>` (needs a model key).
