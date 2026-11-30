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
