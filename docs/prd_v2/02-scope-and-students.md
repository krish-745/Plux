---
part: 02
title: Scope and students
owner: product-lead
read_when: "You need what we declare to judges: programmes, goals, the students we build for, branch-to-goal fit"
---

# 2. Scope and students

## 2.1 Why the declared scope matters more in v2

The organisers said judges "may create or modify student profiles within your declared programme and curriculum scope" and may change scores, study time, course availability or goals, then check that the advice changes (judges' answers, `mvp_v2 prompt`). So the scope we declare in the README is a promise: **any profile a judge builds inside it must get a valid, sensible plan.** A narrow scope we fully serve beats a wide one with holes.

## 2.2 Programmes we declare

| ID | Programme | Graph | Status | Depth we promise |
| --- | --- | --- | --- | --- |
| SCO-01 | B.Tech Computer Science and Engineering (with the data science stream) | `kg/cs` (1,583 skills; 402 L2 topics, D018) | [built] planned in MVP 1.1 | Full: plans, Board lessons, checks, mocks |
| SCO-02 | B.Tech Mechanical Engineering | `kg/me` (D014) | [built] planned against its own curriculum in MVP 1.1 | Full trunk; goal skills come from the CSE pool and outside sources (D016). This is our Appendix A "non-CS student wants software" case |
| SCO-03 | B.S. or B.Tech Economics | `kg/econ` on `wbs/4.1-knowledge-graphs` (T029 in progress) | [new] not in the prototype yet | Trunk and goal plans for higher studies, civil services and finance, if T029 lands by 26 Nov. Otherwise left out of the declared scope, not half-served |

**SCO-04 Other branches, partially [new].** Appendix A's first persona is a Chemical student, and we have no Chemical graph. Recommendation (`research/01` §4.3): declare other B.Tech branches as **"branch outside the graph, goal inside it"**. Their trunk is the shared first year plus open electives and the institute's general rules; their goal plan is full. The README says so, so a judge who builds a Chemical student sees designed behaviour, not a gap.

**Not declared:** dual degrees, M.Tech, labs, and the open-elective placeholders (D014). A judge who picks one gets a plain "this programme isn't in our knowledge base yet" plus the goal-only plan we can still give (PROF-09).

## 2.3 Goals we declare, and how deep

The PS's Appendix A lists four personas. v0.2 served two of them (D012 made Design the third family and moved civil services to Later). The v2 brief asks for all of Appendix A, and 30 interviews show higher studies and finance are common, UPSC is thin and design never came up (`01` §1.2; goal families of 30: software or tech 12, quant or finance 8, higher studies 7, AI 6, product or founder 4, MBA 3, consulting 3, UPSC 2, design 0).

The knowledge-graph audit (`research/02` §3) measured how ready each route is, on goal-needed skills (weight 0.7 or more):

| Route | Material to learn from | 2+ gradable questions in the practice unit | Rung (R0 none to R4 levels) |
| --- | --- | --- | --- |
| CSE or AI&DS → Software | 86% | 55% | R2, nearest R3 |
| CSE or AI&DS → AI | 79% | 42% | R1 to R2 |
| Mechanical → Software | 23% of goal skills inside the Mechanical tree, all first-year | Same questions as CSE | Weak route; the PS persona |
| Any → Founder, Designer | 87 to 89% | **0%** | R2 for reading, R1 for practice |
| Higher studies, UPSC | No goal graph | None | R0 |
| Economics → anything | No goal node; material for semesters 3 and 4 only | | Graph without a journey |

**Recommendation** (product lead to confirm, `10` Q-GOAL): declare goals at three depths, and say which in the README.

| ID | Goal | Appendix A | Interviews | Depth | What it gets |
| --- | --- | --- | --- | --- | --- |
| SCO-10 | Software engineer | Persona 1 | 12 of 30 | **Deep** | Everything in `03`: Board lessons, levels, timed sets, mocks, voice interviews, project viva |
| SCO-11 | AI engineer | Inside persona 1 | 6 of 30 | **Deep** | As above, plus a model-evaluation case |
| SCO-12 | AI or data, then software, from Mechanical (or any non-CS branch) | Persona 1 itself | 9 of 30 are switchers | **Deep, honest about the hours** | **Lead with AI or data for a Mechanical student**: two of the three CS electives a Mechanical student can take cover 33 AI-goal skills against 1 for software, so with the first year about 36% of the AI goal is taught for credit against 23% for software (`research/02` §3, computed). The fit band says the rest is self-study |
| SCO-13 | Product or founder | Persona 4 | 4 of 30 | **Supported** | Reading plan, outside steps, rubric tasks, investor and customer role plays, a pitch scored on a rubric. No question-based proof until items exist |
| SCO-14 | Designer | No (D012) | 0 of 30 (3 tried design on the side) | **Supported** | As founder, plus Board scenes with measured answers (contrast, spacing, target size) |
| SCO-15 | Higher studies (MS, M.Tech, PhD) | Persona 2 | 7 of 30 | **Supported-light** [new work, about 3 days] | Built mostly from structures we have: CGPA floor and CPI runway, research electives by code, an exam-stack timeline (GRE, TOEFL, GATE), a research-skills branch proven by rubric tasks (summarise a paper, write an abstract), a professor role play, GRE-style quant from the maths bank. Faculty match only if faculty pages are seeded |
| SCO-16 | Civil services (UPSC) | Persona 3 | 2 of 30 | **Supported-light** (raised from plan only after round two; about 2 days) | What both UPSC interviewees asked for is **free structure that survives exam season**: a weekly track beside the degree with sourced NCERT and NPTEL humanities links, an optional-subject chooser (neither had picked one), CGPA protection, a **try-before-you-pay** two-week sprint that shows their own follow-through (R-166), answer writing graded on a rubric, and prelims-style questions only where official answer keys exist. Says plainly that we don't prove UPSC readiness |
| SCO-17 | Quant or finance, MBA, consulting | No; the survey surfaced it | 8 + 3 + 3 of 30 | **Not declared** | Named in the product rationale as the largest unserved goal, with what it would take |

Why not the knowledge-graph thread's narrower cut (higher studies and UPSC fully out): the brief asks for Appendix A by name, 7 of 30 interviewees want higher studies and 2 want UPSC, judges are likely to try the PS's own personas, and round two's UPSC students asked for exactly the free structure a light tier gives. "Supported-light" and "Plan only" give a designed answer instead of an empty plan, at a cost we can state. Why not deeper: no goal graph, no questions, 17 days.

## 2.4 Branch-to-goal fit

The brief: "CS to SDE is a great match, Chemical to SDE is not. UPSC: optional subjects." Interviews agree (P10): 6 said their courses helped little, mostly branch switchers, and 9 of 30 are switchers. **Fit depends on hours as well as courses**: the one Chemical student has a light course load and more free hours than a CS student, and his pull is robotics, not software (`research/01` §3.1; Q-ROBOT).

**GOAL-FIT [new].** For every student and goal, code computes two numbers from the graph (`research/01` §3.1):

- **Course coverage**: the weighted share of the goal's cards the student can still be taught inside the catalogue (remaining core, open elective slots, a minor if eligible).
- **Outside load**: hours needed for the uncovered cards, divided by the student's real hours until the goal date.

They give a **fit band**, shown to the student as "how much of this your courses cover", never as a judgement of the student. Thresholds are [untested] and tuned on the synthetic cohort.

| Band | Rule | Plan shape | Example |
| --- | --- | --- | --- |
| Aligned | Coverage 0.6 or more | Course-led; electives sharpen; outside work tops up | CSE student, software goal |
| Bridgeable | Coverage 0.3 to 0.6 and outside load 1 or less | Electives and a minor first, then an outside track | Economics student, finance |
| Stretch | Coverage under 0.3, or outside load over 1 | Outside-led; honest weekly hours; CGPA floor named; a staged goal proposed | Mechanical or Chemical student, software goal |
| Off-catalogue | Most of the goal lives outside any course | An open-resource track (NCERT, NPTEL humanities) with HSS electives where they help | Any branch, civil services |

**Civil services optional subject [new].** UPSC's optional list includes the main engineering branches as well as humanities. Engineers are about half of recent selections, yet the large majority of recommended candidates chose a humanities optional (UPSC annual report 2023-24, via secondary reporting; `research/01` §3.2, to verify before it goes to judges). So the plan **suggests a humanities optional first**, supported by HSS electives, and **shows the student's own branch optional as the alternative**, with the trade-off stated. The student picks; the weekly plan follows.

## 2.5 The students we build for

v0.2's three students stay as the core fixtures (`docs/product/students.md` §6): Riya, the switcher (Mechanical, software goal), Kabir, the builder (CSE, founder), Meher, the explorer (CSE year 1, three journeys). v2 adds three, so every declared goal has a named student.

| ID | Student | Programme, year | Goal | What makes them hard | Covers |
| --- | --- | --- | --- | --- | --- |
| PER-01 | Riya, the switcher [v0.2] | Mechanical, year 2 | Software (leading), AI (exploring) | Low branch fit; one tenth of a point short of minor eligibility | Appendix A persona 1, low fit |
| PER-02 | Kabir, the builder [v0.2] | CSE, year 3 | Founder | Advanced on tech, beginner on customers | Persona 4 |
| PER-03 | Meher, the explorer [v0.2] | CSE, year 1 | Designer, Software, Product | Three pulls, no evidence yet | Explore then converge |
| PER-04 | **Arjun, the researcher** [new] | CSE, year 3 | MS abroad | CGPA near the target they set; no professor yet; GRE "next year" | Persona 2, interview P6, P7, P14 |
| PER-05 | **Sana, the aspirant** [new] | Mechanical or Economics, year 2 | Civil services | Needs an optional subject; prep must not hurt grades; busy fest season | Persona 3, branch-aligned optional |
| PER-06 | **Dev, the restarter** [new] | Any, year 2 | None yet | Practised nothing for a month; heard a career rumour; anxious about AI | Just talk, AI anxiety, P1, P3, P12 |
| PER-07 | **Kiran, the quant hopeful** [new] | Maths and Computing, year 3 | Quant trading or research; MS in finance as backup | Strong maths, CP rating, weak on finance and systems; our largest unserved goal (6 of 20) | ICP segment S3; SCO-17 |
| PER-08 | **Tara, after the win** [new] | CSE, year 3 | Software; internship already secured | Practice stopped once the offer came; fundamentals fading before full-time interviews | ICP segment S5; P2, after-the-win (OUT-15) |

Names are invented. Profiles never use interview data directly.

## 2.6 Synthetic students

The PS asks for 50 to 100 or more, varied enough that the product can't be hand-tuned. The brief sets 100 to 150, built as **levers that can be changed**, with interview-coded edge cases. Today: 63 profiles with hidden answer keys [built, `evals/students/`], and v1 gave 42 of 63 empty plans because most sat on branches outside the graph (cohort v2 review).

**Recommendation (`research/01` §4):** **150 profiles. 120 for development and seed data, 30 held out** under a second seed and never tuned on, so the eval lab tests on students the system hasn't seen (`04` §4.8).

| Group | Count | Purpose |
| --- | --- | --- |
| Named | 3 | Riya, Kabir, Meher, unchanged |
| Interview-anchored | 20 | One per coded interview, perturbed so no profile reproduces a real student |
| Appendix A | 24 | Core branch to software 8, higher studies 6, UPSC 6, startup 4 |
| Edge cases | 34 | Every PS edge case and ours, each in 2 or more students |
| Twin pairs | 24 | 12 pairs differing in one lever; the first four are the judges' four edits |
| Negative controls | 5 | The right answer is "change nothing" |
| Out of scope | 5 | The right answer is a kind refusal or partial plan |
| Coverage fill | 5 | Pairwise coverage of lever values |

At least 80% must be plannable. Every lever (programme, academics, goals, time, course availability, evidence, preferences, behaviour, psychology, hidden truth) is editable in admin. Full lever table and generation: `research/01` §4.2 to §4.6.

## 2.7 The ICP, and where the alpha is

The brief: Appendix A is the floor, branch-to-goal fit matters, and we should add the personas where the alpha is, including the one who should be our **ideal customer profile (ICP)**. Ranked by three things at once: how much it hurts (interviews), how much only we can help (institute rules plus evidence plus mocks), and how well a judge can see the difference in one sitting.

**The ICP: the gate-facing student.** A B.Tech student in semesters 3 to 6 whose goal has a **hard outside gate 6 to 18 months away** (a placement online assessment and interviews, GRE or GATE, CAT, UPSC prelims), who **starts and stops** (9 of 10 in round two had dropped something they started), and who hasn't sat a single mock.

| Why this student | Evidence |
| --- | --- |
| The gate is real and dated, so plans have a deadline and mocks have a purpose | Exams stack with no plan in 6 (P13); goal families with a gate: software or tech 12, quant or finance 8, higher studies 7, MBA 3, UPSC 2 |
| They don't practise steadily | 4 of 4 software-goal students asked did zero problems last week (P1) |
| They've never rehearsed the gate | 1 of the 8 who talked about mocks takes them (P6) |
| They start and stop | 9 of 10 asked in round two had dropped something they started (P11) |
| Their claims outrun their evidence | 2 of 4 quick-checked missed a basic their goal needs (P5) |
| Only we can tie the gate to their degree | Credit rules, electives, CGPA runway and the calendar are ours; a chatbot doesn't have them |
| A judge sees the change fast | One weak mock in admin opens a sprint with reasons; one strong one skips content |

**Segments, in priority order:**

| # | Segment | Interviews | Alpha (what only we do) | v2 depth |
| --- | --- | --- | --- | --- |
| S1 | **CS-family student heading for placements** (the ICP's core) | 8 software, 5 AI | Mocks in the real format, levels by evidence, plan inside the degree | Deep |
| S2 | **The switcher** (core branch to tech): Appendix A persona 1. For a Mechanical student, **AI or data fits the timetable better than software** (36% against 23% of the goal taught for credit) | 5 of 20 | Fit band, electives and minor by code, honest hours; nobody else plans a Mechanical student's route into tech inside the rules | Deep |
| S3 | **The quant or finance hopeful** | 8 of 30, plus 3 for an MBA and 3 for consulting | No Indian product serves it. Most skills already exist in our maths and CS graphs (probability, statistics, linear algebra, optimisation, algorithms); a goal node over them, plus a puzzles bank, is cheap relative to its size [untested estimate: 2 to 3 days] | **Proposal**: P2, or P1 if the product lead wants it over Designer (`10` Q-GOAL) |
| S4 | **The higher-studies planner**: Appendix A persona 2 | 7 of 30 | CGPA runway, exam-stack timeline, research skills by rubric, faculty match | Supported-light |
| S5 | **After the win** (offer or admit in hand) | 1, stated outright | Keeps fundamentals alive before the final interview; a retention segment, not a new goal | Deep (a mode, not a goal) |
| S6 | **The undecided** | 4 vague, 10 of 30 changed goals | Just talk, taster tasks, trial journeys | Deep (a mode) |
| S7 | **The founder**: Appendix A persona 4 | 4 | Role plays, outside steps, pitch rubric | Supported |
| S8 | **The UPSC aspirant**: Appendix A persona 3 | 2 of 30 | Free structure that survives exam season; optional chooser; try before you pay; a prep track that protects CGPA | Supported-light |

**Not our customer (anti-ICP).** A student who wants homework answers (we give hints first and prove on retrieval; P9 says they'll ask); a programme we don't declare; anyone under 18 without consent.

**What this changes.** Demo order leads with the ICP (`07`), not with the student who is easiest to show. The diagnostic, the mock and the sprint are P0 because they are the ICP's whole problem. Designer stays in scope because the product lead decided it (D012), but it is the segment with the least interview support; that is flagged, not cut (`10` Q-GOAL).
