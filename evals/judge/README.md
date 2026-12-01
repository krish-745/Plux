# Judge calibration

```sh
python -m evals.judge template labels.csv
python -m evals.judge kappa labels.csv
python -m evals.judge status labels.csv
```

The template has 50 blank slots. Omit the output path to print it. Use one row
per reply with an opaque `reply_id`, the registered `call_type`, and a role such
as `reviewer` for `labeller_role`. Use the same category names for human and
model labels. For JSONL, write one [label object](labels.schema.json) per line.
The `model_label` may be added later.

`kappa` prints a number or JSON `null` when there are no complete pairs.
`status` prints a JSON object with `available`, `kappa`, `n`, and `reason`.
`n` counts rows with a human label. Kappa uses rows with both labels. The gate
requires at least 50 complete pairs and kappa of at least 0.6. Identical
constant labels yield kappa of 1.0.
