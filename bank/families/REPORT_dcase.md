# Design cases item-family report

The `design_cases` family generates **65** deterministic multiple-choice items at seed `0`: **21** research-plan critique items and **44** described-screen critique items. All items use invented product names (`Velari`, `Nuvio`, `Keptar`, `Flova`, `Zexo`, `Truve`, `Mindo`, `Polra`, `Sentu`, `Cadex`, `Briva`), target leaf skills from `seed_data/kg/design/kg_skills.json`, and cite an explicit source anchor (`41` checked by `anchor`, `24` checked by `anchor+code`).

Options are shuffled deterministically from `Random(seed)` with answer keys spread evenly across `A: 16, B: 16, C: 16, D: 17`. Output is written only through `bank.common.write_items` to `bank/out/design_cases.jsonl` (`149,918` bytes, `65` lines, UTF-8, LF).

## Difficulty distribution

- **Bands:** Easy **23** (`35.4%`), Medium **21** (`32.3%`), Hard **21** (`32.3%`).
- **Raw scores (`score: count`):** `5: 8, 6: 8, 7: 7, 8: 5, 9: 9, 10: 6, 11: 1, 12: 6, 13: 7, 14: 5, 15: 1, 16: 2`.
- Every band has at least three distinct raw scores (`3` in Easy, `4` in Medium, `5` in Hard), and the most frequent raw score (`9`, `9/65 = 13.8%`) is well below the `40%` cap.

## Skills and band spread

Every one of the `15` tested skills has at least `2` items in each band (`check_spread` returns `[]`):

| Skill | Total | Easy | Medium | Hard |
| --- | ---: | ---: | ---: | ---: |
| `des_8pt_spacing_system` | 9 | 2 | 2 | 5 |
| `des_avoiding_leading_questions` | 9 | 3 | 3 | 3 |
| `des_colour_theory` | 6 | 2 | 2 | 2 |
| `des_f_and_z_reading_patterns` | 6 | 2 | 2 | 2 |
| `des_gestalt_principles` | 6 | 2 | 2 | 2 |
| `des_hierarchy_with_type` | 7 | 2 | 2 | 3 |
| `des_layout_and_spacing_alignment` | 6 | 2 | 2 | 2 |
| `des_layout_and_spacing_whitespace` | 6 | 2 | 2 | 2 |
| `des_line_height_and_line_length` | 6 | 2 | 2 | 2 |
| `des_recruiting_and_sampling` | 6 | 2 | 2 | 2 |
| `des_research_planning` | 16 | 2 | 8 | 6 |
| `des_semantic_colours` | 6 | 2 | 2 | 2 |
| `des_type_scale` | 8 | 2 | 2 | 4 |
| `des_visual_hierarchy_contrast` | 8 | 2 | 2 | 4 |
| `des_wcag_contrast_ratios` | 14 | 2 | 2 | 10 |

## Fixes and cross-checks

- Corrected contrast calculations in existing items where `#767676` on `#FFFFFF` (`4.54:1`, passing AA) had been misstated as `4.48:1` (`#777777` on `#FFFFFF` is `4.48:1`), `#FFBF00` on `#FFFFFF` (`1.65:1`), `#8A8A8A` on `#FFFFFF` (`3.45:1`), and `#8A8A8A` on `#F0F0F0` (`3.03:1`).
- Aligned WCAG large-text thresholds (`≥ 24px / 18pt` regular or `≥ 18.67px / 14pt` bold) and resolved option/solution contradictions on items 29, 38, 39, 43, 44, and 49.
- Fixed mis-tagged skills on items 11, 25, 26, 27, and 31, kept all items within 1–3 skills, and added 15 items (1 medium research plan and 14 screen cases) to satisfy `check_spread` across all three bands.
- Added `type_scale_ratio` alongside `contrast_ratio`, `luminance`, and `on_8px_grid`, and verified all `anchor+code` items against independent implementations in `bank/families/design_cases/test_gen.py`.

## Verification

```text
kb\.venv\Scripts\python.exe -m bank.families.design_cases.gen
kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider
.................................................                        [100%]
49 passed in 1.27s
```

No network calls or model API calls were used.


---

# Harder `design_mcq` update

After merging `wbs/4.1-knowledge-graphs`, `design_mcq` was expanded from `106` items (`72` easy, `20` medium, `14` hard) to **159** deterministic MCQ items (`72` easy, `45` medium, `42` hard; `149` `anchor`, `10` `anchor+code`; answer keys `A: 35, B: 40, C: 34, D: 50`; `bank/out/design_mcq.jsonl` = `236,157` bytes).

