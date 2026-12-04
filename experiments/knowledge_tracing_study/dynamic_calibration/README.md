# Independent simulator with accumulating item calibration

[Results](RESULTS.md) compare LKT, IRT, a development-selected LKT/IRT handoff and a separate non-null handoff sensitivity. `environment.py` is the algorithm-independent student generator. `calibration.py` produces versioned item estimates only from separately generated background learners; test learners never contribute to calibration.

The [machine-readable data and results](results.json) contain synthetic background responses, item snapshots, held-out fixed-log predictions, closed-loop practice events and fresh assessment outcomes. It contains no raw real-student events; the only real-data parameter is a training-split aggregate success rate. The real source has uncertain score and chronology semantics. The synthetic worlds have not been validated for real learning or counterfactual behavior.

From the repository root:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.knowledge_tracing_study.dynamic_calibration.study --forget-se ~/Downloads/forget_se.csv --output experiments/knowledge_tracing_study/dynamic_calibration/results.json
python -m experiments.knowledge_tracing_study.dynamic_calibration.report
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest experiments/knowledge_tracing_study/dynamic_calibration -q
```
