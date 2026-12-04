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

## External material (PS §6 and T210)

```bash
LLM_FAKE=1 python -m evals.readiness --release <bank-ref> --base <graph-ref> \
    --first-zip /path/to/data.zip --first-zip-hashes /path/to/zip_sha.csv \
    --external-v2-zip "/path/to/More Data V2(External).zip" \
    --internal-zip "/path/to/More Data(Internal).zip" \
    --out readiness.json --md readiness.md --external-out external-coverage.json
```

Use the standalone `external-coverage.json` as the completeness receipt in
the PS §6 submission data list. It includes archive inventory digests, graph
and bank commits, licence splits and the archive-to-served counts. Each archive
row counts physical payload paths, including copies at different paths. The
original ZIP is scoped to its external folder, with a PDF-only funnel also
available in the receipt. The two newer ZIPs use their manifests to select
payload paths and the internal ZIP is reported separately. An all-graph row
counts a path once even if several graphs hold it. Graph rows use the same
full archive denominator.

Archive members join by SHA-256. When the graph source declares an archive
and member path, those must also agree. The optional T211 digest export uses
`archive,archive_path,sha256` and takes precedence over the manifest digest.
Conflicts with the manifest are counted in `manifest_hash_disagreements` and
the archive licence split. A source needs its own recorded `licence_id`. The
gate writes the receipts before exiting 1 if any held graph source lacks one,
including held sources that have no archive match.

For after measurements, supply `--indexed-passages` from the loaded T212 text
index and `--served-passages` from product response captures, both directories
of passage JSONL. An external chunk must have text and match the source's
graph and ID. Staged chunks and title/summary records are insufficient
evidence of retrieval or delivery. When either export is omitted, the
corresponding count is zero observed and its input flag records the omission.

Teaching-source shares use eligible release question IDs grouped by graph and
bank item source. `--teaching-ref` selects the T216
`kg/<graph>/teaching_sources.jsonl` exports and defaults to the graph ref.
Missing exports yield unknown shares. Provenance counts can overlap, and
origin candidates do not count as teaching links.
