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

**SCO-04 Other branches, partially [new].** Appendix A's first persona is a Chemical student, and we have no Chemical graph. Recommendation (`research/01` §4.3): declare other B.Tech branches as **"branch outside the graph, goal inside it"**. Their trunk is the shared first year plus open electives and the institute's general rules; their goal plan is full. The README says so, so a judge who builds a Chemical student sees designed behaviour, not a gap. **Thin goals inside a known programme** get the same honesty: validated partial steps and named gaps, never an empty plan (R-386).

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

**Raised by the product lead (2026-11-29; was Q-GOAL): seven goals targeted Deep, two Strong, and the depth rule is written down.** "Go full on": quant, design, founder deep, and UPSC stronger. More data will be collected where needed (`04` KG-09; T034, T039).

**What makes a goal Deep.** All five must hold, checked by KG-02's readiness report:
1. A goal map: weighted skills.
2. Material to learn each skill.
3. Course links inside the institute's rules.
4. [Our internal bar, not an organiser rule: they ask for broad competency maps and partial plans.] Graded proof for at least 80% of the goal's **cards** (the ~35-plus judge-facing skills, KG-07). Each card needs code-checked items (2 or more per unit to prove it, R-023; 3 or more for the release, R-027) or a known-answer Studio task, or a rubric task whose grader has passed its κ gate (`03g` §1) [untested bar].
5. A goal-level mock in the goal's real format.

Open work with feedback alone stays Practised. A fixed code recipe gives checkable open work partial weight. Open answers alone cannot reach Proven (E8, M1, `04i` §6).

**Deep is a target until KG-02's readiness report passes it.** The README declares a goal Deep only on a passing report; otherwise it says "Strong" and names what's missing. **Strong** means: the code-gradable part is proven, the rest is Practised, and we say plainly what isn't proven. Today (2026-11-29), Founder and Designer have no gradable proof; Software has 55% and AI 42% of practice units with 2 or more questions.

