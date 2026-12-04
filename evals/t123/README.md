# T123 release data quality

Run from the repository root with a release ref already available locally.

```sh
LLM_FAKE=1 python -m evals.data_quality --release origin/wbs/4.5-bank-v51 --out-dir evals/t123/v51
```

The command uses the pinned commit's release policy and packaged seed, verifies the bank SHA, and compares with the v38 audit at `3cf6e9c0`. It writes `scorecard.md`, `manifest.jsonld`, and two CSVs. The JSON-LD `dq:scorecard` value contains the measured counts, gate outcomes, receipt paths and hashes, and known issues. The command exits 1 when the report is incomplete. A bad ref, missing input, or mismatched SHA stops measurement. Use an output directory specific to each release commit.

The four PYQ queues count the entire packaged bank with the historical definitions. The exam-year denominator is sourced PYQ rows, the unverified-key denominator is objective PYQs, and the other denominators are all PYQs. The separate outside-quarantine column excludes IDs on the release's quarantine lists. Runtime serving can also apply eligibility rules. DQ-11 passes when the coverage report and its denominators are verified.

## Human review

The product lead coordinates review. In `g_edge_labels.csv`, follow each direct `from_skill` → `to_skill` prerequisite and judge whether the target is needed to learn the source. In `g_tag_labels.csv`, use the pinned question ID to retrieve the item in the approved local bank viewer and judge whether the listed skills and weights fit. The sample has ten single-skill and ten multi-skill items. The CSV contains IDs and weights for local lookup.

Enter `y`, `n`, or `unsure` in `label`. A second reviewer independently fills `label_b` for agreement. Use `note` for concise evidence with personal details omitted. Rerun the same release command in the same output directory to pick up the labels. It preserves the existing sheets and rejects changed sample rows. Keep the two CSVs with their release commit. A gate needs all primary verdicts before it can pass. Agreement between the two reviewers is tracked separately from DQ-08, which requires model vs. human agreement on the DQ-07 sample.
