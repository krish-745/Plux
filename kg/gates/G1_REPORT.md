# G1 shape gate

Read-only checks of every question and stem. Stems may have no format; objective questions without an answer fail their applicable answer checks. Counts overlap across rules. `needs_figure` marks text that appears to depend on missing visual context; matching is heuristic and requires human review. Images are recognised as Markdown, HTML or data URLs; inline tables as Markdown or HTML. A referenced parent stem must exist and contain text.

| Graph | Source | Total | Pass | Fail | schema | mcq_options | mcq_key | msq_key | numeric_answer | needs_figure | answer_in_text |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| common | assignment | 175 | 14 | 161 | 0 | 0 | 0 | 0 | 157 | 128 | 0 |
| common | derived | 727 | 723 | 4 | 0 | 0 | 0 | 0 | 0 | 4 | 0 |
| common | generated | 668 | 668 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| common | pyq | 1378 | 642 | 736 | 0 | 251 | 174 | 8 | 202 | 408 | 0 |
| common | tutorial | 183 | 84 | 99 | 0 | 0 | 0 | 0 | 30 | 77 | 0 |
| common | unspecified | 185 | 100 | 85 | 0 | 0 | 0 | 0 | 0 | 85 | 0 |
| cs | derived | 908 | 905 | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 0 |
| cs | generated | 7863 | 7862 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| cs | pyq | 838 | 741 | 97 | 0 | 64 | 41 | 0 | 22 | 13 | 0 |
| cs | unspecified | 145 | 144 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| design | generated | 620 | 619 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| econ | assignment | 347 | 304 | 43 | 0 | 0 | 0 | 0 | 32 | 11 | 0 |
| econ | generated | 261 | 261 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| econ | pyq | 386 | 292 | 94 | 0 | 58 | 54 | 1 | 22 | 16 | 0 |
| econ | tutorial | 142 | 114 | 28 | 0 | 0 | 0 | 0 | 8 | 20 | 0 |
| econ | unspecified | 154 | 144 | 10 | 6 | 0 | 0 | 0 | 0 | 4 | 0 |
| founder | generated | 542 | 542 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| me | assignment | 234 | 101 | 133 | 0 | 0 | 0 | 0 | 77 | 69 | 0 |
| me | generated | 270 | 270 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| me | pyq | 666 | 240 | 426 | 0 | 16 | 11 | 0 | 268 | 233 | 0 |
| me | tutorial | 182 | 78 | 104 | 0 | 0 | 0 | 0 | 61 | 82 | 0 |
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
- common/pyq: `q_csx02_ese2024_cf66a9_2`
- common/pyq: `q_csx02_ese2024_cf66a9_3`
- common/pyq: `q_csx02_ese2024_cf66a9_4`
- common/pyq: `q_csx02_ese2024_cf66a9_5`
- common/pyq: `q_csx02_ese2024_cf66a9_7`
- common/pyq: `q_csx02_ese_311ef0_11`
- common/pyq: `q_csx02_ese_311ef0_1_a`

### msq_key

- common/pyq: `q_csx03_quiz2011_434010_a3`
- common/pyq: `q_csx03_quiz2011_434010_a36`
- common/pyq: `q_csx17_quiz_e251b3_10`
- common/pyq: `q_csx17_quiz_e251b3_7`
- common/pyq: `q_mex03_quiz_e8bb33_19`
- common/pyq: `q_mex03_quiz_e8bb33_33`
- common/pyq: `q_mex03_quiz_e8bb33_6`
- common/pyq: `q_mex03_quiz_f24281_19`
- econ/pyq: `q_hsx41_quiz_83962b_9`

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

- common/assignment: `q_eex02_assignment_1e23c5_6`
- common/assignment: `q_mex04_assignment_53ea14_2_1`
- common/assignment: `q_mex04_assignment_53ea14_2_10`
- common/assignment: `q_mex04_assignment_53ea14_2_100`
- common/assignment: `q_mex04_assignment_53ea14_2_101`
- common/assignment: `q_mex04_assignment_53ea14_2_102`
- common/assignment: `q_mex04_assignment_53ea14_2_103`
- common/assignment: `q_mex04_assignment_53ea14_2_104`
- common/assignment: `q_mex04_assignment_53ea14_2_105`
- common/assignment: `q_mex04_assignment_53ea14_2_106`

### answer_in_text


No failures.

## Verification

Test: `kb/.venv/Scripts/python.exe -m pytest -q kg/gates bank/test_common.py -p no:cacheprovider` (7 passed). Commit: `kg: add G1 shape gate (tech-1)`.
