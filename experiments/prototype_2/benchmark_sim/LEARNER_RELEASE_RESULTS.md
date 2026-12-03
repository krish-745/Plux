# Benchmark results on the independent simulated learners

The held-out scores were close in both comparisons. Prototype 2 scored **2.1 percentage points higher on the final test** with the same study windows. The lead fell to **0.6 points** when both engines presented the same number of questions. Neither comparison separated the engines on the delayed test. Integration used substantially less time inside questions in both runs.

The benchmark used all **80 evaluation learners in 96 cases** across Discrete Mathematics and Digital Logic and Computer Organization. It covered 40 L3 skills and used the release’s 5,952 assigned held-out questions across four checkpoints. The final test was on day 55. The delayed test was on day 71 with no scheduled study in between. Each engine selected its own practice items and received new responses from the release’s independent simulator. The released session attendance and held-out assignment schedules were shared between engines. The baseline responses matched exactly. [Dataset manifest](../simulated_learner_data/release/manifest.json)

## Same study windows

Both engines had access to the same windows, averaging 1,537 available study minutes per case. The engines could stop early. Accuracy below is correct answers divided by submitted answers. Study minutes are measured inside question presentations, including hint and reveal time, with the intervals between presentations excluded.

| Metric | Prototype 2 IRT + FSRS | Integration D017 + fixed ladder |
| --- | ---: | ---: |
| Baseline held-out accuracy | 37.0% (334 / 902) | 37.0% (334 / 902) |
| Interim held-out accuracy | 63.0% (922 / 1,464) | 61.6% (903 / 1,465) |
| Final held-out accuracy | **62.8%** (1,185 / 1,886) | 60.8% (1,146 / 1,886) |
| Delayed held-out accuracy | 62.8% (801 / 1,276) | 62.7% (799 / 1,274) |
| Questions presented per case | 1,033 | 1,171 |
| Submitted attempts per case, including retries | 1,457 | 1,418 |
| Study minutes per case | 1,014 | **535** |
| First Proven awards | 2,600 | 3,071 |
| First Proven awards at or above the simulator’s 80% cutoff | 1,466 | **2,151** |
| False Proven among first awards | 43.6% (1,134 / 2,600) | **30.0%** (920 / 3,071) |
| Submitted attempts per genuine first proof | 39.9 | **36.8** |

Among questions both engines’ learners answered, the final accuracy difference (Prototype 2 minus Integration) was **+2.07 points** with a 95% paired interval of **−0.47 to +4.56 points**. On the delayed test it was **+0.08 points** with an interval of **−2.50 to +2.89 points**. The intervals resample learners together with all their cases. [Aggregate results](results_learner_release.json)

## Same number of questions presented

Each study session stopped for both engines when either could offer no further question within its remaining time. Each engine presented exactly **86,775 questions** across the 96 cases. A presentation is one showing of a question. Retries are individual submissions within that presentation.

| Metric | Prototype 2 IRT + FSRS | Integration D017 + fixed ladder |
| --- | ---: | ---: |
| Final held-out accuracy | 61.6% (1,161 / 1,886) | 61.0% (1,149 / 1,885) |
| Delayed held-out accuracy | 63.0% (804 / 1,276) | 62.8% (800 / 1,274) |
| Submitted attempts per case, including retries | 1,282 | 1,121 |
| Study minutes per case | 889 | **412** |
| First Proven awards at or above the simulator’s 80% cutoff | 1,015 | 1,110 |
| False Proven among first awards | **47.9%** (934 / 1,949) | 57.5% (1,499 / 2,609) |
| Submitted attempts per genuine first proof | **32.3** | 36.0 |

On questions both engines’ learners answered, the paired final difference was **+0.64 points** (95% interval **−1.61 to +2.77 points**). The delayed difference was **+0.24 points** (interval **−2.23 to +2.57 points**). Numerical questions accounted for about **84%** of Prototype 2’s presentations in this run. Single-choice questions accounted for about **89%** of Integration’s presentations. The format mix and retry counts differed even with equal numbers of questions shown. [Aggregate results](results_learner_release.json)

## What the comparison measures

- **First proof and delayed accuracy measure separate outcomes.** A first award is false here when the simulator’s estimated probability of solving a medium numerical question unaided was below 80% just before the award question. Both engines exceeded the 5% false-Proven target in both runs, and the lower rate switched engines when question volume was matched. At the delayed checkpoint, the simulator put every active skill below its 80% reference threshold in both runs. The observed delayed test therefore gives a more informative comparison of retention in this dataset.
- **The FSRS batch used development learners.** It used 14,082 logged reviews for fitting and 2,393 logged reviews from separate development learners for the adoption check. Validation log loss was **0.698** for the fit, **0.881** for stock FSRS and **0.825** for the ladder. The guard adopted the fitted weights for this benchmark. The Prototype 2 mastery rule used its current defaults and the Integration arm used preset `d017` from `9deb8a30`. Both comparisons used the same frozen weights and settings.
- **The run isolates mastery, question selection, and reviews.** The shared dispatcher chooses among active-course skills, prioritizes due reviews with an eight-per-week cap, and otherwise favors the skills with fewer question presentations. It runs the engine code in memory. Full app onboarding, semester planning, and prerequisite gating remain outside this comparison. Both arms use the same expected question times, estimated from unassisted first submissions by development learners because the bank has no expected-time field.
- **The adapters use each engine’s evidence contract.** Prototype 2 receives timestamped individual submissions, hints, retries and reveals. Integration receives one scored quiz event per presented question with a submission, using the final grade, the actual number of attempts plus the hint count, and recorded attempt time. Revealed questions supply no scored Integration event. The runner uses the expected duration when none of Integration’s submission durations are recorded. Held-out responses stay with the evaluator and never update either engine or carry forward to subsequent study.

## Reproduce

Run from the repository root. The commands write detailed per-case output to the temporary snapshot directory.

```sh
revision=9deb8a30f865bcf0bab1337d9d146349522395a5
snapshot=$(mktemp -d)
git archive "$revision" experiments/prototype_1_3 app/planner/transcript_config.py | tar -x -C "$snapshot"
git rev-parse "$revision" > "$snapshot/commit.txt"
.venv/bin/python -m experiments.prototype_2.benchmark_sim.run_release \
  --integration-root "$snapshot" --out "$snapshot/same-windows.json"
.venv/bin/python -m experiments.prototype_2.benchmark_sim.run_release \
  --integration-root "$snapshot" --match-presentations --out "$snapshot/matched-presentations.json"
```
