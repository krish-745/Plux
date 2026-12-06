---
id: T036
type: task
owner: product-lead
status: superseded
superseded_by: [T183]
stream: 1
feeds: [2]
assigned_by: product-lead
links: [R-353, DQ-16, Q-INT]
updated: 2026-12-01
---
# T036: Quantitative student survey and `survey_summary.pdf`

> **Superseded on 2 Dec 2026 by [T183](T183-survey-and-usefulness-with-students.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:**
- The guidelines ask for a summary of the student survey.
- Profiles must cover "any personas your survey surfaces".
- We have 30 coded interviews and 0 survey responses.

The form below gives us the marginals that the 150 profiles are checked against (DQ-16), plus the interest-vs-grades and goal-change rates the PRD now relies on (`02` §2.4b, §2.6).

**Rules for the form (non-negotiable):**
- Anonymous. Turn off email collection and sign-in. Ask for no name, roll number, email, hostel or phone.
- CGPA is asked only as a band, and every sensitive question has "prefer not to say".
- The form title and text use neutral words ("the institute", "students"). No institute or team name, because the summary ships.
- The consent line comes first. Anyone under 18 is screened out (Q-MINOR: we declare 18 plus).
- Raw responses stay out of git and out of any agent session. Only counts go into `ops/insights/`.

**Target:**
- N ≥ 60 in 3 days.
- At least 15 from non-CS branches, at least 10 first- or second-years, and at least 5 in each goal family we declare.
- Track the branch quotas while it runs and nudge where a group is short.

## The form (about 4 minutes, 22 questions)

**Title:** Study and goals survey (anonymous, about 4 minutes)

**Intro:** We're a student team building a study planner. Your answers are anonymous, and we report only totals. Skip anything you like.

0. **Consent** (required): I am 18 or older and agree that my anonymous answers may be used in totals. Options: Yes / No (ends the form).

*About you*
1. Year: 1 / 2 / 3 / 4 / 5 (dual degree) / postgraduate
2. Programme: CSE / AI & DS / Electrical / Electronics / Mechanical / Chemical / Civil / Economics / Maths & Computing / Other
3. CGPA band: under 6 / 6–7 / 7–8 / 8–9 / 9 or above / prefer not to say
4. Do you have a backlog right now? Yes / No / Prefer not to say

*Your goal*
5. Your main goal after graduation (pick one): software or IT job / AI, ML or data / quant or finance / higher studies in India (M.Tech, GATE) / higher studies abroad (MS, PhD) / civil services (UPSC) or government / startup / product, consulting or MBA / design / core engineering job / not decided yet
6. A second goal you're considering, if any (same list plus "none")
7. How long have you held your main goal? under 3 months / 3–12 months / 1–2 years / more than 2 years
8. How sure are you about it? (1 = not at all, 5 = very sure)
9. How many times has your main goal changed since you joined? never / once / twice or more
10. In the last 3 months, what have you done towards it? (tick all that apply): a course for credit / an online course / a project / an internship or research work / practice problems / a club or competition / nothing yet

*Interest versus grades*
11. Is the subject you're most interested in also where your grades or test scores are best? Yes / No, I score better in something else / No, I don't score well in anything yet / Not sure
12. "If my grades in my area of interest were weak, I'd still follow it." (1 = strongly disagree, 5 = strongly agree)
13. Have you ever had someone (a senior, a parent, an app) push you towards something you were good at but not interested in? Yes / No

*Time and habits*
14. Hours a week you study outside classes, in a normal week: 0–2 / 2–5 / 5–10 / 10–15 / 15 or more
15. In the last semester, did you start a study plan and drop it? Never / Once / Twice or more
16. Mock tests or timed practice sets in the last 3 months: 0 / 1–2 / 3–5 / 6 or more
17. How do you like to learn? Pick up to two: short videos / full lectures / notes or books / practice problems / projects / talking it through with someone

*Rules, minors and electives*
18. Minor: doing one / planning one / not eligible / not interested / don't know the rules
19. How did you choose your last open elective? (pick the main reason): it fits my goal / interest / easy grading / friends took it / timetable fit / it was the only option / haven't chosen one yet
20. Have you taken an online course (NPTEL or SWAYAM)? For credit / Without credit / No

*Last two*
21. What do you use to study now? (tick all that apply): AI chat tools / YouTube / coaching / seniors' notes / coding or practice platforms / textbooks / nothing regular
22. (Optional, free text) What one thing would most help you reach your goal? Please don't include names.

## The summary (`survey_summary.pdf`, 2 to 3 pages)

- N, and the share by year, programme and goal family, with counts.
- Goal held vs goal changed (Q7, Q9), and interest vs grades agreement (Q11, Q12): the rates the profiles must reproduce.
- Weekly hours and drop-off (Q14, Q15), mocks (Q16), learning preferences (Q17).
- Minor and elective awareness (Q18 to Q20).
- The 30 interviews summarised beside it, as counts, with no quotes that could identify anyone.
- What changed in the PRD because of it: personas, edge-case quotas, the IVE thresholds.

**Done when:**
- N ≥ 60.
- The counts are in `ops/insights/`.
- `survey_summary.pdf` passes `/humanizer` and `scripts/anonymity-check.sh`.
- Stream 2 has the marginals for DQ-16.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — consented collection

**Survey and anonymized summary**

**Rows:** R-353. **Owner:** product-lead.
- Goal/boundary: know which goals and constraints matter; reuse the approved anonymous form and summary. Counts and CGPA bands by code; no personal records or transcripts to an agent.
- Paths/base: T036's survey/summary outputs and PRD §6.8, separate from product state. Consent and external distribution stay with the lead.
- Check H: include N ≥60 anonymous consented responses, missingness, counts and only aggregate context from the 30 interviews. Strip identifiers and unsafe tiny cross-tabs; verify band-only CGPA; run anonymity check and suggest `/humanizer` for judge-facing summary. Below N: report as exploratory, not a pass.
- Handoff: Product Thinking/Data. `survey_summary.pdf` and marginal ranges to T037/T093. Fallback: test the aggregation with synthetic responses, not substitute responses.
- 6 Dec: end-term report now uses the coded interview counts only (21 of 30 dropped or cut a plan, 12 of 30 dropped a planner app, 18 of 30 gave an intro or time); the survey summary interview section is rebuilt from the same file next. Old round-based counts retired (51e4c3f6b).
