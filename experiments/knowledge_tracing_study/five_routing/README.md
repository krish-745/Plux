# Five-arm practice-routing study

[Results](RESULTS.md) compare prototype-style IRT, PFA, LKT, PFA → IRT and LKT → IRT. `results.json` contains the fixed real-log comparison and development-selected synthetic policy; `results_handoff_sensitivity.json` contains a separate simulation using the real-development handoff thresholds. Both JSON receipts retain per-world results and simulated item choices.

The real replay scores all predictors on the same observed questions; it does not evaluate the consequences of changing the question. The simulation isolates practice routing with an equal action count and has no proof or FSRS events. It uses unvalidated worlds, illustrative item parameters and no real elapsed-time budgets. The IRT arm reproduces the prototype-style belief update, not the entire existing question-selection engine.

From the repository root:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.knowledge_tracing_study.five_routing.benchmark --forget-se ~/Downloads/forget_se.csv --output experiments/knowledge_tracing_study/five_routing/results.json
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.knowledge_tracing_study.five_routing.sensitivity --main-results experiments/knowledge_tracing_study/five_routing/results.json --output experiments/knowledge_tracing_study/five_routing/results_handoff_sensitivity.json
python -m experiments.knowledge_tracing_study.five_routing.report
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest experiments/knowledge_tracing_study/five_routing -q
```
