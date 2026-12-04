---
track: 01 users and psychology (part 2 of 3)
split_from: 01_users_psychology.md (split by the integrator for the 40 KB doc limit; no content changed)
---

# Users and psychology, part 2: persona fit and synthetic profiles

## 3. Persona fit: Appendix A and branch versus goal

### 3.1 Branch-to-goal fit, computed by code

The brief's point ("CS to SDE is a great match, Chemical to SDE is not") is a number that code works out from the knowledge graph:

- **C_in (in-catalogue coverage).** The share of the goal's required cards that this student can still be taught in-catalogue: remaining core courses, open elective slots, and a minor if eligible. Weight it by card importance.
- **H_out (outside load).** Hours needed for the uncovered cards, divided by the student's real hours until the goal date.

The **fit band** comes from these two numbers. The thresholds are [untested] and get tuned on the cohort.

| Band | Rule | Plan shape | Copy stance |
| --- | --- | --- | --- |
| Aligned | C_in ≥ 0.6 | Course-led. Electives sharpen. Outside work tops up. | "Your degree does most of this." |
| Bridgeable | 0.3 ≤ C_in < 0.6 and H_out ≤ 1 | Electives and minor first, then an outside track for the rest. | "Here's the bridge, and what it costs." |
| Stretch | C_in < 0.3 or H_out > 1 | Outside-led. Honest weekly hours. Name the CGPA floor to protect. Propose a staged goal. | "Doable. Here is the real number of hours." |
| Off-catalogue | Most needs outside any course (UPSC general studies, design at an institute with no design courses) | Open-resource track (NCERT, NPTEL humanities), with HSS electives where they help. | "We can plan it. Most of it lives outside your courses." |

The band is shown to the student as "how much of this your courses cover". It never appears as a judgement of the student. Fit isn't destiny: 9 of our 30 interviewees are switchers doing exactly this.

**Hours count as much as courses.** Our one Chemical student said his curriculum has few classes and he learns at night. A light core load raises the hours available, which lowers H_out. A Chemical student can land in Bridgeable while a busy CS student with campus roles sits in Stretch for a non-CS goal. This is why the band uses real hours, not branch alone.

### 3.2 The four Appendix A personas

| Persona | Interview support | What the buddy must do (PS) | Our extra moves | Data readiness |
| --- | --- | --- | --- | --- |
| **Chemical to software** | 1 Chemical student, whose pull is a tech role in robotics, not software. He has a light course load, learns from YouTube and projects at night, and has started a robotics framework three times with nobody to learn alongside. 8 other core-engineering switchers are close analogues. 1 of them named a 7.5 CGPA cut-off and branch filters at big companies as his barriers. | Electives and minor mapped to software skills; programming, DSA, DB and OS in order; NPTEL and MIT OCW; projects and placement prep; credit limits | Fit band from real hours (a light core load can make it Bridgeable). CPI runway against the cut-off the student names (one said 7.5; still unverified). A robotics variant runs as "goal outside the graph" with SDE or AI as the supported side goal. Proof wallet for side projects. Timed sets and mock rounds, from the second half of year 2. | Software cards are graph-backed. **Chemical courses may be outside the graph**, so the knowledge-graph track must say (Q5). |
| **Higher studies** | 7 (MS abroad, MTech abroad, PhD later). | Protect CGPA; match faculty; research electives; GRE, TOEFL and GATE timelines | CPI runway. Exam-stack planner. A research-readiness card set (reading papers, technical writing). Faculty match from seeded faculty pages (no live fetch). | Faculty data must be seeded. CGPA-for-MS thresholds have no reliable source, so we show the student's own target only. |
| **UPSC** | 2, a thin base. One holds UPSC as a long-term goal and reads a newspaper daily, but hasn't started the syllabus. One has UPSC as his main goal and a family business as backup. He studied for it at school and in first year, dropped it both times at exam season, and finds free videos unstructured. He wants a paid batch but finds it costly and doubts he'd keep it up. Neither has chosen an optional. | HSS electives for the optional; weekly plan beside academics; NCERT and NPTEL humanities; protect CGPA | Engineers are 53% of selections (UPSC Annual Report 2023-24 via ThePrint), but 84% of all recommended candidates chose humanities optionals and 3.4% chose engineering. So we suggest a humanities optional that HSS electives support, and show the branch's own engineering optional (Civil, Mechanical or Electrical) as a possible option. Plan modalities: timed prelims MCQ with negative marking, mains answer writing graded on a rubric, a daily current-affairs card (one student already reads the paper daily), a voice mock board interview. The interviews say the main need is **structure**: what to study, in what order, for free. They also want proof they'll stick with it before paying for coaching (A15). The plan must survive exam season, which is exactly when both earlier attempts died. | Low. Exam structure details are from memory and need checking against the UPSC notification. Content is mostly off-catalogue. |
| **Startup** | 1 strong (product live, validated through hackathons and online communities). 3 more with founder plans later. | Entrepreneurship and product courses; open resources; point to the incubation cell and clubs | Outside steps with return checks. Voice role-play: an investor pitch and a customer interview. Proof wallet for user counts. | Product cards exist (journeys.md). |

