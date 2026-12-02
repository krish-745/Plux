---
type: insight
date: 2026-12-01
handle: tech-pm
feeds: [1, 2, 4, 5]
links: [R-353, T036, T037, T033, T044, DQ-16, JDG-17, D012]
---
# The student survey in counts: what it says and what it changes

**Counts only.** The consent line allows answers "in totals", so no row, timestamp or free-text answer is in this file or in the repo. The raw CSV stays outside it. Counts under 5 are hidden, and rare answer mixes are not listed. The script is `evals/survey_counts.py` on `wbs/2.5-prototype-1-1`: `python evals/survey_counts.py <csv> <out.md>`.

**Caveats:** one institute, self-selected, 90 usable answers. 95 came in; 5 said no to consent and are left out. Percentages are of 90. Quote them as counts, not as proof of the whole student body.

## The sample

- **Year:** 3rd 36 (40%), 2nd 32 (36%), 1st 15 (17%), 4th 5 (6%).
- **Programme:** CSE 31, Chemical 16, AI and Data Science 10, Electronics 9, Other 8, Electrical 5. Mechanical is not a group of 5 or more.
- **CGPA band:** 8 to 9 is 35, 7 to 8 is 26, 9 or above is 12, under 6 is 6, prefer not to say is 6.
- **Backlog now:** 8 (9%).

## What students say

- **Goals:** software or IT 29 (32%), AI/ML/data 18 (20%), not decided 10 (11%), quant 7 (8%), product/consulting/MBA 7 (8%), UPSC or government 5 (6%), core engineering 5 (6%). Second goals: software 23, AI/ML 17, higher studies abroad 12.
- **Goal changes:** never 42 (47%), once 27 (30%), twice or more 21 (23%). So 53% changed at least once.
- **Held for:** 1 to 2 years 26, under 3 months 25, 3 to 12 months 18, over 2 years 18. Sure (4 or 5 of 5): 60 (67%).
- **Interest versus evidence (Q11):** the subject they like is also where they score best: 37 (41%). Not so: 21 score better elsewhere, 17 score well in nothing yet, 13 not sure. That is 42% clearly mismatched.
- **Follow interest if grades were weak (Q12):** 4 or 5 of 5 is 56 (63%).
- **Pushed towards what they were good at but didn't like (Q13):** yes 46 (51%).
- **Study hours outside class:** 0 to 2 is 25, 2 to 5 is 25, 5 to 10 is 23, 10 to 15 is 7, 15 or more is 9. So 56% study 5 hours a week or less.
- **Dropped a study plan last semester:** once 33, twice or more 29, never 27. So 69% dropped at least one.
- **Mock tests in 3 months:** none 56 (62%), 1 to 2 is 21, 6 or more is 7.
- **Done towards the goal in 3 months:** practice problems 35, a project 35, nothing yet 31 (34%), an online course 28, a club 25, a credit course 23, internship or research 18.
- **How they like to learn (pick two):** practice problems 38, notes or books 34, full lectures 30, short videos 25, projects 24, talking it through 12.
- **What they use now:** AI chat tools 70 (78%), YouTube 61 (68%), coding platforms 38, textbooks 35, seniors' notes 19, coaching 7, nothing regular 7.
- **Minor:** not interested 39, don't know the rules 25 (28%), not eligible 14 (16%), planning 6, doing 5.
- **Last open elective chosen for:** easy grading 31 (34%), haven't chosen 21, interest 10, fits my goal 9, only option 6, friends 6.
- **NPTEL or SWAYAM:** never 70 (78%), without credit 12, for credit 5.

## What it changes in PRD v2 (for the leads to decide)

1. **R-353 is met on size.** 90 usable against the target of 60. `survey_summary.pdf` still needs writing, with these counts and the 30 interviews. Owner: product lead (T036).
2. **Quant trigger in `10` has fired.** The line says to revisit Quant at Deep if the survey's quant share falls well below a quarter. It is 7 of 90 (8%) as a main goal, and 5 as a second goal. The interviews had 8 of 30.
3. **Designer trigger probably fired.** No design goal reached 5 as a main goal. Check whether the form offered a design option before reading this as low demand.
4. **Minors rules matter.** 28% don't know the rules and 16% are not eligible. This supports the minors-first priority (T033, T044).
5. **Electives are chosen for ease, not fit.** Only 9 of 90 chose by goal fit. That is the gap the planner can show.
6. **Start-stop is real** (69% dropped a plan). This backs the short-step and fresh-start design.
7. **The cohort mix differs from the survey.** In the cohort check's non-twin IVE cases (42 students), "interest ahead" is 23 and "aligned" is 11. The survey has more aligned students (41%). Reweight before DQ-16 is judged.
8. **Mismatched goal and branch (the core user) is not measured here.** The form has no goal-versus-programme cell I can show safely. Counting it needs a coarser grouping. The product lead should decide how.

## How to use it

- Profiles: build to these shares, not from rows. DQ-16 wants the marginals within range of the survey.
- Quote counts, never rows, in reports and the demo. Keep any cell under 5 as "fewer than 5".
- Not covered: Q22 (free text) and any goal-by-programme table.
