# Brief for the data-search agent: real student data to test every mastery signal

You are searching the web for **public datasets of real students** that we can replay through our mastery rules.
No single dataset will have every signal we need, so the goal is a **set of 3 or 4 datasets that together cover
them**, each testing a different group of signals. Return a ranked list and a recommended set, in the format in
section 9.

You only search and report. Do not download large files, sign up for accounts, fill in forms, or paste anything from
this repo into a website or search box.

## 1. What we are testing

A study app gives university students practice questions one topic at a time. After each answer, a mastery rule
updates a score for that student and topic. The topic is marked **Proven** when the score passes a bar and the student
then answers one new question right, first try, with no help. A second level, **Advanced proven**, needs hard
questions right without help, with at least one under time pressure or in a mixed set.

We want to know which rule, and which signals, best tell apart "the student completed the work" from "the student
demonstrated the required level of proficiency". The competition brief we are building for asks for exactly this, and
names these signals: "assessment scores, exercise performance, number of attempts, time spent, topics repeatedly
missed, course module completion". It also says "grades and assessed results are strong evidence, while
self-declared interests and skills are weak", and that goal-level mastery may be shown "through projects, timed mock
tests or mock interviews".

## 2. The signals (map every dataset onto these ids)

### Per answer (the mastery score)

| id | Signal | Typical column names |
| --- | --- | --- |
| S1 | Right or wrong on the first try | `correct`, `first_correct`, `original` |
| S2 | Number of attempts; right in the end | `attempt_count`, `attempts`, submission count |
| S3 | Hints: **how many** | `hint_count`, `hints` |
| S4 | Hint **kind or level** (small nudge vs worked step) | hint level, hint id, step-by-step hint |
| S5 | Answer revealed (bottom-out hint, "show solution", "show answer") | `bottom_hint`, `saw_answer`, `revealed` |
| S6 | Time on the question | `ms_first_response`, `duration`, `time_taken`, start/end times |
| S7 | Question difficulty (authored, or enough students per question to estimate it) | `difficulty`, level |
| S8 | Question format and number of options (guessing floor) | `problem_type`, MCQ/numeric |
| S9 | Answer changed before submitting | `selection_change`, answer-change events |
| S10 | "Don't know" or skipped | skip, `dont_know`, blank |
| S11 | Real timestamps over **weeks**, the same topic coming back on different days | `timestamp`, dates |

### Per student and topic, outside practice

| id | Signal | Example |
| --- | --- | --- |
| S12 | Quiz or test answers, **marked apart from practice** | `is_quiz`, assessment type, graded vs ungraded |
| S13 | Course grade or prior result | final grade, prior course grade |
| S14 | Self-declared skill or confidence | pre-survey "I know this", confidence rating |
| S15 | Resources read or watched before answering (pages, videos, worked examples) | page views, video events with times |
| S16 | Prerequisite structure between topics | skill graph, prerequisite map |

### For the Advanced level and goal-level mastery

| id | Signal | Example |
| --- | --- | --- |
| S17 | Hard questions answered by the same students | many graded questions per topic, spread in difficulty |
| S18 | Timed tests or mock tests | proctored exam, timed quiz |
| S19 | Mixed or cumulative sets (several topics together) | unit test, cumulative exam |
| S20 | Projects or practical work graded per skill | project rubric scores |

### The check (most important, and rare)

| id | Signal | Why |
| --- | --- | --- |
| **C1** | An **independent check per student and topic**: a post-test, delayed retention test, later exam or transfer test, on **different questions** from practice, taken **after** practice | Without it we cannot count false proofs (proven but did not know it) or missed masters (knew it, never proven). |

For C1, report: per topic or overall only; delay after practice; same or different questions; how its topics map to
the practice topics; how many students have both practice and the check.

## 3. The set we want (3 or 4 datasets)

Aim for a set where each group of signals is tested by at least one dataset:

| Role | Must have | Signals it tests |
| --- | --- | --- |
| A. **The check** | C1 per topic, S1, S11, ideally S6 | Which rule and bar give the fewest false proofs and missed masters |
| B. **Help signals** | S2, S3, S4, S5, S6 (multi-level hints, retries, reveals, times), ideally with C1 | Whether hint count, hint kind, attempts and reveals improve the score |
| C. **Completed vs proficient** | S15 (reading or video logs) next to tested results (S12 or C1) | That reading does not prove mastery, and whether reading before an answer should lower its credit |
| D. **Advanced** | S17, S18 or S19 for the same students, with many graded questions per topic | Whether "Advanced proven" predicts later hard or timed results |

One dataset may fill more than one role. Bonus roles: S9 and S10 (answer changes, "don't know"), S13 and S14 (grades and
self-declared skill as a starting point), S16 (prerequisites).

## 4. Who and what (closeness to our students)

In this order:
- **Who:** university students, then senior high school (16 to 18), then younger.
- **What:** computer science and programming, maths (calculus, linear algebra, discrete maths, probability), physics
  and engineering, then other subjects.
- India or South Asia is a bonus. Report any Indian source (NPTEL, SWAYAM, IIT or university research releases,
  coaching platforms) even if access needs a request.

## 5. Size

- Roles A and D: at least **200 students** with both practice and the check; 1,000+ is better. Each student has
  **4 or more practice answers** on a topic before its check, on several topics.
- Roles B and C: at least **500 students**, and enough rows per signal that each one appears thousands of times (for
  example 5% of answers with a hint is fine on 100,000 answers).

