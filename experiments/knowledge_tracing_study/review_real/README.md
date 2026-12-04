# Real-log FSRS versus fixed ladder

[Results and limitations](RESULTS.md) compare the same observed learner/item returns. This is an observational score-forecast and due-date comparison, not a randomized scheduler evaluation. `results.json` contains the source checksum, counts, calibration coefficients and learner-bootstrap interval.

From the repository root:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.knowledge_tracing_study.review_real.benchmark --archive "$HOME/Downloads/archive (1).zip" --modulus 20 --output experiments/knowledge_tracing_study/review_real/results.json
python -m experiments.knowledge_tracing_study.review_real.report
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest experiments/knowledge_tracing_study/review_real -q
```
