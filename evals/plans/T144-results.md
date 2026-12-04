# T144 development comparison: provisional results (3 Dec)

PROVISIONAL. The tool reports every candidate as INCOMPLETE and exits 2, as the pre-registration (`T144-prereg.md`) requires, for two reasons:

- The runtime was a dirty overlay of `52b695ce`, so `runtime_dirty` is true.
- 6 of the 792 replays are blocked. All six are profile C028 (both simulators, all three seeds), with "T144 replay has no saved plan".

There were no rejected plans and no plan-verifier findings. Expected and submitted pool items match (261,852), and 138 replays have an empty matched pool. The numbers below are the tool's own pooled counts. Intervals are the pre-registered student bootstrap (2,000 draws, seed 144).

## Pooled (sim1 + sim1b, seeds 0 to 2, 8 weeks, bank v37)

| Arm | False Proven | 95% CI | Genuine retention | 95% CI | Proofs (genuine) | Abstention |
| --- | --- | --- | --- | --- | --- | --- |
| `d019` (reference) | 337/560 = 60.2% | 53.2 to 68.9 | 223/223 = 100% | 100 to 100 | 560 (223) | 98.3% |
| `confident_elo` | 99/250 = 39.6% | 31.3 to 49.4 | 115/223 = 51.6% | 40.1 to 60.8 | 250 (151) | 99.2% |
| `half_repeat_weight` | 71/164 = 43.3% | 29.6 to 59.9 | 83/223 = 37.2% | 23.3 to 50.4 | 164 (93) | 99.5% |
| `three_distinct` | 331/554 = 59.7% | 52.8 to 68.4 | 223/223 = 100% | 100 to 100 | 554 (223) | 98.3% |
| `spaced_distinct` | 361/546 = 66.1% | 59.0 to 74.1 | 184/223 = 82.5% | 72.7 to 91.0 | 546 (185) | 98.3% |

Per simulator, false Proven / retention:

- sim1: confident 88/215, 94/168; d019 275/443, 168/168; half 60/134, 65/168; three 270/438, 168/168; spaced 296/433, 136/168.
- sim1b: confident 11/35, 21/55; d019 62/117, 55/55; half 11/30, 18/55; three 61/116, 55/55; spaced 65/113, 48/55.

## Provisional verdicts

- **M-27 (false Proven at most 5%): every arm fails, the reference too.** The lowest interval upper bound is 29.6% (`half_repeat_weight`).
- **FP-8 (`confident_elo` at most 1%): fails.** The rate is 39.6% pooled, 40.9% on sim1 and 31.4% on sim1b. Under Amendment 1, this triggers the Proof-3 fallback to `d017`.
- **Retention floor (90%, not yet ratified):** only `three_distinct` passes (100%). It also leaves false Proven unchanged against `d019`.
- No candidate is eligible, and nothing goes to the sealed held-out split.

## Before anyone acts on this

- These are rates on first proofs only, and about 98% of attempted topics never reach one in 8 weeks, so the denominators are small.
- Every arm, the reference included, sits around 40 to 66% false Proven against simulated mastery below 0.80. The tech lead should check whether the simulator's mastery scale and the 0.80 line match what Proven is meant to promise before treating this as an engine defect. The pre-registration fixes the line, so this run does not move it.
- `d017`, the live rule, is not an arm here, so the fallback has no false-Proven number from this grid.
- To lift PROVISIONAL, rerun on a clean runtime and fix C028's missing plan.