## 6. What we already have (do not bring these back as new finds)

| Dataset | Covers | Why it is not enough |
| --- | --- | --- |
| DBE-KT22 (university databases course) | S1, S3 as yes/no only, S6, S7, S8, S9, S11, S16 | No C1, no attempts, hint count or reveals |
| ASSISTments 2012-13 (US middle-school maths) | S1, S2, S3, S5, S6, S8, S11 | No C1, school level, skill builders stop at 3 right in a row |
| XES3G5M (Chinese K-12 maths) | S1, S11, question text | Almost no behaviour signals |
| FORGET-SE (university software engineering, 186 students) | S1, S11, a per-skill final exam (C1) | The exam barely relates to the quizzes (r = 0.08); one exam question per skill |

Also already found by an earlier search; **verify and go deeper** on these instead of only re-listing them:

| Dataset | What to check |
| --- | --- |
| CodeBench v1.81 (UFAM CS1 Python, Brazil) | Exam questions tagged or taggable to topics (S12/C1 per topic); licence (not stated on the page); how many students per semester take each exam |
| OLI Psychology MOOC (DataShop ds863) and OLI Engineering Statics (ds507) | The projects show as **private** on DataShop: say how access is requested, and whether a public mirror or a public sibling dataset exists. Whether page-view logs (S15) and a final exam (C1) are inside the export |
| CSEDM 2021 (CodeWorkout, CS1 Java) | Whether per-problem exam results exist, or only the overall grade; access terms |
| FoundationalASSIST (2026, ASSISTments) | Whether any release adds a post-test; hint and `saw_answer` columns |
| EdNet KT4 (Riiid) | Any released later test score (C1); lecture-watching (S15) and answer-change (S9) events |
| CMU DataShop public datasets with **pre-test and post-test** | Use DataShop's own search for "posttest". Give every public one with 200+ students, and say which have hint levels and step times |

## 7. Leads to check (check every claim on the dataset's own page)

- **CMU DataShop / LearnSphere:** the main source of tutor logs with hint levels, attempts, step times and
  pre/post-tests. Filter for public datasets.
- **ASSISTments:** the TestBed and E-TRIALS releases, the 2017 longitudinal competition, and any release with
  post-tests or later problem sets on the same skills.
- **Programming courses:** CodeBench, CSEDM / CodeWorkout, ProgSnap2 datasets, Blackbox, Hour of Code, any course
  that releases per-problem exam scores with the practice logs.
- **MOOCs with video logs and graded quizzes:** OLI courses, edX research releases (HarvardX-MITx), KDD Cup 2015
  (XuetangX), MOOCCubeX, Open University (OULAD: check whether item-level rows exist anywhere).
- **Spaced practice and retention studies with delayed tests:** OSF and Dataverse uploads of classroom studies.
- **Indexes:** Hugging Face, Kaggle, Zenodo, OSF, Harvard Dataverse, Papers with Code, pyKT and EduData lists, and
  2020 to 2026 papers at EDM, LAK, AIED, L@S and the NeurIPS datasets track.

Example queries: `knowledge tracing dataset posttest public`, `DataShop public dataset pretest posttest hints`,
`tutor log data hint level bottom-out hint posttest`, `MOOC clickstream video and quiz item-level dataset`,
`programming course dataset per-problem exam scores`, `delayed retention test classroom dataset OSF`,
`timed assessment dataset with practice logs`, `knowledge tracing dataset confidence rating`.

## 8. How to score each dataset (out of 100)

A dataset with no S1, no student id or no topic tags scores 0 and goes in the rejected list with the reason.

| Points | What |
| --- | --- |
| 30 | The check C1: per topic, after practice, different questions, delayed, timed |
| 25 | Signal coverage: 1 point for each of S2 to S20 present (up to 19), plus up to 6 for how clean and complete they are |
| 15 | Size (section 5) |
| 15 | Closeness to our students (section 4) |
| 5 | Free of the platform's own stopping rule (for example "stop after 3 right in a row"), or the rule is documented |
| 10 | Licence and access: open download beats a request form; a request beats unclear terms |

## 9. What to return

**First, a coverage matrix** of every dataset you shortlist: rows are datasets, columns are S1 to S20 and C1, cells are
Y (present), P (partial, say how) or blank.

**Then up to 10 datasets, best first**, each in this format:

```
### <Dataset name> (<year>) - score NN/100

- Link: <dataset page>, paper: <link>
- Who and what: <learners, level, subject, country>
- Size: <students, topics, answers; students with the check>, <MB/GB>
- The check (C1): <type; per topic or not; delay; same or different questions; topic mapping> or "none"
- Signals present: <ids, with the column names>
- Roles it can fill: <A / B / C / D>
- Platform's own stopping rule: <none / name it / not stated>
- Licence and access: <exact licence; open download, request form, or private>
- Caveats: <anything that weakens the test>
- Score breakdown: check NN, signals NN, size NN, closeness NN, stopping rule NN, licence NN
```

**Then the recommended set of 3 or 4**: which dataset fills which role (A to D), which signals the set covers
together, and which signals no public dataset covers.

**Then the rejected list**: one line each, with the reason.

## 10. Hard rules

- Search and read only. No downloads over a few MB, no sign-ups, no forms filled in.
- Never paste anything from this repo, or any name, email or institute, into a website or search box.
- Report facts as the dataset page states them, with a link. Write "not stated" rather than guess, and say when a claim
  comes only from a search snippet.
