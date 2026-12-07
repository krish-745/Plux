# Founder numbers cases

The family generates 74 deterministic cases: 39 numeric and 35 multiple
choice. The multiple-choice keys are distributed A: 9, B: 9, C: 8, D: 9.
Numeric answers and choices are rounded to the nearest rupee or whole number
where appropriate, and otherwise to one decimal place. Numeric tolerances are
0.5 and 0.05 respectively. Sheets retain exact values for calculation; the
generator discards a case if its sheet disagrees with a separate formula or the
monthly cash simulation. Solutions show intermediate values to four decimal
places and use unrounded values in calculations.

Difficulty bands: easy 22, medium 26, hard 26. Raw scores and counts:
4: 6, 5: 12, 6: 4, 8: 12, 9: 8, 10: 4, 11: 2, 12: 6,
13: 18, 14: 2. Every skill has at least two cases in each band.

Skills and counts: `fnd_aarrr_funnel` 6, `fnd_bottom_up_sizing` 6,
`fnd_burn_rate_and_runway` 8,
`fnd_gross_margin` 8, `fnd_impact_vs_effort` 6, `fnd_ltv_cac_ratio` 6,
`fnd_metrics_activation` 6, `fnd_payback_period` 6, `fnd_prioritising_rice` 6,
`fnd_retention_and_cohorts` 8, `fnd_tam_sam_som` 8,
`fnd_unit_economics_cac` 6, `fnd_unit_economics_ltv` 6.

Five examples:

1. Spend 1,200 rupees to acquire 40 customers; monthly revenue per customer
   is 60 rupees. CAC is **30 rupees**.
2. Cash is 220 and the floor is 20; monthly spending is 40 and revenue is
   10, in thousands of rupees. A hire adds 10 monthly from month three.
   Net burn is 30 for two months, leaving 140 above the floor; then burn is
   40. Time to the floor is **5.5 months**.
3. A cohort starts with 1,100 subscribers; 20% churn at the start of each
   of two months, and survivors pay 11 rupees each month. The paying cohorts
   are 880 and 704, giving **17,424 rupees** in revenue.
4. Annual total market is 110,000 rupees, with 50% in the segment. A
   bottom-up estimate uses 700 buyers spending 100 rupees each. The top-down
   segment is 55,000 and the bottom-up figure is 70,000, a **15,000 rupee**
   difference.
5. Three initiatives have success probabilities 50%, 25%, 75% and success
   gains 110, 160, 80 thousand rupees; each costs 10 thousand. Their expected
   net returns are 45, 30, and 50 thousand. **Initiative 3** is best.

Verification: `kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider`
reported `41 passed in 0.82s`. The tests check item validity, independent
answers and rounding, deterministic output bytes, skill spread, formats and
score spread.

Commit: `bank: round founder numbers cases (tech-1)`.

## Founder judgement MCQs

The family has 48 hand-authored items: 12 on customer interviews, 12 on
choosing a beachhead, 12 on prioritisation, and 12 on problem framing. The
prioritisation set includes six RICE comparisons and six mandatory-constraint
decisions. RICE keys are computed from the inputs and independently checked
using integer cross-products; cases with a disagreement are omitted.

There are 16 items in each difficulty band. Raw score counts are 4: 5, 5: 3,
6: 5, 7: 3, 8: 5, 9: 3, 10: 5, 11: 3, 12: 5, 13: 4, 14: 4,
15: 3. Keys A, B, C and D each occur 12 times. Every tested founder skill has
at least two items per band; sources are attributed and anchors are paraphrases.

`kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider`:
`44 passed in 0.81s`. The required 10% human sample review has not yet been
performed. Source pages were not accessed during this offline task.
