# Econ graph coverage (BS in Economics)

Generated 2026-11-18 from kg/econ/econ/out/coverage.json and graph.json, and the taggers' `missing` notes in
work/econ/05_tag/out/. Rebuild with `build.py --graph econ`, then run `python work/econ/coverage_md.py <date>`.

## Summary

- 44 econ courses (21 core, 23 electives), 1081 leaf skills. First year and the HSS/IDE pool are in kg/common and not counted here.
- 860 questions and 461 notes linked to econ courses.
- Material exists only for semesters 3 and 4, plus a few game-theory papers for HSX53. Semesters 5 to 8 are syllabus-only.
- 9 of 18 core courses with a tree have material.
- Old 3-digit HS codes, M.Tech/Ph.D. papers and HSS-pool files were left out on purpose (user, 2026-11-18).

## Gold sheet

30 items of econ's own material (20 notes, 8 of them merged or split chunks, and 10 questions), drawn by
`FUNDA_GRAPH=econ uv run pipeline/gold_sample.py` (seed 15) into work/econ/gold/gold_sample.csv. Bar: 27 of 30 with the
first skill right.

- First pass (Claude, 2026-11-18): 27 of 30, meeting the bar. Misses: a one-sample mean-test note tagged first to the
  two-sample t-test, a variance-interval note tagged first to the mean interval, and a general poverty intro tagged first
  to the headcount ratio. Boundaries: 19 of 20 notes are one coherent topic (a consumer-theory note starts mid-derivation
  on inferior goods before the budget line). Judged sheet: work/econ/gold/gold_sample_claude_judged.csv.
- tech-1's hand check is still open.

## Courses

| Course | Name | Sem | Type | Questions | Notes | Skills | No question | No note |
|---|---|---|---|---|---|---|---|---|
| HSX35 | Mathematical Statistics | 3 | Core | 183 | 85 | 40 | 17 | 6 |
| HSX36 | Fundamentals of Economics | 3 | Core | 38 | 33 | 42 | 5 | 15 |
| HSX37 | Multivariate Analysis and Introductory Econometrics | 3 | Core | 37 | 47 | 30 | 16 | 14 |
| HSX38 | History of Economic Thought | 3 | Core | 25 | 99 | 30 | 11 | 1 |
| HSX39 | Probability and Stochastic Processes | 3 | Core | 6 | 0 | 30 | 21 | 29 |
| HSX40 | Growth and Development | 4 | Core | 82 | 87 | 42 | 12 | 11 |
| HSX41 | Microeconomic Theory | 4 | Core | 296 | 36 | 40 | 10 | 17 |
| HSX42 | Macroeconomic Theory | 4 | Core | 127 | 52 | 36 | 10 | 11 |
| HSX43 | Econometrics -I | 4 | Core | 38 | 22 | 38 | 27 | 22 |
| HSX44 | Econometrics - II | 5 | Core | 0 | 0 | 31 | 31 | 31 |
| HSX45 | Mathematical Economics | 5 | Core | 0 | 0 | 29 | 29 | 29 |
| HSX46 | International Trade and Investment | 5 | Core | 0 | 0 | 34 | 34 | 34 |
| HSX47 | Debates in Indian Economy | 5 | Core | 0 | 0 | 32 | 32 | 32 |
| HSX48 | Categorical Data Analysis | 6 | Core | 0 | 0 | 25 | 25 | 25 |
| HSX49 | Environmental Economics | 6 | Core | 0 | 0 | 26 | 26 | 26 |
| HSX50 | Critical Economic Reading and Seminar | 6 | Core | 0 | 0 | 35 | 35 | 35 |
| HSX51 | Indian Financial System | 6 | Core | 0 | 0 | 36 | 36 | 36 |
| HSX52 | Health Economics | 6 | Core | 0 | 0 | 29 | 29 | 29 |
| HSX65 | Summer Internship | 7 | Core | 0 | 0 | 0 | 0 | 0 |
| HSX66 | Project - I | 7 | Core | 0 | 0 | 0 | 0 | 0 |
| HSX78 | Project - II | 8 | Core | 0 | 0 | 0 | 0 | 0 |
| HSX53 | Game Theory | 7 | DE | 28 | 0 | 27 | 13 | 27 |
| HSX54 | Energy Economics | 7 | DE | 0 | 0 | 26 | 26 | 26 |
| HSX55 | Labour Economics | 7 | DE | 0 | 0 | 30 | 30 | 30 |
| HSX56 | Business Law and Economics | 7 | DE | 0 | 0 | 33 | 33 | 33 |
| HSX57 | Advanced Macroeconomics | 7 | DE | 0 | 0 | 24 | 24 | 24 |
| HSX58 | Financial Analytics | 7 | DE | 0 | 0 | 29 | 29 | 29 |
| HSX59 | Behavioural Economics and Finance | 7 | DE | 0 | 0 | 35 | 35 | 35 |
| HSX60 | Programming/Coding | 7 | DE | 0 | 0 | 0 | 0 | 0 |
| HSX61 | Corporate Finance | 7 | DE | 0 | 0 | 39 | 39 | 39 |
| HSX62 | Programming/Coding | 7 | DE | 0 | 0 | 0 | 0 | 0 |
| HSX63 | HR Analytics | 7 | DE | 0 | 0 | 34 | 34 | 34 |
| HSX64 | Big Data Analytics | 7 | DE | 0 | 0 | 19 | 19 | 19 |
| HSX67 | Institutional Economics | 8 | DE | 0 | 0 | 24 | 24 | 24 |
| HSX68 | Public Finance and Policy | 8 | DE | 0 | 0 | 33 | 33 | 33 |
| HSX69 | Agrarian Economics | 8 | DE | 0 | 0 | 0 | 0 | 0 |
| HSX70 | Political Economy and Development | 8 | DE | 0 | 0 | 0 | 0 | 0 |
| HSX71 | Mechanism Design | 8 | DE | 0 | 0 | 30 | 30 | 30 |
| HSX72 | Financial Market and Derivative | 8 | DE | 0 | 0 | 31 | 31 | 31 |
| HSX73 | Wealth Management | 8 | DE | 0 | 0 | 30 | 30 | 30 |
| HSX74 | Artificial Intelligence | 8 | DE | 0 | 0 | 0 | 0 | 0 |
| HSX75 | Statistical Decision Theory | 8 | DE | 0 | 0 | 0 | 0 | 0 |
| HSX76 | Algorithm with Lab | 8 | DE | 0 | 0 | 0 | 0 | 0 |
| HSX77 | Machine Learning & DS | 8 | DE | 0 | 0 | 32 | 32 | 32 |

