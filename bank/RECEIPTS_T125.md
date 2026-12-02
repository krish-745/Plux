# T125 family gate receipts (work in progress)

Run on `def6507c` (T103 tree, base `a25d2c3f` merged). Command: `uv run pytest bank/test_families.py`.
Sweep: `FUNDA_SLOW=1 uv run pytest bank/test_families.py -k "thousand and <family>"`, one family at a time (all at once ran out of memory).

## Result

| Gate | Result |
| --- | --- |
| 20 pinned seeds, every family | pass |
| seed 0 equals `bank/out/<family>.jsonl` | 99 pass, 2 fail: `priority_ai`, `priority_software` |
| network refused | pass |
| 1,000 solve/check seeds, `ai_units1` | pass (220 s) |
| 1,000 solve/check seeds, `ai_units2` | pass (169 s) |
| 1,000 solve/check seeds, `cs_gate_ds` | pass (169 s) |
| 1,000 solve/check seeds, `cs_gate_math` | pass (103 s) |
| 1,000 seeds, the other families | not run in this pass |

## Open

- `priority_ai` and `priority_software` (Codex, commit `4e43b6be`, bank v35) fail the seed-zero test. All 60 items per family differ from `generate(0)`, ids included, so the pinned files were not made by `gen.py`. They fail the same way on the base. Not fixed here; the tech lead owns that line.
- Two-rung hints (`hint.nudge`, `hint.step`) are missing from the `bank/out/*.jsonl` of 35 families (about 3,500 of 5,342 items). Not yet compared with `kg_hints` in the release, which may already hold them.
