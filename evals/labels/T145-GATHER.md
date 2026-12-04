# T145 gather readiness

`python -m evals.labels.gather --dry-run` prints the counts, call budget and
configuration without starting the app or writing output. The system uses
`LLM_MODEL` and the app's `LLM_REASONING_EFFORT` and `LLM_EFFORT_BY_CALL`
settings. Set `JUDGE_MODEL` and `JUDGE_EFFORT` independently. Sharing the
same effective model and effort on a compared call type blocks gathering.

All six T090 types are waiting. T090's `evals/judge/gate.py` consumes completed
labels for calibration. Its `evals/compare/run.py` accepts an optional offline
scoring callback. The T109 port adds a PRD type map and still needs a callable
model judge, its rubric and its label vocabulary. The base's model door needs
a registered judge call type before an approved live run. E8 stays code-scored.

The E6 and pinned T197 side-question fixture pools leave two unique prompts
after excluding batch0. Each eligible type needs 50 additional tune prompts and
10 disjoint held-out prompts. The side question product reply uses
`prototype/api/professor.py` and its model-door call. Gathering needs an
approved synthetic context inventory for that reply path.

While the plan is waiting, an invocation without `--dry-run` exits 2 with a
private, zero-call `receipt.json` in the external output directory. The run
does not issue provider requests or create packs, ratings or judge verdicts.
Use a fresh output directory for a subsequent attempt.