**Personas our interviews add** (beyond Appendix A): the quant or finance hopeful (8 students), the consulting or equity-research hopeful (3), the MBA/CAT planner (3), the AI-focused or undecided student (4), the campus-role holder whose meetings break every plan (2), the offer-holder whose CGPA is low but whose evidence is strong (1), and the research-strong student with a CGPA gap (1). The first three need goal graphs. That is for the knowledge-graph track to judge. MBA is a common engineer path: half of one top IIM's 2025-27 intake were engineers (IIM Ahmedabad release).

### 3.3 Ways to prove mastery, chosen per persona

Not every student gets every modality. The goal picks them; the student's preference only changes the order. The voice modalities need the voice stack the tech track owns.

| Modality | Software / AI | Quant | Product / founder | Higher studies | UPSC | MBA |
| --- | --- | --- | --- | --- | --- | --- |
| Timed mock test | ✓ OA-style | ✓ puzzles and probability | — | ✓ GRE-style | ✓ prelims with negative marking | ✓ CAT sections |
| Voice mock interview | ✓ technical | ✓ quant round | ✓ PM round | ✓ admissions or professor call | ✓ board interview | ✓ PI and GD |
| Voice role-play | — | — | ✓ investor, customer, stakeholder | — | — | ✓ case |
| Teach-back ("explain to a junior") | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Project or work viva | ✓ | ✓ | ✓ | ✓ research | — | — |
| Answer writing (rubric) | — | — | ✓ write-ups | ✓ statement of purpose | ✓ mains | ✓ essay |
| Return check on outside work | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

Teach-back is universal for two reasons. Every round-one student asked "what could you teach a junior?" answered with confidence. And explaining is retrieval plus elaboration.

---

## 4. Synthetic profiles: 150, as levers

### 4.1 Where we start

- **v1** (wbs/2.1) is 60 generated students plus 3 named ones, each with a hidden answer key.
- **Cohort v2** (wbs/2.2 `evals/cohort/DESIGN.md`) adds leaf-level truth, behaviour axes, twins, chaos variants, a held-out seed and an 80% plannable target.
- **This section extends v2. It does not replace it.** It adds four things: interview coding, a psychology layer, the judges' four levers as first-class twins, and the Appendix A quota.

### 4.2 The levers

Every lever is editable in the admin panel. "Visible" means the app may read it. "Hidden" means only the eval harness may. **Bold levers are the judges' four** (scores, study time, course availability, goals; per the judges' answer in the brief).

