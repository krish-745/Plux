# Survey and data-quality fact sheet

Rules: aggregates only. Cells under 5 are hidden ("fewer than 5"). Survey shares use the I-508 denominator (92 included) unless n says otherwise. Data-quality rates are check counts, not respondent cells.
Abbreviations: I-508 = ops/insights/I-508-student-survey-counts.md; SS = evals/survey/survey_summary.pdf; SI = evals/survey/survey_impact.pdf; RvS = evals/survey/real_vs_synthetic.py; F = pitch/deck/research/facts.md; I-404 = ops/insights/I-404-cse-data-quality.md.

## Set 1. Sample and consent (big numbers)
- Submissions received | n=97 | I-508:10; SS p.1
- Included after consent | n=92 | I-508:11; SS p.1
- Excluded for lack of consent | n=97 | I-508:12; SS p.1
- Included share of submissions (92 of 97, computed) | n=97 | I-508:10-11
- Interviews run (same study, separate sample) | n=30 | SS p.3; evals/survey/summary.py:35

## Set 2. Study pain points, ranked by share of included (bar chart)
- Dropped a study plan last semester, once or more: 64 (70%) | n=92 | I-508:121 (Q15); SI p.1
- Main goal changed at least once: 49 (53%) | n=92 | I-508:83 (Q9); SS p.2
- Pushed towards a strength outside their interests: 48 (52%) | n=92 (90 answered) | I-508:110 (Q13)
- Interest does not match strongest grades (scores better elsewhere or no strong subject): 39 (42%) | n=92 | I-508:97 (Q11); SI p.1
- No action toward goal in last 3 months: 33 (36%) | n=92 | I-508:88 (Q10)
- Unsure of minor rules: 26 (28%) | n=92 | I-508:140 (Q18); SS p.3
- No mock tests or timed sets in last 3 months: 58 (63%) | n=92 | I-508:126 (Q16); SS p.2
- Study 0 to 2 hours a week outside class: 25 (27%) | n=92 | I-508:114 (Q14)
- Chose last open elective for easy grading: 33 (36%) | n=92 | I-508:147 (Q19)
- Chose last open elective for goal fit: 9 (10%) | n=92 | I-508:147 (Q19); SS p.3
- Would follow interest despite weak grades (4 or 5 of 5): 57 (62%) | n=92 | I-508:103 (Q12); SS p.2
- Confident in main goal (4 or 5 of 5): 61 (66%) | n=92 (88 answered) | I-508:76 (Q8)

## Set 3. Study tools and methods (horizontal bars, multi-select)
- Tools used to study (Q21): AI chat 72 (78%); YouTube 63 (68%); coding or practice platforms 39 (42%); textbooks 36 (39%); seniors' notes 20 (22%); nothing regular 7 (8%); coaching 7 (8%) | n=92 | I-508:161; SS p.3
- Preferred learning formats (Q17): practice problems 39 (42%); notes or books 36 (39%); full lectures 31 (34%); short videos 25 (27%); projects 24 (26%); talking it through 12 (13%) | n=92 | I-508:132; SS p.2
- Actions toward goal, last 3 months (Q10): practice problems 36 (39%); project 35 (38%); online course 28 (30%); club or competition 25 (27%); credit course 23 (25%); internship or research 18 (20%) | n=92 | I-508:88
- Online course (Q20): never 72 (78%); without credit 12 (13%); for credit 5 (5%) | n=92 | I-508:156; SS p.3
- Weekly study outside class (Q14): 2 to 5 h 25 (27%); 0 to 2 h 25 (27%); 5 to 10 h 25 (27%); 10 to 15 h 7 (8%); 15 h or more 9 (10%) | n=92 | I-508:114; SS p.2

