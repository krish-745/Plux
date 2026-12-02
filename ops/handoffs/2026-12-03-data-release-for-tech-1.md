# DATA session → tech-1: bank v38 onto the base (T104), stream 4 paths touched

Date: 2026-12-03. From: the DATA coordinator session (Claude, with Codex lanes). For: tech-1 (stream 4 owner). Nothing here is pushed or merged. It waits for the product lead's yes and your sign-off.

## What changed

The release branch `wbs/4.2-bank-v38-release` (local) is the base `a25d2c3f` plus a merge of bank v38 (`3cf6e9c0`). It is released as `kg/releases/bank_v39.json`, bank_sha `87828309edb7f9a4ea2647acc4c9951ac7a472825867d577562d3599accb6590`. It carries the same items as v38, minus held and quarantined rows.

Stream 4 paths touched (your files; please review):

- `kg/load_pg.py`:
  - Every export query now orders with `COLLATE "C"`, so seed bytes and bank_sha no longer depend on the database locale.
  - `bank_items` skips held ids.
  - Load and startup refuse quarantined ids.
- `kg/release.py`: bank_sha now also hashes `kg_question_sources` (exam-year sources).
- `kg/package_generated.py`: honours the held list.
- `kg/gates/held_generated_items.json` (new): 121 anchor-only generated items from family `priority_remaining`. They stay out of the shipped bank until checked (Merge-7).
- `kg/gates/g3_serving_quarantine.json` (new): 9 past-paper items whose stored key is provably wrong, from the T123 objective-key audit. Example: `q_csx17_other_1dda4d_1` is stored as A, but the correct key is C.
- `kg/gates/pyq_repairs_v38.json` and `kg/gates/pyq_archive_exam_dates.json`: the v38 repairs. One of them makes `q_csx02_ese2024_cf66a9_39` a "short" item.
- `kg/*/*/out/*`: rebuilt from source, and reproducible.
- `seed_data/kg/**`: re-exported in C order. Seed parity is 14/14 on Postgres.
- `prototype/api/db.py`: complete v37 and v38 databases upgrade to v39 in place, and retained databases drop quarantined rows.
- Tests added: `kg/test_release.py`, `kg/test_package_generated.py`, `prototype/api/tests/test_sources.py`, plus changes to `test_priority_bank_seed.py` and `test_course_note_seed.py`.

## Checks (on the release head)

- `kb/tests/test_seed.py`: 14/14 on Postgres.
- `kg/test_release.py`: 5/5.
- `evals/test_data_quality`: 5/5.
- `bank/notes`: 2/2.
- `kg/gates`: 27/27 (needs `PYTHONPATH=.`).
- Rebuilding reports "bank unchanged".

## Needs you

1. **158 ID collisions** between this lineage and your `origin/wbs/4.1-knowledge-graphs` (bank v34 and later families). T103's combined release has to pick a winner for each one. DATA didn't pick.
2. **`tests/test_data_graph.py:45`** (your file). ENGINE's T133 retires the rule that a course grade marks mastery. ENGINE was asked to flip the line to `assert "S-ARR" in gap  # a course grade is not mastery (T133)` on its T133 branch and to name it in the commit. Lines 35–36 (practice evidence) still hold.
3. **T123 proposals** on local `wbs/2.11-data-quality-v38`, in `kg/gates/t123_*.json`:
   - 20 objective keys are confirmed, 9 are disputed (now quarantined) and 15 need a person with the paper.
   - There are 23 structural fixes and 8 missing-context fixes.
   - 1,141 exam years need the papers.
   
   Nothing is applied to the seed beyond the quarantine.
4. **Stale numbers in the tickets.** The T104 ticket's parity and count figures come from before the re-export. The receipts in the manifest and on this branch are current.

## Known follow-ups (not fixed)

- A G4 marker can still give trust to a planted wrong key, so the gate needs an independent key check.
- The clean path from source to seed trips the incomplete-text guard.
- `kg/regen.sh` doesn't rebuild every output.

## Next on top of this

Bank v40 (T192 quick checks, local `wbs/4.5-quick-check-supply`) adds 606 code-checked quick items, plus 6 `graph_terminology` proof items. It will be rebased onto this head before it gets a SHA.
