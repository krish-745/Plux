---
id: T243
type: task
owner: tech-3
status: open
stream: 3
approver: tech-lead
links: [T124, T184, T233, DQ-13, DQ-14, 10]
feeds: [2, 1]
assigned_by: tech-3
updated: 2026-12-04
---
# T243: Every row says where it came from and when

**Why:** the rubric's Data and KB line asks: is the data "current and traceable to its source"? The guidelines want a `data/sources.csv` and an "as of" date on everything we collected. Today, on the base:
- `kg_resources`: 13,915 rows have a URL and a licence, but no `as_of`.
- `documents.json`: about 11,000 rows across graphs, with no URL, no licence and no `as_of`. Only a SHA-256 hash.
- `kg_courses`: the URL is empty on every institute course (T233 adds a masked locator and `as_of` for these).
- `kg_question_sources`: 838 CS past-paper rows carry exam, year and number, but no source row to join to.
- There's no `data/sources.csv`. Only `seed/rules/sources.csv` exists, with 19 rows, and it covers the rules alone.

So `evals/data_quality.py` reports DQ-13 and DQ-14 as PARTIAL or FAIL.

**Do:**
1. Make one source table keyed by SHA-256. Use T124's registry where it exists. Each row has: source ID, title, kind, publisher, licence, a URL (institute links as `<institute-host>/…`), retrieved date (`as_of`) and access (public, link only, or non-commercial).
2. Give every row in `kg_resources`, `documents`, `kg_courses` and `kg_question_sources` a `source_id` that joins to it. Where we truly don't know a value, write `unknown` and list it. Don't leave it blank.
3. Write `data/sources.csv` from that table for the submission (T184 needs it), and run `scripts/anonymity-check.sh` on it.
4. Flag past papers: record whether each was public without a login. Any that weren't go to the product lead as one list (PS §2.1 data ethics).

**Check:** `python -m evals data_quality` shows DQ-13 and DQ-14 as PASS, and `scripts/anonymity-check.sh data/sources.csv` passes.

**Done when:** both pass on the base, and T184's archive includes `data/sources.csv`.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
