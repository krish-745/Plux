# PFA study

This is the self-contained PFA implementation and evaluation. It supports pooled PFA, shrinkage-regularized per-skill intercept and count slopes, pooled fallback for unseen skills, a directly fitted guessing floor, and predictor updates after (not before) each response.

[See results](RESULTS.md). `results_pfa.json` holds FORGET-SE and three synthetic seeds; `results_assist_pfa.json` holds the ASSISTments composite-score sample. The JSON outputs contain sample counts, coefficients, optimizer diagnostics, calibration bins, per-answer-count metrics and paired learner-bootstrap intervals. Real-data source semantics and synthetic fidelity limitations are stated in the report.

From the repository root:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.knowledge_tracing_study.pfa_study.benchmark --forget-se ~/Downloads/forget_se.csv --output experiments/knowledge_tracing_study/pfa_study/results_pfa.json
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.knowledge_tracing_study.pfa_study.assist_benchmark --archive "$HOME/Downloads/archive (1).zip" --output experiments/knowledge_tracing_study/pfa_study/results_assist_pfa.json
python -m experiments.knowledge_tracing_study.pfa_study.report
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest experiments/knowledge_tracing_study/pfa_study -q
```

The university-course tables lack a verified chronological, binary response sequence, and are not used to fabricate a PFA benchmark. Results are exploratory and are not proof of actual learning or a real-student routing improvement.