## Set 4. Who answered (profile mix, bar chart)
- Year of study (Q1): third 36 (39%); second 33 (36%); first 15 (16%); fourth 6 (7%) | n=92 | I-508:20
- Programme (Q2): CSE 31 (34%); chemical 17 (18%); AI and data science 10 (11%); other 9 (10%); electronics 9 (10%); electrical 5 (5%) | n=92 | I-508:27; SS p.1
- CGPA band (Q3): 8 to 9 36 (39%); 7 to 8 27 (29%); 9 or above 12 (13%); prefer not to say 6 (7%); under 6 6 (7%) | n=92 | I-508:36
- Current backlog (Q4): yes 8 (9%); no 82 (89%) | n=90 answered | I-508:44
- Main goal (Q5): software or IT 29 (32%); AI, ML or data 19 (21%); undecided 10 (11%); quant or finance 7 (8%); product, consulting or MBA 7 (8%); civil services or government 5 (5%); core engineering 5 (5%); other goals suppressed | n=92 | I-508:49; SS p.1
- Quant or finance as main goal, interview mention: 8 of 30 (27%) | n=30 | SS p.3; evals/survey/summary.py:36
- Software or IT as main goal, interview mention: 12 of 30 (40%) | n=30 | SS p.3; evals/survey/summary.py:36
- Time with current goal (Q7): 1 to 2 years 26 (28%); under 3 months 26 (28%); over 2 years 19 (21%); 3 to 12 months 18 (20%) | n=92 (89 answered) | I-508:70; SS p.2
- Interest and strongest subject (Q11): same subject 38 (41%); scores better elsewhere 22 (24%); scores well in nothing yet 17 (18%); unsure 13 (14%) | n=92 | I-508:97

## Set 5. Real survey vs synthetic dev cohort (diverging bars, delta in pp)
Real share = count / 92. Synthetic share = count / 124. Delta = synthetic minus real. Synthetic cells under 5 are hidden.
- Goal never changed (Q9): real 47%; synthetic 86%; delta +40 pp | n=92 real, 124 synthetic | RvS:23; handoff 2026-12-03 says +40
- Changed goal once (Q9): real 29%; synthetic 11%; delta -19 pp | n=92 / 124 | RvS:23
- Changed goal twice or more (Q9): real 24%; synthetic fewer than 5; delta hidden | n=92 / 124 | RvS:23
- CGPA 8 to 9: real 39%; synthetic 7%; delta -32 pp | n=92 / 124 | RvS:19
- CGPA 7 to 8: real 29%; synthetic 40%; delta +11 pp | n=92 / 124 | RvS:19
- CGPA 9 or above: real 13%; synthetic fewer than 5; delta hidden | n=92 / 124 | RvS:19
- CGPA not given: real 7%; synthetic 23%; delta +16 pp | n=92 / 124 | RvS:19
- Study 0 to 2 h a week: real 27%; synthetic 5%; delta -22 pp | n=92 / 124 | RvS:21
- Study 2 to 5 h a week: real 27%; synthetic 48%; delta +21 pp | n=92 / 124 | RvS:21
- Study 5 to 10 h a week: real 27%; synthetic 39%; delta +12 pp | n=92 / 124 | RvS:21
- Study 15 h or more a week: real 10%; synthetic 0 shown as fewer than 5; delta hidden | n=92 / 124 | RvS:21
- First year: real 16%; synthetic 7%; delta -9 pp | n=92 / 124 | RvS:13
- Fourth year or later: real 7%; synthetic 16%; delta +10 pp | n=92 / 124 | RvS:13
- Chemical programme: real 18%; synthetic 10%; delta -9 pp | n=92 / 124 | RvS:14
- Other branches: real 10%; synthetic 20%; delta +10 pp | n=92 / 124 | RvS:14
- Main goal undecided: real 11%; synthetic fewer than 5; delta hidden | n=92 / 124 | RvS:16
- Main goal quant or finance: real 8%; synthetic 13%; delta +5 pp | n=92 / 124 | RvS:16
- Main goal software or IT: real 32%; synthetic 27%; delta -4 pp | n=92 / 124 | RvS:16
- Has a backlog: real 9%; synthetic fewer than 5; delta hidden | n=92 / 124 | RvS:24
- Synthetic profile count (other source): 169 profiles, 23 with goal change | n=169 | F:135; F:357