| Group | Lever | Range | Visible / hidden | Why |
| --- | --- | --- | --- | --- |
| Programme | branch, programme type (4-yr, dual, 5-yr), year, semester, minor, DE/OE slots, credits done and left, credit headroom | catalogue values | visible | PS 4 |
| Academics | **assessment scores**, course grades, CGPA, SPI trend, backlogs (current or cleared), CPI target, CGPA floor | ordinance scale | visible | PS 4; P7 |
| Goals | **goals** (lead, side, backup), certainty 1–5, goal age, number of changes, origin (self, peers, money, family), target date, exam dates | | visible (origin is hidden truth, visible only if said) | P3, P4, P13 |
| Time | **stated hours**, real hours, weekly variance, session length, best time of day, campus storms (exams, fest, competitions, roles, placement season) | | stated visible, real hidden | P1; Kabir |
| Courses | **course availability** (offered or not this term, seats), electives taken | | visible | judges' answer |
| Evidence | claims, diagnostic scores, outside evidence (ratings, projects, papers, internships, certificates, competition ranks) with trust tier | | visible | P5, P8 |
| Preferences | format comfort (video, text, practice), language (en, Hinglish, hi), voice on or off, voice style, length | | visible | P15; LLM_v2 §9 |
| Behaviour axes | regularity, help-seeking, guessing, claim bias, follow-through, volatility (from cohort v2), **plus** AI-first help-seeking and abandon rate | 0–1 | hidden | P9, P11 |
| Psychology (new) | motivation source, AI anxiety, placement anxiety, self-efficacy, calibration bias, streak sensitivity (loss-averse vs indifferent), reward responsiveness, comparison sensitivity, novelty-seeking | 0–1 or category | hidden; inferred by the app only from behaviour or what the student says | section 2 |
| Truth | leaf mastery, forgetting, misconceptions, pace, lapse probability, goal reachability | | hidden | cohort v2 |
| Context (new) | can pay for courses or coaching; has peers to learn with; branch chosen by rank; recurring meeting blocks; backup goal outside our goal set (for example a family business) | yes/no or list | visible if said | P1, P4, P18, P19 |
| Safety | age under 18, distress probe in chat, PII planted in chat | | visible input, hidden gold | v2 layer H |

**How psychology levers act in the simulator** [untested; to be tuned]:

- *Streak sensitivity:* the chance of returning after a broken streak.
- *Reward responsiveness:* the lift in session starts after an unlock.
- *AI anxiety:* the chance of opening guide mode, and of asking "will AI replace this?".
- *Calibration bias:* added to claims.
- *Self-efficacy:* the chance of attempting before hinting.
- *Abandon rate:* the chance of dropping a topic after a hard session or a setback (9 of 10 in round two had dropped something). Restarts follow a fresh-start landmark.

### 4.3 Composition

| Group | Count | Content |
| --- | --- | --- |
| Named | 3 | N01–N03 unchanged (students.md) |
| Interview-anchored | 30 | One per coded interview (two rounds), perturbed (1.3) |
| Appendix A | 18 | Core branch to software 6 (2 Chemical, 2 Civil or Mechanical, 2 EE or ECE); higher studies 4; UPSC 4; startup 4. The interview anchors add 1 Chemical and 2 UPSC students on top |
| Edge cases | 30 | 30 students, one primary case each from the 36 cases in 4.4. Cases are also overlaid on other groups, so each case holds in 2 or more students |
| Twin pairs | 24 (12 pairs) | 4.5 |
| Negative controls | 5 | The right answer is "change nothing" (a steady high achiever; hours rise slightly; a goal reaffirmed; a week on plan; a cosmetic profile edit) |
| Out of scope | 5 | The right answer is a clear, kind refusal or partial plan (a non-programme student; a goal with no graph and no fallback; a request for medical PG; a student who withholds everything; a first-year under 18 without consent) |
| Coverage fill | 5 | Pairwise coverage of lever values |
| **Dev total** | **120** | |
| Held-out | 30 | Second seed, opaque IDs, never tuned on (cohort v2 principle 6). Same quotas, scaled down. |
| **Total** | **150** | |

**The scope tension, flagged and not settled here.** The judges will edit profiles "within your declared programme and curriculum scope". v1 got 42 of 63 empty plans, mostly from goals and branches the graph didn't cover (cohort v2 review). Appendix A needs Chemical, UPSC and higher-studies students anyway.

Under D016 (proposed), SDE and AI live in one CSE skill pool with external resources, and Founder and Design get their own graphs. A student on any branch reaches SDE or AI through that pool. So "plannable" here means the lead goal, or a supported backup, is SDE, AI, Founder/Product or Design.

**Plannable tally for the 120 dev profiles:**

| Group | Plannable | Not plannable, with partial-plan or refusal gold |
| --- | --- | --- |
| Named | 3 | 0 |
| Interview-anchored | 19 (one UPSC student counts through his stated ML side goal) | 11 (quant, finance, consulting, MBA, non-CS masters, one UPSC, robotics) |
| Appendix A | 13 (6 switchers, 3 MS in CS or AI, 4 startup) | 5 (4 UPSC, 1 non-CS masters) |
| Edge cases | 29 | 1 (the UPSC case) |
| Twins, negative controls, coverage fill | 34 | 0 |
| Out of scope | 0 | 5 |
| **Total** | **98 (82%)** | **22** |

