# T144 proof-quality pre-registration

Registered 2026-12-02 against `a25d2c3f53f5b73e2b8be684c9fd482cf0d7a693` before running the new comparison or fault controls. This is a simulated development experiment. D019 is the experiment reference and sole plan issuer. D017 remains the live rule under F4 and Merge-3. Rule changes require a dated §6 decision.

## Fixed replay and arms

Use eight weeks, seeds 0, 1 and 2, both sim1 and sim1b, and all 132 visible development profiles (792 paired student/seed/simulator replays). Freeze each profile's proof pool to the gradable items in the D019-issued plan at the start of each replay week, in original order with the existing within-block canonical-question deduplication. Freeze the realized ordered answer and truth trace across all four shadow-scored arms. Replanning is driven by D019 alone. Use one seeded bank snapshot across all arms and identify its revision in the run receipt.

| Arm | Frozen rule | Hypothesis |
| --- | --- | --- |
| `d019` | D019's unmodified first proof on the persisted practice trace | Historical reference for false proofs and genuine retention |
| `half_repeat_weight` | Existing paired pilot. Halve the Elo step on eligible repeats after the first occurrence of the canonical question for that student | Less repeat-driven Elo inflation, with the risk to genuine proofs seen in the pilot |
| `three_distinct` | Shadow proof on a currently eligible, unhinted pass while D019's state qualifies, after at least three distinct canonical questions have such passes on this topic | Repetition on a narrow question pool may inflate confidence even with a two-item minimum |
| `spaced_distinct` | Shadow proof on a currently eligible, unhinted pass while D019's state qualifies, with an earlier such pass on a different canonical question at least two simulated days before | Evidence across time and questions may be more discriminating than success in a single block |
| `fresh_proof_pool` | Select new questions from a separate proof pool | Needs own plan replay. Changing item selection changes both the answers and what the simulator has practiced |

The two new gates change only the offline declaration, using the D019 belief and evidence eligibility, and never modify its next plan or proof state. A deployment that feeds either gate back into planning also needs a separate plan replay. Engine2 grouped units are a different comparison and are excluded from this registration. The replay uses only submitted practice answers. Transcript grades do not contribute to these proof counts.

## Measures and decision

- Score the first proof per attempted topic per arm using simulated mastery immediately after the triggering answer. False Proven is mastery below 0.80. The primary rate is false first proofs divided by all classified first proofs. The upper limit is 5% (M-27), inclusive.
- The co-primary is the fraction of D019's genuine first-proof topics that the candidate also proves genuinely within the same replay. Proposed floor is 90%, inclusive, for the product lead to ratify. Separately report the candidate's genuine proof total and any unclassified proofs.
- Report submitted diagnostic checks through each scored first proof divided by classified proofs. Report attempted topics, attempted topics with eligible evidence, and abstentions (attempted topics without a first proof) with denominators. Report pooled, per-simulator and per-seed counts. Report invalid and blocked runs and final plan verifier findings.
- Compute deterministic percentile 95% bootstrap intervals for false-Proven rate and genuine retention with 2,000 draws (bootstrap RNG seed 144). Resample student IDs with replacement, carrying all observed seeds, simulators and arms together in each draw. Pool numerators and denominators before division. Omit zero-denominator draws and report how many were estimable.
- A candidate is eligible for follow-up only if the complete development grid has usable labels and no blocked, rejected or verifier-failing replays. Each required seed and simulator cell must have attempted topics and defined false-Proven and genuine-retention denominators for all arms. Count the gradable items expected from the frozen pool and the answers persisted from it. A mismatch makes the comparison incomplete. Only matched pools contribute to the abstention rate. A matched empty pool and a missing submission are reported separately.
- Require both point thresholds pooled and under each simulator. Report intervals for uncertainty, including any crossing of a threshold. Rank eligible candidates by lower pooled false-Proven rate, then higher genuine retention, then fewer checks per proof. The reference remains a baseline, even if it misses the bar.
- After reviewing the development bundle and selecting at most one challenger, a person runs verification once at harden time against the sealed split. Refer to it only by `evals/students/HELDOUT.sha256` and record the hash and aggregate gate outcomes. Keep the split sealed in this lane. Do not tune after seeing held-out outcomes.

## Run the development comparison

With the prototype dependencies installed and `DATABASE_URL` pointing to a fresh, disposable PostgreSQL database named `funda_test_<suffix>`, run this from a clean repository checkout. `--bank-revision` asserts the version recorded as loaded in PostgreSQL. Receipts record its measured manifest SHA-256, each visible fixture's SHA-256, the combined roster hash, and the runtime commit and dirty flag. Shards must agree and a dirty runtime gives an incomplete comparison. The command below uses the base's v37.

```sh
LLM_FAKE=1 python -m evals.proof_quality --compare-t144 --bank-revision v37 --comparison-out evals/out/t144-proof-comparison.json
```

For a smoke run add `--students 4 --seeds 1 --weeks 1`. For a sharded run omit `--comparison-out`, give each shard a separate disposable database loaded from the same seed, and save stdout to a distinct JSONL file. Combine the JSONL files without PostgreSQL using `python -m evals.proof_quality --report t144-shard-*.jsonl --comparison-out evals/out/t144-proof-comparison.json`.
The report is written before exit. An incomplete candidate yields exit 2. A comparison with defined decisions yields exit 0. Read the candidate statuses in the report for PASS or FAIL.

## Amendment 1 (3 Dec): `confident_elo` arm, added because of Proof-3, not from any T144 result

Shadow-score the same ordered D019 practice answers with the lab's `confident_elo` transition. Start each topic from its practice-only prior with Elo 0 (probability 0.5). Feed each persisted practice event through the engine's existing evidence normalization and pass its item ID, simulated timestamp, and calibrated difficulty to the transition. The lab rule requires passes on two different items, no outstanding miss, and a lower confidence bound of at least `CONF_BAR`. Use the Proof-3 settings exactly: `CONF_Z = 1.28`, `CONF_BAR = 0.75`, `CONF_PRIOR_VAR = 2.0`, and `CONF_DRIFT_PER_DAY = 0.01`.

Use the original first-proof measures and paired development eligibility rules for this arm. Alongside the inclusive 5% T144 M-27 limit, apply the stricter inclusive 1% FP-8 false-Proven limit pooled and under each simulator. A rate above 1% triggers the Proof-3 fallback to `d017` under FP-8. The original arms retain their registered thresholds. If the lab transition is unavailable, record `NOT_BUILT` for the arm, mark the amended comparison incomplete, and exit 2.

Pass `--trace-dir <directory>` to save a gzip JSONL sidecar for each replay. The shard row binds the filename and SHA-256 of the compressed bytes. Records identify the replay, preserve calibration and the ordered pools and persisted answers, and include simulated mastery immediately after each answer, diagnostic check counts, and the D019 first-proof events. Use a fresh directory for a different run. A blocked replay records that status in the header and preserves any answers already persisted.