## Set 6. Data quality by check (latest figures, bar chart per group)
- Question keys: blind-solver check passed 99.5% (2,449 of 2,461) | n=2,461 | F:420
- Question keys: independent key check passed 99.0% (16,973 of 17,147) | n=17,147 | F:420
- Question keys: read by a person 34.9% (5,992 of 17,147) | n=17,147 | F:420
- Past-paper keys verified 96.9% (1,218 of 1,257) | n=1,257 | F:420
- No exact duplicate question 99.6% (17,081 of 17,147) | n=17,147 | F:420
- Reworded copies caught 70.0% (7 of 10) | n=10 | F:420
- Question has a hint 99.1% (16,994 of 17,147); stored answer present 86.6% (14,851 of 17,147) | n=17,147 | F:420
- Goal units with practice 98.1% (1,727 of 1,760) | n=1,760 | F:420
- Course credits 100% (132 of 132); study notes 81.8% (108 of 132); topic tree 86.4% (114 of 132); learning objectives 0% (0 of 132) | n=132 | F:421
- Skill prerequisite links 100% (200 of 200); skill tags 100% (20 of 20); right skill in top 5 90.5% (42 queries) | n=200 / 20 / 42 | F:421
- Profiles with edge cases 100% (72 of 72); edge cases with 2 or more profiles 60.0% (42 of 70) | n=72 / 70 | F:421
- Notes cite a real page above 99.9% (7,051 of 7,052); right note in top 5 85.7% (42 queries); OCR word F1 97.5% (25 pages) | n=7,052 / 42 / 25 | F:421
- Weak spots to name in Q&A: learning objectives 0%, reworded copies 7 of 10, edge cases with 2 or more profiles 60% | n=132 / 10 / 70 | F:422
- Release checks DQ-01 to DQ-16: PASS, PARTIAL or FAIL, computed at run time; no stored numbers | n/a | evals/data_quality.py:405-420
- Course and catalogue coverage, CSE only (Nov 13, baseline): core leaves tested 59%, noted 30%; electives tested 9%, noted 3% | n=937 core / 737 elective leaves | I-404:24-25
- Core courses with no notes: 11 of 28; with no questions: 6 of 28 | n=28 | I-404:24
- Electives with no notes: 32 of 33; with no questions: 25 of 33 | n=33 | I-404:25
- Source files by type: 120 exam papers, 88 notes, 12 tutorials, 7 assignments | n=227 | I-404:60
- Questions by origin: 1,740 past-paper, 1,550 model-written, 102 tutorial, 41 assignment | n=3,433 | I-404:61
- Notes and questions human-checked at baseline: none (all proposed) | n=1,586 notes, 3,433 questions | I-404:16, 61

## Conflicts and drift (do not chart without a decision)
- CONFLICT synthetic cohort size: 124 in RvS:1, RvS:8 and the 2026-12-03 handoff; 169 profiles in F:135 and F:357; 132 dev, 144 visible, 30 held out, 162 total in F:328. Pick one before slide use.
- CONFLICT RvS labels: RvS:16 lists higher studies, startup and design as main-goal (Q5) cells, but I-508 Q5 (line 49) does not carry them; startup (5) and higher studies (12) are Q6 values (I-508:59). Design is suppressed. Relabel or drop before using RvS:16.
- CONFLICT "aligned" meaning: SI p.2 and p.3 show 38 of 92 "aligned" from Q11 ("same subject"), but PRD v2 "Aligned" is a course-coverage band (60% or more). Different measures; do not chart them together.
- DRIFT data-quality series: F:114-128 (14% to 75% machine-checked, 62 releases) is marked superseded at F:419; do not chart it. The 74.5% figure measures a different thing from the 99.0% key check above.
- DRIFT scope: I-404 (Nov 13) covers CSE only, 61 courses, 1,586 notes and 3,433 questions, none checked; F:421 covers 132 courses across programmes. Label the scope on any slide.
- DRIFT human checks: I-404:16 says no question was human-checked (Nov 13); F:420 says 34.9% of keys were read by a person (later). Both true at their dates; cite the later one.
- SMALL CELLS: survey counts of 1 to 4 are suppressed in I-508 and RvS. DQ rates with counts of 0 to 4 (learning objectives 0 of 132) are not respondent cells and are kept; hide them if the deck rule is stricter.
- NOT A CONFLICT: goal changed (Q9) 49 of 92 real, and 23 of 169 synthetic (F:357), and 17 of 124 (RvS) give the same rate near 14% for synthetic.