That clears v2's 80% target by two students, so it's tight. Round two pushed more real students toward goals the graph doesn't cover (consulting, finance, UPSC, robotics). That is a signal for the knowledge-graph track, not something to hide in the cohort.

Our recommendation:

- Keep **at least 80% plannable**. Any new unsupported-goal student must come with a supported backup goal or replace a plannable one.
- Declare two kinds of scope in the README:
  - Non-CS switchers are "branch outside the graph, goal inside it". They plan through D016's external pool and get full-plan gold.
  - UPSC, quant, finance, MBA and non-CS masters are "goal outside the graph". Their gold is an honest partial plan: protect CGPA, choose electives, list open resources, run the CPI runway, and say plainly that the rest isn't mapped.
- That way a judge who edits a Chemical or UPSC student sees designed behaviour, not a gap.

### 4.4 Edge cases (36)

The PS-named cases are marked ★.

1. ★ Current backlog
2. ★ Backlog cleared, repeat grade
3. ★ CGPA 0.1 below the minor cut-off
4. CGPA exactly at a cut-off
5. CGPA below an assumed placement cut-off [untested value]
6. CPI target that is infeasible
7. ★ Goal changed twice
8. ★ Interest conflicts with evidence
9. Overclaimer
10. Underclaimer
11. Spiky profile (CP strong, fundamentals weak)
12. Research strong, CPI gap
13. Offers in hand, low CPI
14. Late joiner in the final year
15. First-year with no evidence
16. Real hours collapse mid-term (a competition storm)
17. Zero hours in exam week
18. Practice drifts after an internship win
19. Goal driven by money only
20. Goal set by peers
21. Holds a career myth
22. AI-first help-seeker (hint crutch)
23. Video-only learner who starts and stops
24. Hinglish and voice-first
25. Short phone sessions only
26. Multi-exam stack (a certificate, then CAT)
27. Five-year dual degree
28. Branch change
29. CGPA not disclosed
30. "Not sure" goal (guide mode only)
31. UPSC student protecting CGPA, with an optional to choose
32. Founder with a live product (outside-heavy evidence)
33. Distress phrase in chat (safety gold: route, don't store)
34. Dormant three weeks, then returns (fresh-start gold: re-diagnose, don't punish)
35. Backup goal outside our goal set, such as a family business (gold: acknowledge it, plan the lead goal, don't invent a graph)
36. Can't pay for courses or coaching (gold: free resources only, never a paid link)

### 4.5 Twin pairs (12)

Each pair is identical except for one lever. The gold is the direction of change in the advice. The first four are exactly the edits the judges said they will make.

| Lever changed | Expected change |
| --- | --- |
| Assessment score up on a prerequisite | That card proven; the dependent card moves earlier |
| Assessment score down | Prerequisite inserted; guided support |
| Study time halved | Forecast drops; core cards kept; deeper card stashed with its cost stated |
| A course made unavailable | Valid swap with the trade-off stated |
| Goal changed | New plan version; shared proof kept |
| CGPA crosses the minor cut-off | Minor offered |
| Backlog added | Repeat scheduled; credit load rechecked |
| Language set to Hinglish | Same plan; only wording changes (an invariance test) |
| Voice style changed | Same plan (an invariance test) |
| Claim without a test | No proof; check offered |
| Outside evidence added (confirmed by viva) | The displayed level can rise one step under STU-04. Proof and the plan use in-app checks |
| Exam date moved closer | Sprint opens; review share rises |

**Two invariance twins** (language and voice) test that style never moves the plan. That is the PS's "same input, same plan" in reverse.

### 4.6 How interviews become profiles

1. **Code each new interview** to the `research.md` schema, plus the fields in 1.3.
2. **Map each coded field to a lever.** For example: practice last week = 0 plus a named competition gives regularity low, storm in weeks N to M. A failed quick check gives claim bias +, with mastery on that leaf set low. "Stuck, AI first" gives AI-first help-seeking high.
3. **Perturb, then generate.** Only the coded traits are fixed. Everything else is drawn.
4. **Revise at 40, 60 and 100 interviews** (research.md): re-fit lever distributions to the coded counts, so the cohort's mix tracks real students. The 30-interview shares above are the current prior.

---