## Changes applied

- **Concentrated broader skills (`0.7` main / `0.3` broader skill of the same card):** added `des_wcag_guidelines` (`0.3`) on WCAG items, `des_research_planning` (`0.3`) on `des_recruiting_and_sampling` and `des_research_ops` items, `des_avoiding_leading_questions` (`0.3`) on `des_test_scripts` and `des_think_aloud` items, `des_synthesising_findings` (`0.3`) on `des_synthesis_and_affinity_mapping` and `des_synthesis_across_methods` items, and `des_gestalt_principles` (`0.3`) on the proximity item in `items_laws.py`.
- **Added 53 new medium and hard items** in `bank/families/design_mcq/items_harder.py` (`25` medium, `28` hard), including `6` multi-pair WCAG 2.2 AA contrast items (`contrast_multi`, checking 2–3 colour pairs per item in code and verified independently in `test_gen.py`) and multi-criterion / trade-off scenarios across the 12 core skills.
- **Re-scored difficulty from parts:** adjusted mis-defaulted easy items in `gen.py` from `(1,1,2)` (`5`) to `(2,1,2)` (`6`) or `(2,2,2)` (`7`) where two principles or decisions were tested, and scored `calculation` as `3–4` for multi-pair contrast checks.
  - **Raw scores (`score: count`):** `4: 12, 5: 35, 6: 13, 7: 12, 8: 15, 9: 10, 10: 19, 11: 1, 12: 22, 13: 17, 14: 1, 15: 1, 16: 1`.
  - Every band has at least `4` distinct raw values (`4` in Easy, `4` in Medium, `5` in Hard), and the largest single raw value (`5`, `35/159 = 22.0%`) is well below `40%`.

## Covered core skills (6+ items, `check_spread` empty)

| Skill | Total | Easy | Medium | Hard |
| --- | ---: | ---: | ---: | ---: |
| `des_alt_text` | 10 | 5 | 3 | 2 |
| `des_avoiding_leading_questions` | 11 | 5 | 3 | 3 |
| `des_error_identification` | 12 | 5 | 3 | 4 |
| `des_focus_order` | 9 | 5 | 2 | 2 |
| `des_keyboard_navigation` | 11 | 5 | 3 | 3 |
| `des_recruiting_and_sampling` | 13 | 7 | 3 | 3 |
| `des_research_ops` | 10 | 5 | 3 | 2 |
| `des_research_planning` | 49 | 20 | 15 | 14 |
| `des_synthesising_findings` | 11 | 5 | 3 | 3 |
| `des_user_flows` | 7 | 2 | 2 | 3 |
| `des_wcag_contrast_ratios` | 9 | 3 | 3 | 3 |
| `des_wcag_guidelines` | 57 | 30 | 16 | 11 |

## Known gaps (long-tail skills with < 6 items)

`bank/families/design_mcq/test_gen.py` asserts `check_spread` is empty for all skills with `6+` items (`12` skills above). The remaining `20` long-tail skills still need the following items to reach `2` per band:

| Skill | Total | E / M / H | Still needed |
| --- | ---: | --- | --- |
| `des_aesthetic_usability_effect` | 2 | 1 / 1 / 0 | 4 (`E+1, M+1, H+2`) |
| `des_component_libraries` | 1 | 0 / 0 / 1 | 5 (`E+2, M+2, H+1`) |
| `des_confirm_and_undo` | 3 | 0 / 1 / 2 | 3 (`E+2, M+1, H+0`) |
| `des_content_first_design` | 3 | 0 / 2 / 1 | 3 (`E+2, M+0, H+1`) |
| `des_design_systems_documentation` | 1 | 0 / 0 / 1 | 5 (`E+2, M+2, H+1`) |
| `des_doherty_threshold` | 2 | 2 / 0 / 0 | 4 (`E+0, M+2, H+2`) |
| `des_fitts_s_law` | 2 | 1 / 1 / 0 | 4 (`E+1, M+1, H+2`) |
| `des_gestalt_principles` | 3 | 2 / 1 / 0 | 3 (`E+0, M+1, H+2`) |
| `des_hick_s_law` | 2 | 1 / 1 / 0 | 4 (`E+1, M+1, H+2`) |
| `des_information_architecture` | 2 | 0 / 1 / 1 | 4 (`E+2, M+1, H+1`) |
| `des_jakob_s_law` | 2 | 1 / 1 / 0 | 4 (`E+1, M+1, H+2`) |
| `des_micro_interactions` | 3 | 0 / 1 / 2 | 3 (`E+2, M+1, H+0`) |
| `des_miller_s_law` | 2 | 1 / 1 / 0 | 4 (`E+1, M+1, H+2`) |
| `des_synthesis_across_methods` | 1 | 1 / 0 / 0 | 5 (`E+1, M+2, H+2`) |
| `des_synthesis_and_affinity_mapping` | 2 | 2 / 0 / 0 | 4 (`E+0, M+2, H+2`) |
| `des_target_size` | 2 | 2 / 0 / 0 | 4 (`E+0, M+2, H+2`) |
| `des_test_scripts` | 2 | 2 / 0 / 0 | 4 (`E+0, M+2, H+2`) |
| `des_think_aloud` | 1 | 1 / 0 / 0 | 5 (`E+1, M+2, H+2`) |
| `des_visual_hierarchy_contrast` | 2 | 1 / 0 / 1 | 4 (`E+1, M+2, H+1`) |
| `des_visual_hierarchy_proximity` | 1 | 1 / 0 / 0 | 5 (`E+1, M+2, H+2`) |

