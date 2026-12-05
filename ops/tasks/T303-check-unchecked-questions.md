---
id: T303
type: task
owner: tech-pm
status: open
stream: 2
approver: tech-lead
assigned_by: tech-2
updated: 2026-12-06
links: [T302, ops/insights/2026-12-06-v2-final-question-coverage.md]
---
# T303: Check every unchecked question in the v2 bank

**Why:** On `v2-final` (553592ef), 6,166 of 17,147 questions (36.0%) are unchecked: no row in `kg_answer_grading` with `checked_by` set. Mastery proof leans on these keys. In me, econ and common only 21–27% of questions are checked, and 7 core courses have questions but none checked. The full numbers are in `ops/insights/2026-12-06-v2-final-question-coverage.md`.

**Unchecked now (all questions, all graphs):**

| Type | Unchecked | Of those, no answer key at all |
| --- | --- | --- |
| Past paper (`pyq`) | 3,268 | 1,467 |
| Derived from one note | 1,635 | 0 |
| Assignment | 756 | 483 |
| Tutorial | 507 | 346 |

By graph: common 2,463, cs 1,746, me 1,082, econ 875. Design, founder and upsc have none. 5,875 of the 6,166 sit under core courses.

**What:** Every unchecked question ends up checked or retired. The method is yours: choose it per type, and write down what you chose and why.
- Questions with no key need one before they can be checked.
- A question counts as checked only when `kg_answer_grading` has a row with `checked_by` set by an independent check, not by the thing that wrote the key.
- A question that fails, or can't be answered as written (missing figure, say), is retired from skill proof, not left in.
- Suggested order, not required: core courses first (start with the 7 core courses that have zero checked questions), then DE, then IDE and the rest.

**Done when:** all 6,166 are checked or retired, and a note here gives the checked share by graph and programme (same definitions as the insight file) and the retired list with reasons. If you stop short, the note says how many are left and why.

**Note 2026-12-06 (tech-pm, human review done):** all 6,166 unchecked questions reviewed by hand on the review page (v2-final a46f0517): 5,992 checked, 174 wrong keys, 0 retired. Checked share now: common 97.0%, cs 99.4%, me 99.7%, econ 98.3%, design, founder, upsc 100%; by programme aids 98.1%, cse 98.2%, econ 97.4%, me 97.9% (programme numbers approximate, see summary). Verdicts and the full summary: branch `wbs/2.30-t303-review` (evals/t303/out/verdicts.jsonl, summary.md). **Left:** the 174 wrong keys have no corrected answer typed; they are not counted as checked until the key is fixed in the bank or the question is retired. Owner of the bank (tech-1/tech-2) to apply the verdicts and fix or retire those 174. Status stays open.

## Result (tech-pm human review, 6 Dec 2026)

Method: tech-pm read every unchecked question and its key by hand on the review page (`python -m evals.labels.review --rater tech-pm`, set T303). Verdicts: `evals/t303/out/verdicts.jsonl` on `wbs/2.30-t303-review`. Helper flags were hints only and counted for nothing.

