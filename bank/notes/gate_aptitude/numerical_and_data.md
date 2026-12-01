---
id: note_gate_aptitude_numerical_and_data
title: Numerical Aptitude and Data Interpretation
graph: cs
covers:
  - skill: x_fractions_and_percentages
    w: 0.35
  - skill: x_numerical_aptitude
    w: 0.35
  - skill: x_data_interpretation
    w: 0.30
sources:
  - title: OpenStax College Algebra — Proportions and Functions
    url: https://openstax.org/details/books/college-algebra-2e
    licence: CC BY 4.0
  - title: GATE General Aptitude — Quantitative Aptitude Reference
    url: https://gate2025.iitr.ac.in/
    licence: "Official syllabus: cited, not quoted"
---

Numerical aptitude and data interpretation questions test clean arithmetic setup under time pressure rather than advanced formulas. Most errors happen when you take a percentage of the wrong base or confuse a relative share with an absolute total.

## 1. Track the base in every percentage step

A percentage has no meaning without its denominator:

- **Percentage change** from `old` to `new` is `(new - old) / old × 100`. Never divide by `new`.
- **Successive percentage changes do not add.** Increasing by `20%` and then decreasing by `20%` multiplies by `1.20 × 0.80 = 0.96`, a net **4% decrease**, not `0%`.
- **Percentage points vs. percent.** Moving from `10%` to `15%` is an increase of `5` percentage points, which is a `50%` relative increase (`5 / 10 = 0.50`).

## 2. Use ratios and weighted averages cleanly

When two quantities stand in ratio `a : b`, write them as `ak` and `bk` so totals become `(a + b)k` right away.

- **Weighted average.** If Group 1 has size `n1` and mean `m1`, and Group 2 has size `n2` and mean `m2`, the combined mean is `(n1 * m1 + n2 * m2) / (n1 + n2)`. Averaging `(m1 + m2) / 2` works **only** when `n1 = n2`.
- **Rates and work.** Combine speeds or rates, not times. If Pipe A fills a tank in `4` hours (`1/4` tank per hour) and Pipe B fills it in `6` hours (`1/6` tank per hour), together they fill `1/4 + 1/6 = 5/12` tank per hour, taking `12/5 = 2.4` hours.

## 3. Reading described tables and charts accurately

When a problem describes a table or chart in words, check three traps before computing:

1. **Units and scale:** Note whether figures are counts, thousands, or percentages of a row vs. percentages of a column.
2. **Absolute vs. share:** A department whose budget share drops from `40%` to `35%` still receives **more money** if the total budget doubles (`0.40 × 100 = 40` vs. `0.35 × 200 = 70`).
3. **Missing denominator:** A pie chart showing category shares lets you compare ratios between categories, **not** absolute totals, unless at least one absolute figure or the total sum is given.

## Worked example

**Problem:** A table described in a report summarises quarterly support tickets across two channels:
- Q1: Email had `400` tickets (`62.5%` resolved within 24 hours); Chat had `600` tickets (`80%` resolved within 24 hours).
- Q2: Total tickets rose by `20%` overall, while Email's share of total tickets remained `40%`, and `75%` of Q2 Email tickets were resolved within 24 hours.

Find: (1) the overall 24-hour resolution rate in Q1, and (2) the number of Q2 Email tickets resolved within 24 hours.

**Solution:**
1. **Q1 overall rate (weighted average):**
   - Total Q1 tickets = `400 + 600 = 1,000`.
   - Resolved in Q1 = `400 × 0.625 + 600 × 0.80 = 250 + 480 = 730`.
   - Overall Q1 resolution rate = `730 / 1,000 = 73%`. (Note: an unweighted average of `62.5%` and `80%` would wrongly give `71.25%`.)
2. **Q2 Email tickets resolved:**
   - Total Q2 tickets = `1,000 × 1.20 = 1,200`.
   - Q2 Email tickets = `40%` of `1,200 = 480`.
   - Resolved Q2 Email tickets = `480 × 0.75 = 360`.

## Check yourself

1. A price drops by `25%` during a sale. By what percentage must the sale price rise to return to the original price?
2. A store's online share fell from `50%` to `40%` of total sales while total sales grew from `200` units to `300` units. Did online units rise or fall, and by how many?
3. Class A (`20` students) averages `70` marks and Class B (`30` students) averages `80` marks. What is the combined average?

### Answers

1. **33.33% (`1/3`)** — moving from `0.75P` back to `P` adds `0.25P` on a base of `0.75P`, so `0.25 / 0.75 = 1/3`.
2. **Rose by 20 units** — `50%` of `200 = 100` units vs. `40%` of `300 = 120` units.
3. **76 marks** — `(20 × 70 + 30 × 80) / 50 = (1,400 + 2,400) / 50 = 76`.
