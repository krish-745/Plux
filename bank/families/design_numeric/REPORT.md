# `design_numeric` Family Report

## Summary
- **Graph:** `design`
- **Total items:** 180 (15 skills x 12 items each)
- **Format mix:** Mixed MCQ and numeric per skill; 4 options per MCQ with rotating key slots A-D and named `distractor_reasons`.
- **Difficulty bands:** 60 easy (raw 4-7), 60 medium (raw 8-11), 60 hard (raw 12-16); 4 items per band per skill.

## Skills Included (15) and Formulas

| Skill ID | Count (E/M/H) | Formulas / Rules Used | Independent Verification |
| --- | --- | --- | --- |
| `des_sus_score` | 12 (4/4/4) | SUS: odd `(s-1)`, even `(5-s)`, sum * 2.5; single, mean, and missing-item inversion | Item loop vs odd-even closed form |
| `des_task_success_rate` | 12 (4/4/4) | Weighted task success `(full + 0.5*partial)/total * 100` and time-boxed pooled cohort rate | `Fraction` weighted sum vs split cohort rates |
| `des_layout_and_spacing_grids` | 12 (4/4/4) | Column width `(W - 2M - (C-1)G)/C`, k-col span `k*col + (k-1)*G`, 4/8-pt grid snapping | Closed-form vs element-by-element sum |
| `des_responsive_layouts` | 12 (4/4/4) | Breakpoint thresholds (`<600`, `600-1023`, `>=1024`), max-width cap, cards fitting per row | If-else vs table-driven lookup / iterative fit |
| `des_auto_layout` | 12 (4/4/4) | Hug Contents width `2*pad + sum(w) + (N-1)*gap` (ignoring Absolute Position), Fill Container split | Cursor simulation vs closed-form sum |
| `des_typography_readability` | 12 (4/4/4) | Measure CPL `line_width / (font_size * char_ratio)` and modular type scale `base * r^n` | Iterative `Fraction` vs power / division |
| `des_dark_mode` | 12 (4/4/4) | Material dark surface elevation `C_base*(1-alpha) + 255*alpha` and WCAG contrast `(L1+0.05)/(L2+0.05)` | Alpha blend vs delta blend; float vs `Fraction` |
| `des_building_palettes` | 12 (4/4/4) | Palette contrast + tonal separation rule (`CR >= 3.0` or `4.5` and `|dL| >= 40%`) and linear tonal lightness interpolation (50 to 900) | WCAG+tonal filter vs flag; top-down vs bottom-up interp |
| `des_design_tokens` | 12 (4/4/4) | 3-tier token alias resolution (primitive -> semantic -> component) in `rem` and light/dark theme overrides | Recursive token env vs direct substitution |
| `des_size_and_weight` | 12 (4/4/4) | Typographic size & weight hierarchy rules (`Heading >= ratio * Body` and `weight >= Body + jump`) and multi-step scale minimums | Size+weight rule check vs flag; `Fraction` vs float |
| `des_visual_hierarchy_proximity` | 12 (4/4/4) | Gestalt proximity ratio `G_out >= k * G_in` for min stack height and max `G_in` in fixed height | Grouped height vs expanded sum / inequality solve |
| `des_inclusive_design` | 12 (4/4/4) | WCAG AA contrast threshold (4.5:1 normal vs 3.0:1 large text) and 200% zoom wrapped line count | `Fraction` / `math.ceil` vs float / integer ceil |
| `des_figma_frames` | 12 (4/4/4) | Figma horizontal constraints (`Left`, `Right`, `Center`, `Left and Right`, `Scale`) on parent resize | Margin preservation vs proportional/delta check |
| `des_components_and_variants` | 12 (4/4/4) | Variant matrix combinatorics with forbidden combinations and boolean property reduction | Inclusion-exclusion vs tuple enumeration |
| `des_developer_handoff` | 12 (4/4/4) | Android density buckets (`mdpi=1x..xxxhdpi=4x`) and CSS `content-box` vs `border-box` width | `Fraction` scale vs float; box-model vs grouped sum |

## Skills Skipped from List A (28) and Reasons
All skipped skills are qualitative, narrative, judgement-based, or recall-only without a deterministic rule/formula computable from stem data:
- `des_a_case_study_outcome`, `des_a_case_study_problem`, `des_a_case_study_process`, `des_a_case_study_storytelling`: Case-study narrative structure and storytelling craft (qualitative).
- `des_assumption_mapping`: Design assumption mapping in this list lacks a numeric scoring rubric (unlike quantitative risk/evidence models).
- `des_conversation_design`: Dialogue tone, turn-taking, and UX writing judgement (qualitative).
- `des_decisions_and_trade_offs`, `des_defending_decisions`, `des_presenting_work`: Communication and rationale defense (qualitative).
- `des_design_critique_round_iterating`, `des_giving_and_receiving_feedback`: Critique etiquette and iterative judgement (qualitative).
- `des_design_thinking`: Process stage recall/conceptual framing without computable stem data.
- `des_failure_and_hand_off`: Qualitative post-mortem and collaboration practices.
- `des_font_pairing`: Aesthetic and typographic contrast judgement (qualitative).
- `des_how_might_we_questions`, `des_open_ended_questions`, `des_problem_statements`, `des_the_mom_test`: Question/problem framing and interview technique (qualitative).
- `des_interactive_prototypes`, `des_low_fidelity_sketches`, `des_testing_with_prototypes`: Prototyping fidelity selection and qualitative testing craft.
- `des_material_design_and_apple_hig`: Platform guideline recall without a multi-step formula.
- `des_moderated_vs_unmoderated`: Research method selection based on qualitative trade-offs.
- `des_prototyping_transitions`: Transition feel, easing choice, and micro-interaction craft are qualitative; adding durations or frame counts is arithmetic rather than transition design.
- `des_screen_readers`: Screen-reader navigation and ARIA semantics recall (qualitative/API recall).
- `des_showing_uncertainty`: Qualitative UX patterns for communicating uncertainty.
- `des_tool_and_capability_descriptions`: Tool-specific capability recall.
- `des_working_in_a_design_tool_styles`: Tool workflow recall (tokens/styles math is already covered in `des_design_tokens`).

## Dropped at tech-1 review (2026-12-01)

Questions whose stem makes up its own pass/fail rule, so the answer needs no knowledge of the concept.

Skills: des_building_palettes, des_size_and_weight, des_visual_hierarchy_proximity. Counts above that include them are superseded.