Still open: the 174 wrong keys need a corrected key and a re-check (list: `evals/t303/out/wrong_keys.jsonl`); the 5,992 right ones are not yet written into `kg_answer_grading` on v2-final (tech lead's call). No question was retired.

Unchecked at start: 6166. Reviewed by tech-pm (human): 6166 (checked 5992, wrong 174, retired 0). Left: 0.
Wrong keys are not counted as checked until the key is fixed in the bank. Retired questions leave the denominator.

## Checked share by graph (same definition as the insight file; retired removed from the total)
| Graph | Questions | Checked before | Checked now |
|---|---|---|---|
| common | 3131 | 668/3131 (21.3%) | 3038/3131 (97.0%) |
| cs | 10020 | 8274/10020 (82.6%) | 9963/10020 (99.4%) |
| me | 1477 | 395/1477 (26.7%) | 1472/1477 (99.7%) |
| econ | 1136 | 261/1136 (23.0%) | 1117/1136 (98.3%) |
| design | 620 | 620/620 (100.0%) | 620/620 (100.0%) |
| founder | 542 | 542/542 (100.0%) | 542/542 (100.0%) |
| upsc | 221 | 221/221 (100.0%) | 221/221 (100.0%) |

## Checked share by programme (approximate: by the programmes of each question's course; the insight file counts through skill graphs, so numbers differ a little)
| Programme | Questions | Checked before | Checked now |
|---|---|---|---|
| aids | 7828 | 3984/7828 (50.9%) | 7679/7828 (98.1%) |
| cse | 8412 | 4621/8412 (54.9%) | 8263/8412 (98.2%) |
| econ | 4180 | 929/4180 (22.2%) | 4071/4180 (97.4%) |
| me | 4592 | 1063/4592 (23.1%) | 4494/4592 (97.9%) |

## Retired (cannot be answered as written)
- none yet

## Wrong keys to fix
- n_csx06_36ffa4_36afc692_d1: (no correction typed)
- n_csx06_36ffa4_49ad5d2b_d1: (no correction typed)
- n_csx07_3314a5_0ccde58a_d1: (no correction typed)
- n_csx07_46eb6c_01fc3810_d1: (no correction typed)
- n_csx07_46eb6c_0cee83bd_d1: (no correction typed)
- n_csx07_46eb6c_1e195060_d1: (no correction typed)
- n_csx07_46eb6c_27303357_d1: (no correction typed)
- n_csx07_46eb6c_578f0b27_d1: (no correction typed)
- n_csx07_46eb6c_67216512_d1: (no correction typed)
- n_csx07_46eb6c_70d8296d_d1: (no correction typed)
- n_csx07_5f082b_7461effd_d1: (no correction typed)
- n_csx07_6d1b3e_478e933f_d1: (no correction typed)
- n_csx07_6d1b3e_da169cc3_d1: (no correction typed)
- n_csx07_de11ed_49bbbe33_d1: (no correction typed)
- n_csx07_fbd9fc_d8277f19_d1: (no correction typed)
- n_csx08_b402bc_18e8502a_d1: (no correction typed)
- n_csx08_b402bc_6d1215f3_d1: (no correction typed)
- n_csx09_eb4f8f_0fd3484b_d1: (no correction typed)
- n_csx09_eb4f8f_13ef698f_d1: (no correction typed)
- n_csx09_eb4f8f_bf4cdf95_d1: (no correction typed)
- n_csx09_eb4f8f_c8652c5f_d1: (no correction typed)
- n_csx23_9f3a01_3c73b37c_d1: (no correction typed)
- n_csx23_9f3a01_e85e14bd_d1: (no correction typed)
- n_csx26_f09640_75d55105_d1: (no correction typed)
- n_eex02_232e8e_811bc176_d1: (no correction typed)
- n_eex02_72c102_27d076d2_d1: (no correction typed)
- n_eex02_72c102_ad084676_d1: (no correction typed)
- n_max01_056b15_1ed077b3_d1: (no correction typed)
- n_max01_7dc4d1_3f6d3efd_d1: (no correction typed)
- n_max01_7dc4d1_96086cf5_d1: (no correction typed)
- n_max01_7dc4d1_9a03d347_d1: (no correction typed)
- n_max01_c3e82b_9949f9e2_d1: (no correction typed)
- n_max01_d2614e_5e88ad03_d1: (no correction typed)
- n_max01_d2614e_93d31b9a_d1: (no correction typed)
- n_max01_dc11c0_d92183cd_d1: (no correction typed)
- n_max02_b913de_169b12d5_d1: (no correction typed)
- n_max02_b913de_a607c18e_d1: (no correction typed)
- n_max02_f8f489_30957d78_d1: (no correction typed)
- n_max02_f8f489_93bdd336_d1: (no correction typed)
- n_mex04_699a1f_31aa2c35_d1: (no correction typed)
- n_mex04_699a1f_6ff11553_d1: (no correction typed)
- n_mex04_699a1f_96012606_d1: (no correction typed)
- n_mex04_699a1f_b907e349_d1: (no correction typed)
- n_mex04_699a1f_f662c2e7_d1: (no correction typed)
- q_csx03_quiz2011_434010_a28: (no correction typed)
- q_csx06_ese2014_f3a064_7_b: (no correction typed)
- q_csx06_ese2016_838e13_3_a: (no correction typed)
- q_csx06_ese_d3b95f_8: (no correction typed)
- q_csx06_ese_e6af58_8: (no correction typed)
- q_csx06_quiz2025_dff399_24: (no correction typed)
- q_csx07_ese_b882ba_4_a: (no correction typed)
- q_csx07_mse2011_594b30_2: (no correction typed)
- q_csx07_mse2015_bac444_2_a: (no correction typed)
- q_csx07_mse2015_bac444_2_c: (no correction typed)
- q_csx07_mse2017_0abe33_1_e: (no correction typed)
- q_csx07_mse_67c1a7_7: (no correction typed)
- q_csx09_ese2025_855cec_18: (no correction typed)
- q_csx09_mse2013_d80f30_1: (no correction typed)
- q_csx09_mse2014_4bc33a_2: (no correction typed)
- q_csx09_mse2015_90551b_2: (no correction typed)
- q_csx10_mse_08ea04_a13: (no correction typed)
- q_csx10_mse_08ea04_a8: (no correction typed)
- q_csx11_ese_c2d396_1_a: (no correction typed)
- q_csx11_ese_c2d396_7_a: (no correction typed)
- q_csx11_mse2011_179c72_2_a: (no correction typed)
- q_csx12_ese2025_354119_14: (no correction typed)
- q_csx12_ese2025_354119_23_i: (no correction typed)
- q_csx12_ese2025_354119_28_iv: (no correction typed)
- q_csx12_ese_5ad988_1_b: (no correction typed)
- q_csx12_ese_5ad988_4_c: (no correction typed)
- q_csx12_mse2023_c32fb4_5_a: (no correction typed)
- q_csx12_mse_05491c_8: (no correction typed)
- q_csx17_ese2019_bf22ce_3_c: (no correction typed)
- q_csx17_ese2019_bf22ce_3_d: (no correction typed)
- q_csx17_mse2019_322334_1_m: (no correction typed)
- q_csx17_mse2024_8bff22_22: (no correction typed)
- q_csx17_other_1dda4d_4: (no correction typed)
- q_csx19_ese_fc7618_15: (no correction typed)
- q_csx19_ese_fc7618_8: (no correction typed)
- q_csx19_ese_fe54b6_7: (no correction typed)
- q_csx19_mse2013_61c680_4_b: (no correction typed)
- q_csx19_mse_6e1e59_3_a: (no correction typed)
- q_hsx35_ese2024_59456a_1: (no correction typed)
- q_hsx35_ese2024_59456a_2: (no correction typed)
- q_hsx35_ese2024_5c0ac1_2: (no correction typed)
- q_hsx35_ese2024_5c0ac1_3: (no correction typed)
- q_hsx35_mse2024_5344c6_5: (no correction typed)
- q_hsx35_mse2024_5344c6_6: (no correction typed)
- q_hsx35_mse2025_69bbd5_2_c: (no correction typed)
- q_hsx35_mse_d45d48_5: (no correction typed)
- q_hsx35_tutorial_47f10d_3: (no correction typed)
- q_hsx35_tutorial_f538bd_8_iii: (no correction typed)
- q_hsx37_ese2025_cc8fca_4_c: (no correction typed)
- q_hsx41_assignment2023_5d5418_4_2: (no correction typed)
- q_hsx42_assignment2023_be7ab2_3_1_a: (no correction typed)
- q_hsx42_assignment2023_e05636_1_1: (no correction typed)
- q_hsx42_assignment2023_f316ee_3_2: (no correction typed)
- q_hsx43_ese2026_3aab7c_5_a: (no correction typed)
- q_hsx43_mse2026_a04de1_1_b: (no correction typed)
- q_hsx43_mse2026_a04de1_2_c: (no correction typed)
- q_hsx43_quiz_b76e80_3_a: (no correction typed)
- q_max01_quiz2025_cfe22b_2_5: (no correction typed)
- q_max01_quiz2025_cfe22b_3_8: (no correction typed)
- q_max02_ese2025_f039a7_4: (no correction typed)
- q_max02_ese2025_f039a7_8: (no correction typed)
- q_max02_tutorial_a5c18e_2: (no correction typed)
- q_max02_tutorial_c31e31_11: (no correction typed)
- q_max02_tutorial_c31e31_29_b: (no correction typed)
- q_max02_tutorial_c31e31_6: (no correction typed)
- q_mex04_assignment_53ea14_2_100: (no correction typed)
- q_mex04_assignment_53ea14_2_106: (no correction typed)
- q_mex04_assignment_53ea14_2_65: (no correction typed)
- q_mex04_assignment_53ea14_2_74: (no correction typed)
- q_mex04_assignment_53ea14_2_83: (no correction typed)
- q_mex04_assignment_53ea14_2_9: (no correction typed)
- q_mex04_assignment_53ea14_2_99: (no correction typed)
- q_mex04_ese2024_491f16_2_a: (no correction typed)
- q_mex04_ese2024_491f16_3_f: (no correction typed)
- q_mex04_ese2025_db20cc_3_a: (no correction typed)
- q_mex04_ese2025_db20cc_4_b: (no correction typed)
- q_mex04_ese2026_6f28c4_1_b_i: (no correction typed)
- q_mex04_ese2026_6f28c4_1_b_ii: (no correction typed)
- q_mex04_ese2026_6f28c4_2_d: (no correction typed)
- q_mex04_ese2026_6f28c4_3: (no correction typed)
- q_mex04_ese2026_6f28c4_5_a: (no correction typed)
- q_mex04_ese2026_6f28c4_5_d_i: (no correction typed)
- q_mex04_ese2026_d5568e_2_d: (no correction typed)
- q_mex04_ese2026_d5568e_2_e: (no correction typed)
- q_mex04_ese_07a1ea_3_f: (no correction typed)
- q_mex04_ese_07a1ea_3_g: (no correction typed)
- q_mex04_ese_67a548_3_a: (no correction typed)
- q_mex04_ese_67a548_4_f: (no correction typed)
- q_mex04_mse2024_0e5dc6_1_f: (no correction typed)
- q_mex04_mse2024_0e5dc6_2_a: (no correction typed)
- q_mex04_mse2024_0e5dc6_3_b: (no correction typed)
- q_mex04_mse2024_0e5dc6_3_c: (no correction typed)
- q_mex04_mse2024_0e5dc6_4_g: (no correction typed)
- q_mex04_mse2026_b9f5c8_4_a: (no correction typed)
- q_mex04_mse_489910_3_a: (no correction typed)
- q_mex04_other_0ab504_2_b: (no correction typed)
- q_mex04_other_0ab504_5_b: (no correction typed)
- q_mex04_other_0ab504_5_c: (no correction typed)
- q_mex04_other_29e6b8_2_c: (no correction typed)
- q_mex04_other_29e6b8_3_a: (no correction typed)
- q_mex04_other_2b738b_1_13: (no correction typed)
- q_mex04_other_2b738b_1_53: (no correction typed)
- q_mex04_other_2b738b_1_62: (no correction typed)
- q_mex04_other_2b738b_1_8: (no correction typed)
- q_mex04_other_63b958_1_d: (no correction typed)
- q_mex04_other_63b958_3_a: (no correction typed)
- q_mex04_other_63b958_4_e: (no correction typed)
- q_mex04_quiz_9ec101_c: (no correction typed)
- q_mex04_quiz_9ec101_g: (no correction typed)
- q_mex04_tutorial2026_809809_2_e: (no correction typed)
- q_mex04_tutorial_025cf9_1_a: (no correction typed)
- q_mex04_tutorial_1aacbc_2_a: (no correction typed)
- q_mex04_tutorial_3ecc5d_2: (no correction typed)
- q_mex04_tutorial_4bae0f_1_a: (no correction typed)
- q_mex04_tutorial_6bf497_2_a: (no correction typed)
- q_mex04_tutorial_7e1a53_1_a: (no correction typed)
- q_mex04_tutorial_922f4f_2_a: (no correction typed)
- q_mex04_tutorial_ed5fe8_2: (no correction typed)
- q_mex23_assignment_f759df_7: (no correction typed)
- q_mex23_quiz_86d2dc_4: (no correction typed)
- q_mex32_assignment_2fb50a_15: (no correction typed)
- q_mex33_other_317f97_2: (no correction typed)
- q_mex33_other_546d6d_2: (no correction typed)
- q_phx01_ese2010_e44831_9: (no correction typed)
- q_phx01_ese2024_31de94_5_a: (no correction typed)
- q_phx01_ese2024_31de94_8: (no correction typed)
- q_phx01_ese_bf418d_4: (no correction typed)
- q_phx01_mse2013_5ca106_2_b: (no correction typed)
- q_phx01_mse2013_5ca106_3_b: (no correction typed)
- q_phx01_mse2013_5ca106_5_b_ii: (no correction typed)

## Recheck of the 174 wrong keys (tech-pm, 6 Dec 2026)

tech-pm rechecked all 174 by hand: all 174 keys are fine after all (174 checked, 0 wrong, 0 retired). Final: all 6,166 checked by a human, none retired. Verdicts: `evals/t303/out/recheck_verdicts.jsonl`. Not yet written into `kg_answer_grading` on v2-final (tech lead's call).
