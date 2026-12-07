# Transcript rules (T043)

The plan follows the transcript in two places, kept apart on purpose. The solver picks the courses.
A study layer then splits each term's weekly minutes across them. All numbers sit in one file,
`transcript_config.py`. Scores are 0 to 1 (grade points / 10).

The grade bands, pacing values, and CGPA headroom thresholds below are planner code
constants. Published institute requirements come from the academic rules layer.

## What each field feeds

| Field | Feeds | Rule a judge can repeat |
| --- | --- | --- |
| Course grade | Study minutes and refresh steps for the courses that need it | Below 0.75: +30% minutes on each course that has it as a prerequisite, plus one 45-minute refresh step before that course. At 0.90 or more: -20% minutes, and a 15-minute check stays. In between: nothing changes. |
| CGPA | What the solver may offer | Under floor + margin (5.0 + 1.0): no term above 8 credits, and at most 2 electives a term. Above it: only the institute rules apply. |
| CGPA floor | The line the CGPA rule measures from | A named row. A student's own floor (CAL-07) replaces it through `with_floor`. |
| Backlogs (grade below 0.4) | The failed course's own minutes | +50% when it is planned again. Core backlogs are already forced back by the solver. |
| Repeats | Same as backlogs | A repeat is a backlog that has been planned again. |
| SPI (last term's grade average) | Nothing yet | Not read. Each course grade already carries its term; a per-term rule is left for T037. |

## Two edges

- A grade is a hint, never proof (PRN-01). No rule here writes skill state, evidence or a card state.
  Proof stays with quizzes and the live proof rule.
- The check on a high grade stays. A grade can shorten the time, never remove the check.

## The study-time lever (R-007, "half the study time")

It scales the weekly study budget, not the course list. Every block and step scales together, so the
order of priorities stays. Total minutes become `scale` times the old total, to the minute (largest
remainder, ties by course code). The solver's selection is untouched, so core courses stay. The
reason says what was edited. Dropping courses to fit fewer hours is a different lever (credits).

## Replan

A changed transcript or a new term gives a new study version (same chain as the plan version). Its
reason names each grade that moved, from and to, and what it did to which course (JDG-04 style).
Same snapshot and same edit give the same plan twice: integer minutes, fixed tie-breaks.

## Not built here

The admin HTTP route for the lever (lives in `engine2/`, another lane). The 3-semester simulator (T037).
