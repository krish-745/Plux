# Judge calibration

```sh
python -m evals.judge template labels.csv
python -m evals.judge kappa labels.csv
python -m evals.judge status labels.csv
```

The template has 50 blank slots. Omit the output path to print it. Use one row
per reply with a unique, non-empty opaque `reply_id`, the registered `call_type`,
and a role such as `reviewer` for `labeller_role`. Use string labels from the
same category set for human and model labels; disjoint or out-of-vocabulary
model labels keep the gate unavailable. For JSONL, write one
[label object](labels.schema.json) per line. The `model_label` may be omitted
or `null` and added later.

The gate pools all rows in a file across call types. Run calibration separately
per `call_type` (one file per call type) so agreement is verified for each judge
independently.

`kappa` prints a number or JSON `null` when there are no complete pairs or when
expected agreement is 1 (all pairs share one identical label, so kappa is
undefined). `status` prints a JSON object with `available`, `kappa`, `n`, and
`reason`. `n` counts rows with a human label. Kappa uses rows with both labels.
The gate requires at least 50 complete pairs and kappa of at least 0.6;
undefined kappa keeps the gate unavailable.
