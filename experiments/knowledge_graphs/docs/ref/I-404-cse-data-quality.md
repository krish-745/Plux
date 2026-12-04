---
id: I-404
type: insight
date: 2026-11-13
stream: 2
owner: tech-pm
feeds: [1, 3, 4, 5, 6]
links: [T005, T009, T006, M-04]
---
# CSE data quality, first report: core courses are half covered, electives barely, nothing is human-checked

**Outcome (2026-11-13, tech-pm).** The CSE catalogue lists every course, but its content is thin outside semesters 1 to 3. Three gaps hit our three students directly:
- Operating System has no notes, and Riya's route needs it.
- Machine Learning has nothing at all, and the AI engineer journey needs it.
- The catalogue has goals for Software and AI engineer only, not for Founder or Designer.
- None of the 1,586 notes or 3,433 questions has been checked by a person.

**How measured.** `python evals/kb_quality.py <kg dir>` (on `wbs/2.2-harness`). It reads `kg/` from `wbs/4.1-skill-graph` at 548fdef (2026-11-13): the CSE programme plus the common first year. A "leaf" is a skill at the bottom of a course's topic tree. "Tested" means at least one question tests the leaf. "Noted" means at least one note covers it. The report has no pass bar yet. It's the baseline later reports compare against.

## Coverage

| | Courses | Leaves | Leaves tested | Leaves noted | No notes | No questions |
| --- | --- | --- | --- | --- | --- | --- |
| Core (semesters 1–6) | 28 | 937 | 59% | 30% | 11 | 6 |
| Departmental electives (DE-I to DE-VI) | 33 | 737 | 9% | 3% | 32 | 25 |

- **All 61 listed courses have a course file.** The syllabus trees are solid: 1,591 nodes come from the syllabus text, 501 are inferred and need a human check, and 88 are references into another course.
- **Semesters 1 to 3 are well covered.** Every course has past papers, and most have notes. The exceptions are Mechanical Fabrication (nothing) and Optimization Techniques (no notes).
- **Semesters 4 to 6 are thin.** Here is what each course has:

| Course | Notes | Questions |
| --- | --- | --- |
| Operating System | none | 57 past-paper questions |
| Computer Network | none | 88 past-paper questions |
| Formal Languages | none | 102 past-paper questions |
| Computer Architecture | none | 16 past-paper questions |
| Database and Warehousing | 4 | 90 |
| Artificial Intelligence | 4 | 18 |
| Machine Learning | none | none |
| Compiler | none | none |
| Cyber Security | none | none |
| Internet of Things | none | none |
| IT Workshop | none | none |

- **Electives are mostly empty.** Only Blockchain has notes (67). Seven electives have a handful of past-paper questions, and 25 have nothing beyond their syllabus.
- **Semesters 7 and 8 list no courses** in `cse/program.json`.
- **There are no open electives,** including the design-thinking elective that Meher's 6.4 row needs (T009 note).
- **Goals:**

| Goal | Skills | Not in the CSE graph | Tested | Noted |
| --- | --- | --- | --- | --- |
| Software engineer | 1,096 | 77 | 459 (42%) | 202 (18%) |
| AI engineer | 1,138 | 135 | 410 (36%) | 190 (17%) |

  There are no Founder or Designer goals. Those journeys rely on outside resources, which the knowledge base doesn't hold yet.
- 60 questions match no skill, and one skill requires a skill no course teaches (`genetic_algorithm_basics` needs `exploration_exploitation`).

## Sources

- **227 source files** across all programmes: 120 exam papers, 88 notes, 12 tutorials and 7 assignments. `sources.json` holds hashes and neutral labels only, no file names.
- **Nothing is human-checked.** All 1,586 notes and 3,433 questions are `review.status: proposed`. A model (Haiku) tagged the skills. The questions break down as 1,740 past-paper, 1,550 model-written, 102 tutorial and 41 assignment.
- **1,550 questions are model-written** (`derived`), and their answer keys are unchecked (`kg/SCHEMA.md`). A Board check built on them would grade students against keys nobody has read.
- **No document can ship yet.** Every `documents` row defaults to `dev_only: true` until the product lead clears it (SCHEMA.md).

## Dates

- **Past-paper years** (1,128 of the 1,740 past-paper questions have a year; the other 612 don't):
  - 2010–2019: 498
  - 2022–2026: 630, with 2025 the biggest year at 326
  - none from 2020 or 2021
  - 39% are from before 2018
- **The syllabus has no date or version.** We can't tell which curriculum year the course trees follow. That matters for DEMO-02 ("electives by code") and any "current syllabus" claim to judges.
- Notes carry no date. Their age is only as good as the source file's.

## What it means, by stream

- **Stream 3 (tech-3):**
  - The first missing content to fill: OS, Networks and Database notes, then Machine Learning. Riya's route and AI engineer depend on them.
  - Then open electives.
  - Then a syllabus version and date per course.
- **Stream 4 (tech-1):**
  - 77 Software and 135 AI goal skills point outside the CSE graph.
  - 60 questions match no skill.
- **Stream 5 (tech-2):** `plan()` will recommend courses that have no notes or questions. Either filter on coverage, or say "no study material yet" (PROF-09 style).
- **Stream 6 (tech-lead):** the Professor can't cite a source for 70% of core leaves. Grading on derived questions needs a key check first.
- **Stream 1 (product-lead):**
  - The Founder and Designer journeys have no catalogue goal.
  - Clearing `dev_only` on documents is your call.
- **Stream 2 (tech-pm), next:**
  - Turn this into a gate with bars per semester (for example, core leaves tested ≥ 80% for semesters 1–4).
  - Spot-check 50 derived answer keys by hand to estimate their error rate.