## Verification (`design_mcq` + full bank suite)

```text
kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider
.........................................................                [100%]
57 passed in 1.41s
```


---

# Hand-written learning notes (`bank/notes/`)

After merging `wbs/4.1-knowledge-graphs`, **9** self-contained learning notes (`400`–`900` words each, with plain-English sections, one worked example, a 3-line "Check yourself" section with answers below, and cited sources) were added under `bank/notes/`, validated by `bank/notes/test_notes.py`.

## Notes, word counts, and covered skills

| Note ID | Graph | Words | Covers (`skill: weight`) |
| --- | --- | ---: | --- |
| `note_gate_aptitude_verbal_mechanics` | `cs` | 732 | `sentence_construction_agreement` (`0.25`), `tenses` (`0.25`), `active_passive_voice` (`0.25`), `advanced_vocabulary` (`0.25`) |
| `note_gate_aptitude_reading_and_reasoning` | `cs` | 646 | `reading_comprehension` (`0.50`), `x_verbal_reasoning` (`0.50`) |
| `note_gate_aptitude_numerical_and_data` | `cs` | 691 | `x_fractions_and_percentages` (`0.35`), `x_numerical_aptitude` (`0.35`), `x_data_interpretation` (`0.30`) |
| `note_gate_aptitude_analytical_and_spatial` | `cs` | 865 | `x_analytical_reasoning` (`0.40`), `x_spatial_reasoning` (`0.40`), `x_number_sequence_patterns` (`0.20`) |
| `note_agent_experience_tools_and_capabilities` | `design` | 577 | `des_tool_and_capability_descriptions` (`0.70`), `des_showing_uncertainty` (`0.30`) |
| `note_agent_experience_confirm_and_undo` | `design` | 531 | `des_confirm_and_undo` (`0.70`), `des_failure_and_hand_off` (`0.30`) |
| `note_agent_experience_failure_and_handoff` | `design` | 544 | `des_failure_and_hand_off` (`0.70`), `des_error_identification` (`0.30`) |
| `note_agent_experience_showing_uncertainty` | `design` | 495 | `des_showing_uncertainty` (`0.70`), `des_tool_and_capability_descriptions` (`0.30`) |
| `note_agent_experience_conversation_design` | `design` | 501 | `des_conversation_design` (`0.70`), `des_tool_and_capability_descriptions` (`0.30`) |

## Verification (`bank/notes` + full bank suite)

```text
kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider
..................................................................       [100%]
66 passed in 1.19s
```

---

# Design MCQ spread gaps: three rounds

Added **75** original items in three batches of 25, expanding the family from 159 to **234** items. The baseline had **52** skill-band gaps across the 20 long-tail skills listed in the earlier design MCQ table above. After the additions, `check_spread` reports **4** gaps:

- `des_visual_hierarchy_contrast`: medium 1/2.
- `des_visual_hierarchy_proximity`: easy 1/2, medium 0/2, hard 0/2.

At seed 0, difficulty bands are 92 easy, 71 medium and 71 hard; answer positions are A 53, B 57, C 55 and D 69. The generator test asserts the exact remaining gaps.

Verification: `kb\.venv\Scripts\python.exe -m bank.families.design_mcq.gen` and `kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider` completed successfully (84 passed). No network or model API calls were used; source pages were not independently rechecked during this round.
