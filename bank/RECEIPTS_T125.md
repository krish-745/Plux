# T125 family gate receipts

Code verified at `a55a7876`. The short gates in `bank/test_families.py` exercise seeds 0–19, compare seed zero against the pinned bank and block socket connections and DNS. The serial `FUNDA_SLOW=1` sweep checks seeds 0–999. Timings combine the T125 handoff and this run.

The combined short-gate, hint, GRE selector, and quant mock suite reported `113 passed, 50 skipped`. All 50 generator families passed the 1,000-seed gate.

| Family | Released items | 20 seeds | Seed zero | 1,000 seeds | No network |
| --- | ---: | --- | --- | --- | --- |
| `ai_numeric` | 120 | pass | pass | pass (84 s) | pass |
| `ai_numeric2` | 120 | pass | pass | pass (7 s) | pass |
| `ai_units1` | 66 | pass | pass | pass (220 s) | pass |
| `ai_units2` | 78 | pass | pass | pass (169 s) | pass |
| `cs_automata` | 48 | pass | pass | pass (290 s) | pass |
| `cs_core2` | 48 | pass | pass | pass (183 s) | pass |
| `cs_gate_ds` | 72 | pass | pass | pass (169 s) | pass |
| `cs_gate_math` | 42 | pass | pass | pass (103 s) | pass |
| `cs_logic` | 24 | pass | pass | pass (101 s) | pass |
| `cs_numeric` | 117 | pass | pass | pass (15 s) | pass |
| `cs_systems` | 60 | pass | pass | pass (152 s) | pass |
| `design_cases` | 65 | pass | pass | pass (2 s) | pass |
| `design_mcq` | 234 | pass | pass | pass (3 s) | pass |
| `design_numeric` | 144 | pass | pass | pass (353 s) | pass |
| `econ_numeric` | 117 | pass | pass | pass (31 s) | pass |
| `econ_numeric2` | 144 | pass | pass | pass (18 s) | pass |
| `estimation` | 40 | pass | pass | pass (5 s) | pass |
| `founder_mcq` | 48 | pass | pass | pass (1 s) | pass |
| `founder_numeric` | 81 | pass | pass | pass (494 s) | pass |
| `founder_numeric2` | 168 | pass | pass | pass (554 s) | pass |
| `gate_numeric` | 126 | pass | pass | pass (53 s) | pass |
| `gate_numeric2` | 125 | pass | pass | pass (5 s) | pass |
| `gate_numeric3` | 126 | pass | pass | pass (29 s) | pass |
| `gate_numeric4` | 48 | pass | pass | pass (8 s) | pass |
| `gate_numeric5` | 96 | pass | pass | pass (2791 s) | pass |
| `gate_numeric6` | 120 | pass | pass | pass (11 s) | pass |
| `gate_verbal` | 40 | pass | pass | pass (3 s) | pass |
| `gre_algebra` | 68 | pass | pass | pass (4 s) | pass |
| `gre_geometry` | 59 | pass | pass | pass (3 s) | pass |
| `me_numeric` | 126 | pass | pass | pass (10 s) | pass |
| `me_numeric2` | 144 | pass | pass | pass (11 s) | pass |
| `mental_maths` | 120 | pass | pass | pass (5 s) | pass |
| `mental_maths_sprint` | 240 | N/A | pass (mock) | N/A | N/A |
| `numbers_cases` | 74 | pass | pass | pass (5 s) | pass |
| `options_kelly` | 104 | pass | pass | pass (4 s) | pass |
| `priority_ai` | 60 | pass | pass | pass (2 s) | pass |
| `priority_remaining` | 300 | pass | pass | pass (4 s) | pass |
| `priority_software` | 60 | pass | pass | pass (2 s) | pass |
| `probability` | 150 | pass | pass | pass (137 s) | pass |
| `proof_problems` | 30 | pass | pass | pass (7 s) | pass |
| `quant_numeric` | 153 | pass | pass | pass (19 s) | pass |
| `quant_numeric2` | 189 | pass | pass | pass (23 s) | pass |
| `quant_numeric3` | 120 | pass | pass | pass (4 s) | pass |
| `quant_units1` | 144 | pass | pass | pass (567 s) | pass |
| `quant_units2` | 144 | pass | pass | pass (538 s) | pass |
| `quant_units3` | 120 | pass | pass | pass (430 s) | pass |
| `sequences` | 60 | pass | pass | pass (5 s) | pass |
| `statistics` | 90 | pass | pass | pass (13 s) | pass |
| `swe_ai_numeric` | 162 | pass | pass | pass (36 s) | pass |
| `swe_ai_numeric2` | 54 | pass | pass | pass (3 s) | pass |
| `swe_numeric3` | 54 | pass | pass | pass (93 s) | pass |