## Concepts the material teaches that no skill covers

The taggers named these when no skill fitted (`missing`). They are the first candidates for new L3s.

Most affected courses:
- HSX38: 178 notes or questions
- HSX41: 121 notes or questions
- HSX42: 106 notes or questions
- HSX40: 105 notes or questions
- HSX35: 93 notes or questions
- HSX43: 70 notes or questions
- HSX37: 67 notes or questions
- HSX36: 51 notes or questions
- HSX53: 13 notes or questions

Most frequent concepts (course: concept (count)):
- HSX40: basic needs approach to poverty (3)
- HSX40: endogenous growth (3)
- HSX40: gender inequality index (3)
- HSX35: moment generating function (2)
- HSX35: moment generating functions (2)
- HSX35: covariance and correlation (2)
- HSX35: jacobian method for bivariate transformations (2)
- HSX35: p-value of a z test (2)
- HSX37: univariate normal density and 68-95-99.7 rule (2)
- HSX37: standardizing a normal variable to z (2)
- HSX37: standard normal cdf table lookup (2)
- HSX37: probability between two z values; symmetry 2f(a)-1 (2)
- HSX37: z-score word problems (cutoffs, poverty share) (2)
- HSX37: normal approximation to binomial, worked comparison (2)
- HSX38: comparative advantage and free trade (2)
- HSX38: infant-industry protection and productive power (2)
- HSX38: time-preference theory of interest (2)
- HSX42: hicks, harrod and solow neutral technical progress (2)
- HSX35: arithmetic, geometric and harmonic means of two numbers (2)
- HSX41: cost minimisation: mrts equals input price ratio (2)
- HSX41: short-run versus long-run elasticity of labour demand (2)
- HSX41: textbook exercise, text not in file (2)
- HSX41: short-run versus long-run cost comparison (2)
- HSX41: marginal rate of technical substitution (2)
- HSX42: investment decision: pdv of earnings against upfront cost (2)