| ID | Goal | Appendix A | Interviews | Depth | What it gets |
| --- | --- | --- | --- | --- | --- |
| SCO-10 | Software engineer | Persona 1 | 12 of 30 | **Deep** | Everything in `03`: Board lessons, levels, timed sets, mocks, voice interviews, project viva |
| SCO-11 | AI engineer | Inside persona 1 | 6 of 30 | **Deep** | As above, plus a model-evaluation case |
| SCO-12 | AI or data, then software, from Mechanical (or any non-CS branch) | Persona 1 itself | 9 of 30 are switchers | **Deep, honest about the hours** | **Show AI or data beside the declared goal for a Mechanical student, never in place of it** (the student's choice leads; the band shows the cost): two of the three CS electives a Mechanical student can take cover 33 AI-goal skills against 1 for software, so with the first year about 36% of the AI goal is taught for credit against 23% for software (`research/02` §3, computed). The fit band says the rest is self-study |
| SCO-13 | Founder | Persona 4 | 4 of 30 | **Deep** [raised 2026-11-29] | Studio work, not MCQs (`03` §3.3b): unit economics and market sizing checked by code; customer-interview role play scored on a Mom Test rubric; a decision case with an expert comparison; a pitch to an investor panel; a real-world experiment log as outside evidence. The incubation cell and clubs are seed data with neutral names (KG-09) |
| SCO-14 | Designer: UX, UI and AX (agent experience) | No (D012) | 0 of 30 (3 tried design on the side) | **Deep** [raised 2026-11-29] | Studio work (`03` §3.3b): fix-this-screen with measured checks (contrast, target size, spacing, type scale), heuristic critique of a real screen, a flow redesign, and an AX task (design an agent's failure, hand-off and confirmation moments), plus a portfolio viva. Flagged: the survey (T036) checks demand |
| SCO-15 | Higher studies (MS, M.Tech, PhD) | Persona 2 | 7 of 30 | **Deep for the GATE and M.Tech route; strong for MS abroad** [raised 2026-11-29] | GATE CS's syllabus is our CSE graph, so the existing bank plus items we write in GATE format give a GATE-format mock; official past papers are links only (R-388). MS abroad: GRE quant from the quant item families, CPI runway, the SOP and a paper summary by rubric, a professor role play, and faculty match from seeded faculty pages with neutral names (KG-09) |
| SCO-16 | Civil services (UPSC) | Persona 3 | 2 of 30 | **Strong** [raised 2026-11-29]: Deep for prelims and CSAT, practice for mains where only feedback is available (E8) | What both UPSC interviewees asked for is **free structure that survives exam season**: a weekly track beside the degree with sourced NCERT and NPTEL humanities links, an optional-subject chooser, CGPA protection, and a **try-before-you-pay** sprint (R-166). New: **CSAT** (aptitude and reasoning) graded by code from the quant families; **prelims** mocks we write in the official format with negative marking (official papers and keys are links only, R-388); **mains answer writing** on a UPSC-style rubric with the κ gate; an interview-board role play. We still say plainly that general-studies breadth can't be proven in full |
| SCO-17 | **Quant** (trading and research) | No; the survey surfaced it | 8 of 30 | **Deep** [declared 2026-11-29] | The most provable goal we have: answers are numbers, so code computes every key. A keyword count on 2026-11-29 found up to about 300 quant-related skills and 278 answered questions in the seed (an upper bound: not deduplicated across graphs, keys unverified). Only 43 skills have 2 or more answered questions. New: a goal node, item families (probability, expected value, combinatorics, mental maths, sequences, statistics), a timed online-test mock in the firms' format, a market-making game, and a probability interview by voice |
| SCO-18 | MBA, consulting | No | 3 + 3 of 30 | **Goal guidance only** | Case-interview market sizing reuses the founder's code-checked items; we say what we can't verify |

**Depth now:** Deep: Software, AI, the switcher (SCO-12), Founder, Designer, Quant, and GATE. Strong: MS abroad, UPSC. Guidance only: MBA and consulting. Earlier rationale (kept for history): the knowledge-graph thread had proposed cutting higher studies and UPSC; the brief asks for Appendix A by name, so they stayed.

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

**Precedence.** Off-catalogue is checked first, then Stretch, Bridgeable and Aligned. Outside load over 1 makes a goal Stretch whatever its coverage, so high coverage with too many outside hours never reads as Aligned.

**Civil services optional subject [new].** UPSC's optional list includes the main engineering branches as well as humanities. Engineers are about half of recent selections, yet the large majority of recommended candidates chose a humanities optional (UPSC annual report 2023-24, via secondary reporting; `research/01` §3.2, to verify before it goes to judges). So the plan **shows both**: a humanities optional, supported by HSS electives, and the student's own branch optional, each with its trade-off, ordered by the student's own evidence and the electives they can take. The student picks; the weekly plan follows.

### 2.4b Interest versus evidence [new, 2026-11-29]

The PS asks how "conflicting signals such as interest versus grades" are weighed, and the rubric scores it under Adaptation. The fit band weighs the *branch* against the goal. This section covers the *student's interest* against *their evidence*. Approved by the product lead on 2026-11-29. Thresholds are [untested] and tuned on the synthetic cohort; the engine rows need the tech lead and tech-2.

**Why no weighted score.** "fit = a·interest + b·evidence" is easy to build and hard to defend. We found no published weight for interest against grades in LLM advising, and one number hides the trade-off from the student. Instead, the disagreement becomes a short test that the student and Plux run together. All of it is computed in code; the model only words it.

| ID | Rule |
| --- | --- |
| IVE-01 | **Two signals, both shown, never merged.** *Interest*: the stated goal plus a phase that code infers from how long it has been held and from behaviour (projects, outside practice, time spent on the goal's cards). The phases follow Hidi and Renninger's four-phase model (2006): triggered situational, maintained situational, emerging individual, well-developed individual. *Evidence*: proven levels and grades on the goal's prerequisite skills, each weighted by source reliability (`04e` §4, built) |
| IVE-02 | **Four cases, chosen by code**: aligned; interest ahead of evidence; evidence ahead of interest; both low. Each case has its own thresholds and nothing more |
| IVE-03 | **Interest ahead of evidence opens a probe sprint, not a verdict.** It runs two weeks on the 3 to 5 skills that most decide fit per hour of work (highest prerequisite weight per hour). Before each check the student predicts their score, and the result is shown beside the prediction. At the end, code compares the outcome with a band set in advance. Pass: the plan commits. Partial: a staged goal (a bridge goal first, such as core → data before software). Fail: an honest alternative, which the student may reject. This generalises R-166 (try before you pay) and the Stretch band's staged goal |
| IVE-04 | **Evidence ahead of interest: offer, never push.** Show the strength with the student's own numbers and the cost of ignoring it. Keep the student's goal and offer one stretch item in the strong area |
| IVE-05 | **Override is always allowed, and logged with its cost.** For example: "You chose software over the data route: about 4 more hours a week, minor not reachable". It shows on the change card and in What Plux knows (YOU-12). This follows the negotiated open learner model, where the student can dispute the system's view |
| IVE-06 | **Wording.** Offer choices ("Your checks point to X. Which do you want to test first?"). Put the prediction next to the result instead of saying "you overrate yourself". No trait labels ("grit", "talent") and no group statements (copy-voice; `scripts/copy-lint.py` rule) |

**Sources** (tags as in `research/`: *seen* = page or abstract read; *lead* = search result only, check before the report):
- Hidi and Renninger 2006, *Educational Psychologist* 41(2), four phases (*seen*).
- Situated expectancy-value theory with cost, Eccles and Wigfield 2020 (*lead*).
- Nye et al. 2012: interest and performance are moderately linked, and fit predicts better than interest alone (*lead*).
- Predict-then-check calibration, arXiv 2301.11333 (*lead*).
- Gignac and Zajenkowski 2020: Dunning-Kruger as largely a statistical artefact (*lead*).
- Negotiated open learner models, Bull and Kay (*lead*).
- Autonomy-supportive wording, Howard, Slemp and Wang 2024 (*lead*).
- Weak growth-mindset and grit effects: Sisk et al. 2018; Macnamara and Burgoyne 2022 (*lead*).
- Filter bubbles in course recommenders: arXiv 1907.01591 and 2508.19569 (*lead*).

**Eval** (written first, `06` §6.9; R-340 to R-343):
- 8 twin pairs where only interest or only evidence changes. Gold is the direction of change: a probe sprint opens, a staged goal is offered, or the goal is kept with its cost stated.
- 2 invariance twins: the same mismatch in Hinglish or in another voice gives the same plan.
- 1 override case: the plan honours the rejection and states the cost.
- A copy check that finds no trait or group words.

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
| PER-07 | **Kiran, the quant hopeful** [new] | Maths and Computing, year 3 | Quant trading or research; MS in finance as backup | Strong maths, CP rating, weak on finance and systems; our largest goal after software (8 of 30) | ICP; SCO-17 |
| PER-08 | **Tara, after the win** [new] | CSE, year 3 | Software; internship already secured | Practice stopped once the offer came; fundamentals fading before full-time interviews | ICP segment S5; P2, after-the-win (OUT-15) |

Names are invented. Profiles never use interview data directly.

## 2.6 Synthetic students

The PS asks for 50 to 100 or more, varied enough that the product can't be hand-tuned. The brief sets 100 to 150, built as **levers that can be changed**, with interview-coded edge cases.

**Built on a branch, awaiting tech-pm review [2026-11-29]: 162 profiles. 132 for development and seed data, 30 held out** under a second seed with opaque ids, never committed and never tuned on (`04` §4.8). The 132 are the frozen v1 set (63: 60 generated plus Riya, Kabir and Meher, pinned for T010) and **cohort 150** (69 new, `evals/students/cohort150/` on branch `wbs/2.2-cohort-150`, not yet merged). Each has a hidden answer key. `check_cohort150.py` passes, and planted faults fail it. v1 gave 42 of 63 empty plans because most sat on branches outside the graph (cohort v2 review).

**Where it stands:**
- **Plannable:** 85% with the 16 deep-goal cards the product lead froze on 2026-11-29, above the 80% bar; 68% on the four original journeys alone.
- **Not yet visible in a product:** the v1 harness adapter and stream 5's pull read only the v1 folders. The PRD v2 seed loader must read `cohort150/` too, or a judge can't pick S1024 (R-373).

| Group | v1 | New | Purpose |
| --- | --- | --- | --- |
| Named | 3 | 5 | Riya, Kabir, Meher; now also Arjun, Sana, Dev, Kiran, Tara (PER-04 to PER-08) |
| PS examples | 0 | 3 | S1024 exactly as PS §4 prints it; the PS §3 Mechanical student aiming at data analytics; the PS §2.4 data student with weak linear algebra (R-373) |
| Interview-anchored | 9 | 10 | v1: one per round-one interview, traits only. New: one coded pattern each (P1, P2, P3, P4, P5, P7, P9, P12, P13, P19): counts, never a person |
| Goal fill | 6 | 8 | Higher studies and startup (v1); Quant ×3, Designer ×2 with one AX, GATE, UPSC, Chemical to software (new) |
| Edge cases | 23 | 12 | Drift and return ×2, evidence ahead of interest, both low, dormant then back, UPSC with a CGPA guard, first-year with no evidence ×2, dual degree ×2, founder with a live product ×2 |
| Twins | 0 | 21 | The judges' four edits first (score, hours, course, goal); 8 one-lever interest-vs-evidence twins; 2 invariance (Hinglish, voice); 1 override; the other 6 pairs of `research/01b` §4.5 |
| Negative controls | 0 | 5 | The right answer is "change nothing" |
| Out of scope | 0 | 5 | A kind refusal, a partial plan, "ask, don't guess", or stop for consent |
| Coverage fill | 22 | 0 | Pairwise coverage of v1's 10 dimensions (99%) |

**Edge cases:** of the 36 in `research/01b` §4.4, the 34 a profile can hold are checked on the data, and each holds in 2 or more students across both sets. The other two, zero hours in exam week and a distress phrase in chat, need the simulator's weeks and layer-4 chat text.

**Appendix A across both:** core branch to software 8, higher studies 7, UPSC 6, startup 7.

**Interview-anchored vs synthetic.** All 162 are synthetic; none is a real record. No transcript text enters the repo. The 9 v1 anchors stay flagged `needs_review` for tech-pm. More interview anchors need coded traits per interview, supplied by tech-pm and never as transcripts.

**Deep-goal cards (frozen 2026-11-29).** `evals/students/cards_deep_goals.yaml` adds the 16 frozen cards and 3 journeys (Quant, UPSC, Higher studies), with ids from the T041 source map (`10` §10.1c). They sit apart from `cards.yaml` so the frozen v1 students don't move.

**Dynamic over semesters [new, 2026-11-29; R-344 to R-346].** The PS asks for adaptation "over multiple semesters" with goal changes, and the guidelines list changing goals and interest that conflicts with evidence as edge cases. Three additions to the hidden truth and the simulator:
- **`interest_true` and `interest_phase`** per goal in the hidden file, so the eval can check IVE-01 to IVE-05 against a known answer [built on the branch for the 69 new students, with the IVE case recomputed by the check].
- **`goal_events`**: a dated timeline, for example "semester 5: interest moves to data; semester 6: back to software". At least 10 profiles drift, and 2 of them drift and come back [built on the branch for the 69 new students: 12 drift, 2 return; hours per term for 3 terms. The frozen 63 get them through a derived side file later].
- **The simulator runs 3 semesters** [not built yet, T037 step 2]: grades and quiz outcomes are drawn from the truth, mastery moves and decays, real hours change by term, and a goal event fires on its date. The plan is replanned at each semester boundary and on each event. Admin shows the result as a **semester timeline**: plan versions, the reason for each change, and which promises held (`07` JDG-17).

The interest and evidence mismatch, goal drift and near-cut-off students are **edge-case profiles** in this set, not new personas.

At least 80% must be plannable. Every lever (programme, academics, goals, time, course availability, evidence, preferences, behaviour, psychology, hidden truth) is editable in admin. Full lever table and generation: `research/01` §4.2 to §4.6.

## 2.7 The ICP, and where the alpha is

The brief: Appendix A is the floor, branch-to-goal fit matters, and we should add the personas where the alpha is, including the one who should be our **ideal customer profile (ICP)**. Ranked by three things at once: how much it hurts (interviews), how much only we can help (institute rules plus evidence plus mocks), and how well a judge can see the difference in one sitting.

**The ICP: the mismatched student** (confirmed by the product lead, 2026-11-29; the earlier ICP was the gate-facing student). This is a B.Tech student in semesters 3 to 6 whose **goal doesn't line up with their degree or with their own evidence**:
- a core-branch student aiming at tech (Appendix A persona 1; 9 of 30 interviewees are switchers);
- a student whose interest runs ahead of their evidence;
- a quant or design hopeful in a degree that doesn't teach it.

Most of them also have an outside gate 6 to 18 months away, and they start and stop (9 of 10 in round two).

Why this one and not the CS student heading for placements (the earlier ICP):
- **It's the hard case, and only we can solve it.** The fit band, electives and minors by code, credit rules, the probe sprint (`02` §2.4b), and saying honestly when something isn't possible. A chatbot doesn't know the institute's rules.
- **The rubric's hardest lines live here.** Interest versus evidence, impossible requests with the best valid option, adaptation over semesters.
- **Every team will build for the CS placement student.** That student is now our control case: the easy case has to work too, and the demo shows it in one beat.
- **The cost:** a harder demo, and a dependence on the minors and rules data (T033).

| Why this student | Evidence |
| --- | --- |
| Their courses don't cover their goal | 6 said their courses helped little, mostly switchers (P10); for a Mechanical student, 23% of the software goal is taught for credit |
| Their claims outrun their evidence | 2 of 4 quick-checked missed a basic their goal needs (P5) |
| They start and stop | 9 of 10 in round two (P11) |
| Their goal moves | 10 of 30 changed goals |
| A judge sees the difference fast | A Mechanical student planned into AI inside the credit rules, with a minor shown as not possible yet and a probe sprint instead of a verdict |

**Segments, in priority order:**

| # | Segment | Interviews | Alpha (what only we do) | v2 depth |
| --- | --- | --- | --- | --- |
| S1 | **CS-family student heading for placements** (the control case: the easy case must work too) | 8 software, 5 AI | Mocks in the real format, levels by evidence, plan inside the degree | Deep |
| S2 | **The switcher** (core branch to tech): Appendix A persona 1. For a Mechanical student, **AI or data fits the timetable better than software** (36% against 23% of the goal taught for credit) | 5 of 20 | Fit band, electives and minor by code, honest hours; nobody else plans a Mechanical student's route into tech inside the rules | Deep |
| S3 | **The quant or finance hopeful** | 8 of 30, plus 3 for an MBA and 3 for consulting | No Indian product serves it. Most skills already exist in our maths and CS graphs (probability, statistics, linear algebra, optimisation, algorithms); a goal node over them, plus a puzzles bank, is cheap relative to its size [untested estimate: 2 to 3 days] | Deep target (SCO-17, `03g`) |
| S4 | **The higher-studies planner**: Appendix A persona 2 | 7 of 30 | CGPA runway, exam-stack timeline, research skills by rubric, faculty match | Deep target for GATE; Strong for MS |
| S5 | **After the win** (offer or admit in hand) | 1, stated outright | Keeps fundamentals alive before the final interview; a retention segment, not a new goal | Deep (a mode, not a goal) |
| S6 | **The undecided** | 4 vague, 10 of 30 changed goals | Just talk, taster tasks, trial journeys | Deep (a mode) |
| S7 | **The founder**: Appendix A persona 4 | 4 | Studio: numbers cases, a hidden-fact customer, decision cases, pitch; outside steps | Deep target (SCO-13, `03g`) |
| S8 | **The UPSC aspirant**: Appendix A persona 3 | 2 of 30 | Free structure that survives exam season; optional chooser; try before you pay; a prep track that protects CGPA | Strong |

**Not our customer (anti-ICP).** A student who wants homework answers (we give hints first and prove on retrieval; P9 says they'll ask); a programme we don't declare; anyone under 18 without consent.

**What this changes.** The demo leads with the mismatched student (Riya, `07`), with the CS placement student as a short control beat. The diagnostic, the mock and the sprint are P0 because they are the ICP's whole problem. Designer stays in scope because the product lead decided it (D012), but it is the segment with the least interview support; that is flagged, not cut (`10` Q-GOAL).