The Mental Maths Sprint is derived from the quant mock. Its dedicated test verifies all 240 generated items and checks the pinned output. GRE Quant selects 100 existing items. Its separate selector test verifies determinism, quotas and the pinned set.

The first two 1,000-seed runs for `quant_numeric3` stopped at seed 353 with `ValueError: min() iterable argument is empty` in the independent sliding-window check. The sampled threshold exceeded the full array sum. The family fix caps the target at the sum and the regression and full sweep pass.

The base check flagged the T103-derived branch for carrying the frozen prototype tip without the current integration base. The branch follows the T125 handoff, which calls for review before integration on `origin/wbs/6.4-unified-backend`.

## Effective hints

All 5,342 pinned items have a nonempty `nudge` and `step`. All packaged family hints match the effective texts. The audit used `kg/hint_check.py` and found zero leak matches. The stored-hint CLI also found zero matches across 11,508 release questions. 0 hint rungs in `kg/hints/batch_*.json` contain U+FFFD.

Ten most reused effective texts across both rungs, sorted alphabetically for ties.

- 12 uses for “Add the diagonal partials for divergence; for curl, form the three cross-partial differences.”
- 12 uses for “Add the distances before applying the normalized closeness formula; the alternative shape asks for the distance aggregate.”
- 12 uses for “Apply Euclidean remainders to the two displayed integers.”
- 12 uses for “Apply L=D−A to the all-ones vector and to vectors whose entries sum to zero.”
- 12 uses for “Apply the adjacency action to each subspace; distinguish the leading eigenvalue from the repeated one.”
- 12 uses for “Apply the threshold to all nodes simultaneously, then count or encode the newly activated nodes.”
- 12 uses for “Center the paired measurements and compare their cross-products.”
- 12 uses for “Check each inactive node against its own active-neighbour fraction.”
- 12 uses for “Choose the improving endpoint, then evaluate the dual objective there and compare it with the primal value.”
- 12 uses for “Classify stationary points and compare function values over the real line; do not restrict the search to a finite grid.”

## Readiness

The v38 release contains every pinned family item. Ready units have three or more machine-checked items.

| Goal | Ready units | Total units | Share |
| --- | ---: | ---: | ---: |
| `goal_ai_engineer` | 124 | 316 | 39% |
| `goal_gate_cs` | 370 | 738 | 50% |
| `goal_quant` | 155 | 240 | 65% |
| `goal_software_engineer` | 99 | 253 | 39% |
| `goal_designer` | 52 | 83 | 63% |
| `goal_founder` | 44 | 72 | 61% |


## Unified backend integration

Base: bank v52, `b12345de`. Bank v53 includes the 258 verified items from
`ai_units1`, `ai_units2`, `cs_gate_ds`, and `cs_gate_math`. The new rows use
existing skill targets. All 258 received G4 evidence and machine-checked trust.
The 121 anchor-only `priority_remaining` items remain held. The other 179 ship.

The focused offline suite passed 41 tests and skipped the 10 slow cases covered
by the original receipts. The changed `founder_numeric` family also passed its
separate 1,000-seed rerun on the integrated tree. The 165 quick-check packs
retain their v52 code-key evidence. This integration does not claim T125 seed
sweeps for those packs.

Two v53 builds agreed. The six readiness counts and the number of proposed
items match v52. The manifest has 12,045 machine-checked items.
The final packaged release and hint suite passed all 14 tests offline.
