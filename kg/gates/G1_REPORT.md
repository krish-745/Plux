# G1 shape gate

Read-only checks of every question and stem. Stems may have no format; objective questions without an answer fail their applicable answer checks. Counts overlap across rules. `needs_figure` marks text that appears to depend on missing visual context; matching is heuristic and requires human review. Images are recognised as Markdown, HTML or data URLs; inline tables as Markdown or HTML. A referenced parent stem must exist and contain text.

| Graph | Source | Total | Pass | Fail | schema | mcq_options | mcq_key | msq_key | numeric_answer | needs_figure | answer_in_text |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| common | assignment | 175 | 14 | 161 | 0 | 0 | 0 | 0 | 157 | 127 | 9 |
| common | derived | 727 | 723 | 4 | 0 | 0 | 0 | 0 | 0 | 4 | 0 |
| common | pyq | 1378 | 423 | 955 | 0 | 385 | 233 | 8 | 259 | 413 | 86 |
| common | tutorial | 183 | 78 | 105 | 0 | 0 | 0 | 0 | 30 | 77 | 28 |
| common | unspecified | 185 | 100 | 85 | 0 | 0 | 0 | 0 | 0 | 85 | 0 |
| cs | derived | 908 | 905 | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 0 |
| cs | generated | 1001 | 1001 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| cs | pyq | 838 | 584 | 254 | 0 | 128 | 62 | 3 | 85 | 36 | 30 |
| cs | unspecified | 145 | 144 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| design | generated | 299 | 297 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| econ | assignment | 347 | 112 | 235 | 0 | 0 | 0 | 0 | 32 | 53 | 226 |
| econ | pyq | 386 | 282 | 104 | 0 | 60 | 55 | 1 | 22 | 16 | 16 |
| econ | tutorial | 142 | 111 | 31 | 0 | 0 | 0 | 0 | 8 | 20 | 4 |
| econ | unspecified | 154 | 144 | 10 | 6 | 0 | 0 | 0 | 0 | 4 | 0 |
| founder | generated | 122 | 122 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| me | assignment | 234 | 101 | 133 | 0 | 0 | 0 | 0 | 77 | 69 | 8 |
| me | pyq | 666 | 229 | 437 | 0 | 16 | 11 | 1 | 268 | 244 | 49 |
| me | tutorial | 182 | 72 | 110 | 0 | 0 | 0 | 0 | 61 | 85 | 27 |
| me | unspecified | 103 | 89 | 14 | 0 | 0 | 0 | 0 | 0 | 14 | 0 |

## Examples

### schema

- econ/unspecified: `q_hsx35_ese2024_59456a_s5`
- econ/unspecified: `q_hsx35_ese2024_59456a_s8`
- econ/unspecified: `q_hsx37_quiz_01724d_s16`
- econ/unspecified: `q_hsx41_assignment2005_8a01aa_s1`
- econ/unspecified: `q_hsx42_mse2026_4c9cbd_s2`
- econ/unspecified: `q_hsx42_mse2026_4c9cbd_s3`

### mcq_options

- common/pyq: `q_csx02_ese2018_9bc2fd_1_a`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_b`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_c`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_d`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_e`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_f`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_g`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_h`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_i`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_j`

### mcq_key

- common/pyq: `q_csx02_ese2018_9bc2fd_1_c`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_e`
- common/pyq: `q_csx02_ese2018_9bc2fd_1_o`
- common/pyq: `q_csx02_ese2024_cf66a9_1`
- common/pyq: `q_csx02_ese2024_cf66a9_2`
- common/pyq: `q_csx02_ese2024_cf66a9_3`
- common/pyq: `q_csx02_ese2024_cf66a9_4`
- common/pyq: `q_csx02_ese2024_cf66a9_5`
- common/pyq: `q_csx02_ese2024_cf66a9_6`
- common/pyq: `q_csx02_ese2024_cf66a9_7`

### msq_key

- common/pyq: `q_csx03_quiz2011_434010_a3`
- common/pyq: `q_csx03_quiz2011_434010_a36`
- common/pyq: `q_csx17_quiz_e251b3_10`
- common/pyq: `q_csx17_quiz_e251b3_7`
- common/pyq: `q_mex03_quiz_e8bb33_19`
- common/pyq: `q_mex03_quiz_e8bb33_33`
- common/pyq: `q_mex03_quiz_e8bb33_6`
- common/pyq: `q_mex03_quiz_f24281_19`
- cs/pyq: `q_csx11_mse_950b79_a2`
- cs/pyq: `q_csx11_mse_950b79_a4`

### numeric_answer

- common/assignment: `q_eex02_assignment_1e23c5_2`
- common/assignment: `q_eex02_assignment_1e23c5_3`
- common/assignment: `q_eex02_assignment_1e23c5_6`
- common/assignment: `q_eex02_assignment_1e23c5_7`
- common/assignment: `q_eex02_assignment_1e23c5_8`
- common/assignment: `q_eex02_assignment_2ee655_1`
- common/assignment: `q_eex02_assignment_2ee655_2`
- common/assignment: `q_eex02_assignment_2ee655_3`
- common/assignment: `q_eex02_assignment_2ee655_4`
- common/assignment: `q_eex02_assignment_2ee655_6`

### needs_figure

- common/assignment: `q_mex04_assignment_53ea14_2_1`
- common/assignment: `q_mex04_assignment_53ea14_2_10`
- common/assignment: `q_mex04_assignment_53ea14_2_100`
- common/assignment: `q_mex04_assignment_53ea14_2_101`
- common/assignment: `q_mex04_assignment_53ea14_2_102`
- common/assignment: `q_mex04_assignment_53ea14_2_103`
- common/assignment: `q_mex04_assignment_53ea14_2_104`
- common/assignment: `q_mex04_assignment_53ea14_2_105`
- common/assignment: `q_mex04_assignment_53ea14_2_106`
- common/assignment: `q_mex04_assignment_53ea14_2_108`

### answer_in_text

- common/assignment: `q_eex02_assignment_1e23c5_6`
- common/assignment: `q_eex02_assignment_1e23c5_7`
- common/assignment: `q_eex02_assignment_1e23c5_8`
- common/assignment: `q_eex02_assignment_aa7906_1`
- common/assignment: `q_eex02_assignment_aa7906_2`
- common/assignment: `q_eex02_assignment_aa7906_3`
- common/assignment: `q_eex02_assignment_aa7906_4`
- common/assignment: `q_eex02_assignment_aa7906_8`
- common/assignment: `q_mex04_assignment_53ea14_2_10`
- common/pyq: `q_cex01_other_2c9633_7`

## Verification

Test: `kb/.venv/Scripts/python.exe -m pytest -q kg/gates bank/test_common.py -p no:cacheprovider` (7 passed). Commit: `kg: add G1 shape gate (tech-1)`.
