# B-1.10 packet | Learning loop

Ref `origin/codex/prd-v2-learning-loop`, tip `1d3e1a6f6973fd7585f2dc210e58dbb4ef986caa`. Base `a25d2c3f`. 41 commits outside base, 0 patch equivalents.

## What is in it

73 added files under `evals/learning_loop/` and `evals/tests/`. They exercise route coverage, continuation, proof, review timing, ranking and prerequisites. The branch also carries synthetic candidate policies, bank comparison tools, question generators and staged draft fixtures. Its diff adds no shipped bank or runtime files.

## What is on the base

The branch forks from eval-stack `5df5de7a`, which Merge-1 already integrated. The base carries the Adobe, proof and data-quality evals, synthetic cohorts, and the current transcript path under `app/planner/`. The added learning-loop directory is absent from the base. Its proof module still imports frozen `prototype.api` types.

## What to keep

Propose a selective eval port of `run.py`, `cohort.py`, `route_matrix.py`, `proof.py`, `continuation.py`, `coverage.py`, `reviews.py`, `ranking.py`, `prerequisite_sequence.py` and focused tests after checking overlap with current suites. Wire it through the current planner and service. Keep any candidate-bank comparison in a disposable eval database. The batch of about 500 question drafts stays out of the bank until people review them (T190). The product lead owns the draft census and review process. Tech-1 signs the candidate release.

## Risk and decision

Synthetic runs can show that flows are reachable. Real student evidence is needed to establish learning. The branch README reports 494 drafts in the scale wave and 688 staged across waves, with duplicate pilot stems. T190 needs a distinct-item census, code verdicts and human verdicts. Ask the tech lead to record the eval-only decision in DECISIONS §6 after the B-1.7 dependency. Merge-7 already governs the drafts.

Evidence: `evals/learning_loop/README.md`, `proof.py:14`, base `app/planner/tests/test_transcript_rules.py`, PLAN B-1.10, T190, PRD v2 04f and 06.
