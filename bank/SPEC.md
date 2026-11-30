# Generated item families (T034 B.7, Q-FAMILY)

Code writes these questions and code computes every key. PRD v2: `03g` §1 (STU-01, STU-02) and §4, `03` MOD-02 and MOD-07,
`docs/sources/deep-goals/source-map.yaml` (`gen:`). No model API calls. No text copied from books, course files or past
papers: every stem is our own wording. A source may suggest the *kind* of problem only.

## Layout

- `bank/families/<family>/gen.py`: `generate(seed: int) -> list[dict]`, deterministic for a seed. Run as
  `uv run --project kb python -m bank.families.<family>.gen` to (re)write `bank/out/<family>.jsonl`.
- `bank/families/<family>/test_gen.py`: pytest. At least:
  - every item passes `bank.common.check_item`;
  - the key agrees with an independent second method (enumeration, Monte Carlo with a stated tolerance, or a different
    closed form) on every item; an item that disagrees is dropped by the generator, never shipped;
  - a rerun with the same seed gives byte-identical output;
  - `bank.common.check_spread` returns nothing.
- `bank/out/<family>.jsonl`: one item per line, written only through `bank.common.write_items` (sorted, LF, UTF-8).

## One item

| Field | Type | Rule |
| --- | --- | --- |
| `id` | str | `g_<family>_<nnnn>`, unique and stable for a seed |
| `family` | str | the folder name |
| `format` | `mcq` or `numeric` | both are used in every family where the answer allows it (tech-1, 2026-11-30) |
| `question_text` | str | Markdown, LaTeX in `$...$`; self-contained, no figure |
| `options` | list[str] | mcq only: exactly 4, distinct |
| `answer` | str | mcq: `A` to `D`. numeric: the exact value as a string (`7/36`, `0.25`, `-3`) |
| `answer_value` | float | numeric only: the float of `answer` |
| `tolerance` | float | numeric only: absolute tolerance accepted (0 for exact integers, 0.005 for a probability to 2 dp) |
| `log_tolerance` | float | estimation only, instead of `tolerance`: accepted if abs(log10(guess) − log10(answer_value)) ≤ this |
| `distractor_reasons` | list[str] | mcq only: one per option in order, the reason that option is wrong; empty string for the key |
| `solution` | str | worked solution, our own wording |
| `tests` | list[{skill, w}] | 1 to 4 existing leaf skills of the family's graph (`bank.common.FAMILY_GRAPH`: cs families use `seed_data/kg/{cs,common}/kg_skills.json`, `numbers_cases` uses founder's, `design_mcq` design's), weights summing to at most 1 |
| `difficulty_parts` | {concepts, length, insight, calculation} | each 1 to 4, the rubric in `kg/SCHEMA.md` "Question difficulty", set by the generator's own rule |
| `difficulty_raw` | int | the sum, 4 to 16 |
| `checked_by` | str | how the key was cross-checked, e.g. `fractions+enumeration` |
| `source` | object | estimation only: `{dataset, indicator, country, year, value, licence, attribution, url}` |

## Difficulty spread

For every skill a family tests: at least 2 items in each band, easy (raw 4 to 7), medium (8 to 11) and hard (12 to 16), so
MOD-06's "two different questions in its band" holds for Beginner, Intermediate and Advanced. Calibrated difficulty from
real answers replaces the raw score later (MOD-02).
