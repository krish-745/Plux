# Minor and rule tables (T033)

The academic rules and minors, as data the planner and the graph can read. The human-readable reference they come from is `docs/rules/BTech_Ordinance.md`. When the two disagree, fix the reference first, then the row.

| File | What |
| --- | --- |
| `minor.jsonl` | One row per minor (14): offering department, excluded programmes, minimum CPI, total credits, course slots (required or choose-k), seats and application window |
| `rule.jsonl` | One row per rule (48): kind, value, unit, who it applies to, clause and page, the quoted text, status |
| `sources.csv` | One row per source: section or pages, retrieval date, SHA-256 and a masked locator |
| `check.py` | The data checks (DQ-01, DQ-02, DQ-12, DQ-14, and DQ-06 with `--release`) |

Run `python3 seed/rules/check.py`. Its tests are in `test_check.py`.

## Rules for every row

- A value the institute doesn't publish is written `not published`, with `status: not published`. Never guess one. The student or an admin enters it.
- `quote_is_verbatim: false` means the quoted text is worded from the reference doc or a transcription we don't have on file. Prefer replacing it with the source's own words.
- The institute's name and web host never appear. Quotes that name the institute say `[the institute]`, and locators use `<institute-host>/…`. Real addresses stay in the private manifest under `docs/sources/private/`, which git ignores.

## What a person still does (DQ-06)

For each row, open the source at its clause or page, check the value and the quote, then set `verified_by` to your handle. `python3 seed/rules/check.py --release` passes only when every row is verified.

Open questions to settle while verifying:

1. **The credit scale.** The ordinance PDF on file prints 30 and 50 credits a semester and 280 to 300 a degree. That is the older scale, with two credits per lecture. The planner and the reference doc use 16 and 28, from a transcription that isn't on file. Confirm which text governs, then fix rules R001 and R002.
2. **The minor notice (N)** and **the combined curriculum (C)** have no local snapshot, so they have no hash. Add them to the private folder and fill in `sha256`.
3. **Who a minor excludes.** Each row excludes the offering department's own programmes ("a minor in any other department"). Business Studies is open to every branch. Communication Engineering excludes both Electrical programmes; check that against the notice.

## Not in these tables yet

- **Open electives** (IDE, HSS, OE). These need a pass through each department's curriculum PDF.
- **Online courses** (NPTEL or SWAYAM ids). The rules are here (`online_credit_*`), but listing the actual courses needs a development-time fetch that hasn't been approved.
- **Course-level prerequisites.** These live in the graph (`kg/`). Rule R008 only holds the first-year-before-third-year bar.
