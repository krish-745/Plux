# Feature readiness crosswalk (T191)

From the repository root, use the eval environment (Python 3.12 or newer and PyYAML).

```bash
LLM_FAKE=1 python -m evals.readiness --release ed284d0d --out readiness.json --md readiness.md
```

Use a trusted local release ref. The command selects the highest numbered bank
manifest in that tree and runs that tree's offline bank verification and mock
builder against the archived seed. It checks the bank SHA and reconciles trust
counts per graph, source and format. It reads no database and makes no network
or model calls. `--base` pins the integration snapshot for reproducible
receipts. `--mvp` selects the committed reference stock registry.

- `crosswalk` covers the frozen cards by journey. A card can have several rows
  where several topics resolve. The link uses an exact ID, an engine topic, a
  catalogue slug or a T191 alias, and must intersect the selected goal's
  positive-weight `needs` edges. Alias coverage is a structural check.
- `release_routes` covers every positive-weight bank goal-to-unit edge, which
  preserves usable units even where a judge-facing card has no mapping.
  `goal_unit_supply` counts units with at least three distinct serveable items.
- Per row, question counts are deduplicated by question ID, and grouped by the
  release trust tier and its easy/medium/hard policy. `serveable` additionally
  uses the release's answer, hint and quarantine requirements. The note,
  scene and practice links share the card/unit key. Question sources are
  release provenance hashes or generator receipts. Learning sources are note
  provenance or explicitly linked resource IDs. No question, note, answer,
  or student text is emitted.
- A gap with status `missing` records an absent link or shortfall where the
  supporting input was available. An `unknown` gap records the input or
  receipt search. Each gap has a ticket. A feature asset marked
  `machine-checked` has a replay or structural check at the stated scope.
  Unchecked assets and unmeasured outcomes keep the verdict below complete.

`test_readiness.py` rebuilds the pinned release twice, checks bytes and
feature coverage, and plants a removed note and missing input tables.
