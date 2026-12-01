# T045 levels and T046 proof arms

Original offline run with 132 simulated students, three seeds, and eight weeks per pair. The paired V7 planner produced 116,187 answer events across 396 runs.

## Proof arms

Counts are first Proven crossings on student-seed-topic instances. False Proven means post-answer hidden mastery below 0.80. Checks are cumulative diagnostic quizzes through the crossing.

| Arm | Topics Proven | Mean checks | False Proven |
| --- | ---: | ---: | ---: |
| b - Plain bar + Elo | 563 | 18.80 | 0/563 (0.0%) |
| c - Fast-K bar + Elo | 1,454 | 11.51 | 47/1,454 (3.2%) |
| d - Prototype 2, original adapter | 1,142 | 3.69 | 520/1,142 (45.5%) |

Arm d used a different difficulty hash and full tag weight for every answer. See the [arm d wiring check](../../ARM_D_CHECK.md) before interpreting its original rate.

## Band settings and coverage

Coverage comes from the graph without simulation. Counts are topics with fewer than two quiz items in the band, out of 1,587 topics. Bands use the question-difficulty proxy.

| Band setting | Easy | Medium | Hard | Easy short | Medium short | Hard short |
| --- | --- | --- | --- | ---: | ---: | ---: |
| current | 4-7 | 8-11 | 12-16 | 1,351 | 1,341 | 1,323 |
| wider_hard | 4-6 | 7-10 | 11-16 | 1,414 | 1,344 | 1,279 |
| narrower_hard | 4-8 | 9-12 | 13-16 | 1,311 | 1,344 | 1,363 |

## Level grid

Each row pools all three seeds. Checks are means among crossings. Beginner has no false-rate criterion. Intermediate uses arm c and the distinct strong-pass requirement. False Advanced means hidden mastery below 0.90 at first Advanced. A dash marks an undefined mean or rate.

Variant 03 requires a separate pressure pass in any band. Variant 04e requires pressure among the hard passes. Scheduled quiz duration stands in for pressure within a 14-day window. Advanced n below 30 is too small for a reliable comparison. All 36 rows qualify for this flag (n ranges from 5 to 27).

| Bands | Passes | Hard passes | Variant | Beginner n | Checks | False | Intermediate n | Checks | False | Advanced n | Checks | False | Advanced sample |
| --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- | --- |
| current | 1 | 1 | 03 | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 21 | 14.14 | 6/21 (28.6%) | Too small |
| current | 1 | 1 | 04e | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 8 | 12.25 | 1/8 (12.5%) | Too small |
| current | 1 | 2 | 03 | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 16 | 15.06 | 5/16 (31.2%) | Too small |
| current | 1 | 2 | 04e | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 7 | 11.86 | 1/7 (14.3%) | Too small |
| current | 2 | 1 | 03 | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 21 | 14.14 | 6/21 (28.6%) | Too small |
| current | 2 | 1 | 04e | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 8 | 12.25 | 1/8 (12.5%) | Too small |
| current | 2 | 2 | 03 | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 16 | 15.06 | 5/16 (31.2%) | Too small |
| current | 2 | 2 | 04e | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 7 | 11.86 | 1/7 (14.3%) | Too small |
| current | 3 | 1 | 03 | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 21 | 14.14 | 6/21 (28.6%) | Too small |
| current | 3 | 1 | 04e | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 8 | 12.25 | 1/8 (12.5%) | Too small |
| current | 3 | 2 | 03 | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 16 | 15.06 | 5/16 (31.2%) | Too small |
| current | 3 | 2 | 04e | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 7 | 11.86 | 1/7 (14.3%) | Too small |
| wider_hard | 1 | 1 | 03 | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 27 | 13.78 | 9/27 (33.3%) | Too small |
| wider_hard | 1 | 1 | 04e | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 8 | 12.25 | 1/8 (12.5%) | Too small |
| wider_hard | 1 | 2 | 03 | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 22 | 14.36 | 8/22 (36.4%) | Too small |
| wider_hard | 1 | 2 | 04e | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 7 | 11.86 | 1/7 (14.3%) | Too small |
| wider_hard | 2 | 1 | 03 | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 27 | 13.78 | 9/27 (33.3%) | Too small |
| wider_hard | 2 | 1 | 04e | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 8 | 12.25 | 1/8 (12.5%) | Too small |
| wider_hard | 2 | 2 | 03 | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 22 | 14.36 | 8/22 (36.4%) | Too small |
| wider_hard | 2 | 2 | 04e | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 7 | 11.86 | 1/7 (14.3%) | Too small |
| wider_hard | 3 | 1 | 03 | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 27 | 13.78 | 9/27 (33.3%) | Too small |
| wider_hard | 3 | 1 | 04e | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 8 | 12.25 | 1/8 (12.5%) | Too small |
| wider_hard | 3 | 2 | 03 | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 22 | 14.36 | 8/22 (36.4%) | Too small |
| wider_hard | 3 | 2 | 04e | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 7 | 11.86 | 1/7 (14.3%) | Too small |
| narrower_hard | 1 | 1 | 03 | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 20 | 14.40 | 6/20 (30.0%) | Too small |
| narrower_hard | 1 | 1 | 04e | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 5 | 12.00 | 0/5 (0.0%) | Too small |
| narrower_hard | 1 | 2 | 03 | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 14 | 15.79 | 4/14 (28.6%) | Too small |
| narrower_hard | 1 | 2 | 04e | 12,419 | 1.61 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 5 | 12.00 | 0/5 (0.0%) | Too small |
| narrower_hard | 2 | 1 | 03 | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 20 | 14.40 | 6/20 (30.0%) | Too small |
| narrower_hard | 2 | 1 | 04e | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 5 | 12.00 | 0/5 (0.0%) | Too small |
| narrower_hard | 2 | 2 | 03 | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 14 | 15.79 | 4/14 (28.6%) | Too small |
| narrower_hard | 2 | 2 | 04e | 6,940 | 3.15 | - | 1,454 | 11.51 | 47/1,454 (3.2%) | 5 | 12.00 | 0/5 (0.0%) | Too small |
| narrower_hard | 3 | 1 | 03 | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 20 | 14.40 | 6/20 (30.0%) | Too small |
| narrower_hard | 3 | 1 | 04e | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 5 | 12.00 | 0/5 (0.0%) | Too small |
| narrower_hard | 3 | 2 | 03 | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 14 | 15.79 | 4/14 (28.6%) | Too small |
| narrower_hard | 3 | 2 | 04e | 5,672 | 4.65 | - | 1,250 | 11.28 | 39/1,250 (3.1%) | 5 | 12.00 | 0/5 (0.0%) | Too small |
