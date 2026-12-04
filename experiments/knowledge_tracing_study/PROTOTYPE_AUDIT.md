# Prototype 2 source audit

This is a source inspection of the checked-out prototype, not verification of deployed services or job execution.

* `config.py` defines an authored difficulty mapping `b = (difficulty - 5.5) / 1.5`. `store.seed_items` persists a question's initial difficulty at first sight; existing seeds are retained.
* `calibrate.py` implements a batch job that consumes rows after the last recorded log ID. It estimates question difficulty with a weighted 3PL likelihood using pre-answer ability and uncertainty, Gaussian prior, Newton updates and a maximum shift. It shifts the complete bank to anchor the mean against the seeds, writes a versioned snapshot and records the last consumed log ID. `a` and `c` are observation inputs, not refit by this job. The script describes a nightly job; its presence alone does not prove that a deployment schedules or runs it.
* `diagnostic.py` selects goal-weighted uncertain skills and eligible quick questions; within a skill it uses 3PL Fisher information at the current ability with deterministic ties. `belief.py` implements the online IRT update. `evidence.py` uses configured hints, time and retries to determine weights; it distinguishes assisted evidence when `attempt_evidence` is enabled. Exact event and attempt semantics must be retained when comparing alternatives.
* `mastery.py` uses cautious mastery, distinct passed question count and the latest miss flag. The default config sets the threshold to 0.81 and the count to three. Due review failures can move a proven skill back to practising. This is the prototype rule and is not evidence that an independent sealed proof gate is deployed.
* `memory.py` implements FSRS-6 state and daily review handling; `tuner.py` fits parameters behind an adoption guard. Presence of these files does not establish which scheduler a running deployment uses.

Raw database job logs, active configuration snapshots, bank coverage and actual deployment are not available in this source audit. See the source and tests for the complete contracts.

The checked-out historical 14-model diagnostic, six-arm full-loop, four-engine head-to-head and staged calibration/handoff scripts were rerun on their entire frozen 384-case held-out release. Their JSON outputs in this folder exactly matched the corresponding saved files in `experiments/unified_loop/`. This reproduces those historical simulator calculations, not real-world learning claims or current deployment.
