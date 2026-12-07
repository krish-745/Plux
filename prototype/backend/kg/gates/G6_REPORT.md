# G6 report: not a duplicate

Threshold re-tuned at 768: cosine >= **0.95** or token Jaccard >= 0.8 fails a pair (the PRD's starting value was 0.92). Same-paper sub-parts and one family's variants are not compared.

**How it was tuned.** 10 sampled failing pairs per band, read by hand (2026-12-01): 0.88 to 0.92, 2 duplicates;
0.92 to 0.95, 3; 0.95 to 0.98, 9 (the same past-paper question in two years or two uploads). Below 0.95 most
pairs are siblings with other numbers or cases (first vs third angle projection, Brayton cycle (i) vs (ii)).

**Reworded copies are not caught.** Planted rewordings caught: 1 of 10. Their cosines
(0.74 to 0.95) overlap the distinct same-unit pairs (p99 0.85), so no cosine threshold at 768 separates them:
catching all 10 needs 0.73, which fails thousands of distinct pairs. The PRD fixture (G6 10 of 10) holds only for
near-copies. Reworded copies need a judge call on pairs from 0.85 to 0.95 (like G5), not built yet.

| Planted paraphrase of | Cosine | Jaccard |
| --- | --- | --- |
| `q_csx31_mse2010_d20da1_2_b` | 0.7386 | 0.235 |
| `n_csx07_5f082b_ba70579b_d1` | 0.9433 | 0.743 |
| `n_cex01_f27422_7c75b02a_d1` | 0.9527 | 0.730 |
| `q_hsx01_mse2013_036857_5` | 0.8798 | 0.652 |
| `q_mex32_tutorial_e9620b_15` | 0.9345 | 0.750 |
| `q_mex19_tutorial2025_fd7082_1` | 0.8875 | 0.583 |
| `q_hsx35_mse2024_5344c6_5` | 0.8171 | 0.450 |
| `q_hsx35_ese2024_59456a_2` | 0.8133 | 0.486 |
| `g_founder_mcq_0020` | 0.8964 | 0.639 |
| `g_design_mcq_0217` | 0.8838 | 0.696 |

Same-unit pairs in the bank: 97814. Cosine quantiles: p50 0.553, p90 0.692, p99 0.852, p99.9 0.983.

| Cosine at or above | Pairs |
| --- | --- |
| 0.85 | 1002 |
| 0.88 | 665 |
| 0.9 | 506 |
| 0.92 | 357 |
| 0.95 | 232 |
| 0.98 | 108 |

## Failing pairs: 328 pairs over 445 questions

Most are the same past-paper question set in more than one year or a generated variant of one template; a release keeps one of each pair (the older id) and retires the other from the fixed set.

- common `axially_loaded_members`: `q_mex04_ese2024_491f16_2_b` and `q_mex04_ese2024_e8dd3c_2_b` (cosine 1.0, Jaccard 1.0)
- common `axially_loaded_members`: `q_mex04_ese2024_491f16_2_c` and `q_mex04_ese2024_e8dd3c_2_c` (cosine 1.0, Jaccard 1.0)
- common `axially_loaded_members`: `q_mex04_ese2024_491f16_4_e` and `q_mex04_ese2024_e8dd3c_4_e` (cosine 1.0, Jaccard 1.0)
- common `axially_loaded_members`: `q_mex04_ese2024_491f16_4_f` and `q_mex04_ese2024_e8dd3c_4_f` (cosine 1.0, Jaccard 1.0)
- common `equilibrium_equations`: `q_mex04_tutorial_4a98a9_2_b` and `q_mex04_tutorial_9d06d8_1_b` (cosine 1.0, Jaccard 1.0)
- common `equivalent_force_systems`: `q_mex04_tutorial_6bf497_2_c` and `q_mex04_tutorial_7e1a53_2_c` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz2026_610164_1_a` and `q_mex04_quiz2026_d9193c_1_a` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz2026_610164_1_b` and `q_mex04_quiz2026_d9193c_1_b` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz2026_610164_1_c` and `q_mex04_quiz2026_d9193c_1_c` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz_275564_1_a` and `q_mex04_quiz_44c3be_1_a` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz_275564_1_b` and `q_mex04_quiz_44c3be_1_b` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz_275564_1_c` and `q_mex04_quiz_44c3be_1_c` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz_275564_1_e` and `q_mex04_quiz_44c3be_1_e` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz_275564_1_f` and `q_mex04_quiz_44c3be_1_f` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_tutorial_6bf497_1_a` and `q_mex04_tutorial_7e1a53_1_a` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_tutorial_6bf497_2_a` and `q_mex04_tutorial_7e1a53_2_a` (cosine 1.0, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_tutorial_6bf497_2_b` and `q_mex04_tutorial_7e1a53_2_b` (cosine 1.0, Jaccard 1.0)
- common `free_body_diagrams`: `q_mex04_ese2024_491f16_4_a` and `q_mex04_ese2024_e8dd3c_4_a` (cosine 1.0, Jaccard 1.0)
- common `normal_shear_stress`: `q_mex04_ese2024_491f16_2_d` and `q_mex04_ese2024_e8dd3c_2_d` (cosine 1.0, Jaccard 1.0)
- common `normal_shear_stress`: `q_mex04_ese2024_491f16_2_e` and `q_mex04_ese2024_e8dd3c_2_e` (cosine 1.0, Jaccard 1.0)
- common `projection_points_lines`: `n_cex01_e29502_e7721514_d1` and `n_cex01_e2e18e_072dc36a_d1` (cosine 1.0, Jaccard 1.0)
- common `projection_principles`: `n_cex01_e018cb_31af857a_d1` and `n_cex01_e2e18e_3d0631c8_d1` (cosine 1.0, Jaccard 1.0)
- common `static_indeterminacy`: `q_mex04_ese2024_491f16_4_b` and `q_mex04_ese2024_e8dd3c_4_b` (cosine 1.0, Jaccard 1.0)
- common `stress_strain_relation`: `q_mex04_ese2024_491f16_4_c` and `q_mex04_ese2024_e8dd3c_4_c` (cosine 1.0, Jaccard 1.0)
- common `stress_strain_relation`: `q_mex04_ese2024_491f16_4_d` and `q_mex04_ese2024_e8dd3c_4_d` (cosine 1.0, Jaccard 1.0)
- common `torsion_circular_shafts`: `q_mex04_ese2024_491f16_3_a` and `q_mex04_ese2024_e8dd3c_3_a` (cosine 1.0, Jaccard 1.0)
- common `torsion_circular_shafts`: `q_mex04_ese2024_491f16_3_b` and `q_mex04_ese2024_e8dd3c_3_b` (cosine 1.0, Jaccard 1.0)
- common `torsion_circular_shafts`: `q_mex04_ese2024_491f16_3_c` and `q_mex04_ese2024_e8dd3c_3_c` (cosine 1.0, Jaccard 1.0)
- common `torsion_circular_shafts`: `q_mex04_ese2024_491f16_3_d` and `q_mex04_ese2024_e8dd3c_3_d` (cosine 1.0, Jaccard 1.0)
- common `torsion_circular_shafts`: `q_mex04_ese2024_491f16_3_e` and `q_mex04_ese2024_e8dd3c_3_e` (cosine 1.0, Jaccard 1.0)
- common `torsion_circular_shafts`: `q_mex04_ese2024_491f16_3_f` and `q_mex04_ese2024_e8dd3c_3_f` (cosine 1.0, Jaccard 1.0)
- common `torsion_circular_shafts`: `q_mex04_ese2024_491f16_3_g` and `q_mex04_ese2024_e8dd3c_3_g` (cosine 1.0, Jaccard 1.0)
- cs `class_np`: `n_csx06_36ffa4_31f25b28_d1` and `n_csx06_36ffa4_d2f19476_d1` (cosine 1.0, Jaccard 1.0)
- cs `longest_common_subsequence`: `n_csx06_3030cc_b5938948_d1` and `n_csx06_36ffa4_0c1399a9_d1` (cosine 1.0, Jaccard 1.0)
- econ `beta_gamma`: `q_hsx35_ese2024_59456a_1` and `q_hsx35_ese2024_5c0ac1_1` (cosine 1.0, Jaccard 1.0)
- econ `expectation_variance`: `q_hsx35_quiz2025_3157e3_4` and `q_hsx35_quiz2025_9b8692_4` (cosine 1.0, Jaccard 1.0)
- econ `mle_derivation`: `q_hsx35_ese2024_59456a_2` and `q_hsx35_ese2024_5c0ac1_2` (cosine 1.0, Jaccard 1.0)
- econ `moment_method_estimation`: `q_hsx35_ese2024_59456a_3` and `q_hsx35_ese2024_5c0ac1_3` (cosine 1.0, Jaccard 1.0)
- econ `t_and_f_distributions`: `q_hsx35_ese2024_59456a_6` and `q_hsx35_ese2024_5c0ac1_6` (cosine 1.0, Jaccard 1.0)
- me `air_standard_cycles`: `q_mex31_mse2025_618c1d_3_b` and `q_mex31_mse2025_f8a207_3_b` (cosine 1.0, Jaccard 1.0)
- me `buckingham_pi_count`: `q_mex13_mse2023_9e30e5_1_a` and `q_mex13_mse2024_e0f2c5_1_a` (cosine 1.0, Jaccard 1.0)
- me `buoyancy_floating_stability`: `q_mex13_mse2023_9e30e5_3` and `q_mex13_mse2024_e0f2c5_3` (cosine 1.0, Jaccard 1.0)
- me `cogeneration_fuel_utilisation`: `q_mex31_mse2025_618c1d_2` and `q_mex31_mse2025_f8a207_2` (cosine 1.0, Jaccard 1.0)
- me `engine_combustion_injection`: `q_mex31_mse2025_618c1d_5` and `q_mex31_mse2025_f8a207_5` (cosine 1.0, Jaccard 1.0)
- me `ic_engine_classification`: `q_mex31_mse2025_618c1d_4` and `q_mex31_mse2025_f8a207_4` (cosine 1.0, Jaccard 1.0)
- me `pascal_pressure_variation`: `q_mex13_mse2023_9e30e5_2` and `q_mex13_mse2024_e0f2c5_2` (cosine 1.0, Jaccard 1.0)
- me `plane_surface_centre_of_pressure`: `q_mex13_mse2023_9e30e5_4` and `q_mex13_mse2024_e0f2c5_4` (cosine 1.0, Jaccard 1.0)
- me `rankine_cycle_efficiency`: `q_mex31_mse2025_618c1d_1` and `q_mex31_mse2025_f8a207_1` (cosine 1.0, Jaccard 1.0)
- me `similitude_geometric_kinematic_dynamic`: `q_mex13_mse2023_9e30e5_1_b` and `q_mex13_mse2024_e0f2c5_1_b` (cosine 0.9994, Jaccard 1.0)
- econ `bayes_binomial_beta`: `q_hsx35_ese2024_59456a_4` and `q_hsx35_ese2024_5c0ac1_4` (cosine 0.9993, Jaccard 1.0)
- common `torsion_circular_shafts`: `q_mex04_ese2024_491f16_3_h` and `q_mex04_ese2024_e8dd3c_3_h` (cosine 0.9981, Jaccard 0.941)
- common `axially_loaded_members`: `q_mex04_ese2025_75ac63_3_d` and `q_mex04_mse_489910_3_d` (cosine 0.9976, Jaccard 1.0)
- common `force_vectors_moments`: `q_mex04_quiz_275564_1_d` and `q_mex04_quiz_44c3be_1_d` (cosine 0.9972, Jaccard 1.0)
- common `free_body_diagrams`: `q_mex04_tutorial_4a98a9_2_a` and `q_mex04_tutorial_9d06d8_1_a` (cosine 0.9967, Jaccard 1.0)
- me `brayton_cycle_efficiency`: `q_mex31_assignment_7428ad_9_iv` and `q_mex31_assignment_a15d97_9_iv` (cosine 0.9962, Jaccard 1.0)
- common `free_body_diagrams`: `q_mex04_ese2025_75ac63_3_a` and `q_mex04_mse_489910_3_a` (cosine 0.996, Jaccard 1.0)
- common `static_indeterminacy`: `q_mex04_quiz2026_610164_2_b` and `q_mex04_quiz2026_d9193c_2_b` (cosine 0.9953, Jaccard 1.0)
- common `equilibrium_equations`: `q_mex04_ese2024_491f16_2_a` and `q_mex04_ese2024_e8dd3c_2_a` (cosine 0.9952, Jaccard 1.0)
- common `static_indeterminacy`: `q_mex04_ese2025_75ac63_3_b` and `q_mex04_mse_489910_3_b` (cosine 0.995, Jaccard 1.0)
- common `free_body_diagrams`: `q_mex04_ese2025_75ac63_4_a` and `q_mex04_mse_489910_4_a` (cosine 0.9949, Jaccard 0.984)
- and 268 more in g6_fails.json
