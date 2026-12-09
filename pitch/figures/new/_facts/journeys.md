# Fact sheet: student journeys for the three profiles

Read-only sources. PDF pages are the printed page numbers (the report's page N = PDF page N).

## Status of the profiles (read first)

- All three are **synthetic**, not real interviewees. The report says "Three synthetic students carry the walkthrough" (5709_ux_design.pdf p2).
- Labels: "Profile A: the crammer" style labels are NOT used in the source. The source names them by ID. Use these labels:
  - **Profile A: the software switcher** = N01 (Mechanical, goal: software engineering, fallback AI engineer). Source: `data/student_profiles.json:12516` (id N01); PDF p2.
  - **Profile B: the quant hopeful** = C011 (BS Economics, goal: quant). Source: `data/student_profiles.json:3420`; PDF p2.
  - **Profile C: the founder** = S037 (B.Tech CSE, goal: build a venture). Source: `data/student_profiles.json:25771`; PDF p2.
- Designed vs generated: N01 carries the `N` prefix, which marks a hand-defined persona archetype. C011 and S037 carry `C` and `S` prefixes, which mark generator batches (`data/student_profiles_dictionary.md:8`). So N01 is designed; C011 and S037 are generated records. None is a real student.
- Real student data exists only as coded, anonymous counts: 30 interviews (PDF p2, coded on fixed fields, no quote or name kept) and an anonymous survey of 92 (PDF p2; `ops/insights/I-508-student-survey-counts.md`, cited in the report).
- `docs/product/journeys.md` and `docs/prd_v2/research/01b_personas_profiles.md` do NOT describe these three. `journeys.md:13-48` lists four different journeys (Software engineer, AI engineer, Product or founder, Designer). `01b_personas_profiles.md:32-37` lists Appendix A personas (Chemical to software, higher studies, UPSC, startup). Do not mix them with the three above.

## Profile A: the software switcher (N01)

- **Goal:** "A software engineering role at placements". Certainty: dual with fallback (AI engineer, status exploring). Source: `data/student_profiles.json:12516` (goal block).
- **Context:** Mechanical engineering, in MVP programme. 8 h a week outside classes. Budget: free only. Eligibility: computing minor at CGPA 7.5, assumed. Source: same record; PDF p8.
- **Pains:** Not written as pains in the report. The report's data: CGPA 7.4, just under the minor's 7.5 line (PDF p8, Figure 15). Software goal has 67 topics, 16 proven from the record (PDF p4, Figure 8).
- **Journey (report walkthrough order; screens from PDF pp3-9):**

| # | Stage | What they do | Plux screen | Emotion (high/low) | Where Plux helps | Source |
|---|---|---|---|---|---|---|
| 1 | Onboarding | Answers one question at a time; takes three live checks | Onboarding, then Today | not in source | Proof before any plan; the three answers move the estimate 0.09 to 0.13 | PDF p3, Fig 3-4 |
| 2 | Daily check | Opens to one first check and its time | Today | not in source | One next step, sized to time, with a "why" line | PDF p3, p5 (Fig 5) |
| 3 | Goal check | Looks at the goal beside others; sees how many topics are proven | Plan (goals view) | not in source | Goal map: proven, practising, you said so, not started | PDF p4 (Fig 8) |
| 4 | CGPA crosses 7.5 | Sees a minor course added to semester 4 | Plan (degree view) | not in source | Degree view re-plans; nothing else moves | PDF p8 (Fig 15) |
| 5 | Proof | Works a card; a pass moves it up, a miss starts the lesson | Arena, Plan (cards) | not in source | Only tested answers move a card up | PDF p5, p6 |
| 6 | Side question | Asks something off-plan | Talk or Board | not in source | Answered from notes or declined; returns to plan | PDF p7-8 |

- **Note:** the report shows no timed-practice step for N01 by name. Stage 5 uses the generic card and Arena text (PDF p5).

## Profile B: the quant hopeful (C011)

- **Goal:** "A quant trading or research role". Certainty: clear. Held 17 months. Source: `data/student_profiles.json:3420`.
- **Context:** BS Economics. Programme outside MVP depth (`in_mvp: false`), so the buddy cannot verify courses there (`data/student_profiles_dictionary.md:11`). 5 h a week; uses AI-generated practice as resource (self-declared, weak). Same record.
- **Pains:** Not written as pains. The report's data: hours cut from 5 to 2 a week (PDF p8-9, Fig 16). Topics that no longer fit are listed by name, not dropped (PDF p8).
- **Journey:**

| # | Stage | What they do | Plux screen | Emotion (high/low) | Where Plux helps | Source |
|---|---|---|---|---|---|---|
| 1 | Onboarding | Answers questions; three checks on Binomial distribution and Random variables | Onboarding, Today | not in source | Estimate moves, re-plans | PDF p3, Fig 4 |
| 2 | Daily check | Opens to the day's first check and its time | Today | not in source | One step, time-sized | PDF p3 (Fig 5) |
| 3 | Trail | Sees today's step among the skills it leads to | Plan (trail) | not in source | Trail shows the path | PDF p3 (Fig 6) |
| 4 | Hours drop | Cuts study time from 5 to 2 h a week | Plan (week) | not in source | Week shrinks in proportion (300 to 119 min); named topics listed | PDF p8-9 |
| 5 | Study week | Works the week tiles | Plan (week) | not in source | Week fills to the student's own hours (480 of 480 min for S037 as example) | PDF p4 (Fig 7) |
| 6 | Practice | Works a card or a timed set | Arena | not in source | Pass skips the lesson; miss starts where it points | PDF p5-6 |

- **Note:** the report walkthrough gives no emotion or pain data for C011 beyond the hours change.

## Profile C: the founder (S037)

- **Goal:** "Build and launch my own venture". Certainty: clear. Source: `data/student_profiles.json:25771`.
- **Context:** B.Tech CSE, in MVP. 8 h a week. Maths-plus-code resources; uses AI as a study aid (self-declared). Same record.
- **Pains:** Not written as pains. The report's data: a hackathon on a Saturday needs time moved (PDF p7). Admin sets hours to 4 a week (PDF p9).
- **Journey:**

| # | Stage | What they do | Plux screen | Emotion (high/low) | Where Plux helps | Source |
|---|---|---|---|---|---|---|
| 1 | Onboarding | Gives name, goal, programme, one thing they could teach a junior | Onboarding | not in source | Plan and first proof within minutes | PDF p3 (Fig 3) |
| 2 | Week | Fills the week to 8 h of 8 h | Plan (week) | not in source | Week fills to own hours; strip says what is left out | PDF p4 (Fig 7) |
| 3 | Schedule shock | Types "I have a hackathon this Saturday, can you move my plan around it?" | Talk or Board, then Plan | not in source | One proposal card; Approve or Not now; nothing moves until Approve | PDF p7 (Fig 12-13) |
| 4 | Memory | Returns after a reload | Plan, You | not in source | Saturday marked kept free; plan versions kept with reasons | PDF p7-8 |
| 5 | Proof | Works a timed set or card | Arena | not in source | Only tested answers count | PDF p5 |
| 6 | Admin change | Hours changed by an admin | Plan (next request) | not in source | Re-plans on the next request; not visible to the student until then | PDF p9 (Fig 17) |

- **Note:** Stage 6 is an admin action, not a student step. Keep it out of the student journey figure unless the figure is about admin.

## Plux screen names

Source for the names: the report's own text. Sources: PDF p3 (Today, Plan), p5 (Arena, Notebook, You, The Board, Talk), p7 (proposal card, Talk side questions), p9 (admin page, not a student screen).

- **Today**: one check, its time, why (PDF p3, p5).
- **Plan**: five scales (today, week, semester, degree, goals) plus the trail (PDF p3-4).
- **Arena**: timed practice and mocks where proof is earned (PDF p5).
- **Notebook**: saved lines, mistakes, notes, by syllabus (PDF p5).
- **You**: the student's pass, with lines shown or hidden by the student (PDF p5).
- **Talk**: voice and text chat (PDF p5). The report says "The Board teaches out loud, and Talk speaks too" and lists "The Board" as its own screen (PDF p5, Fig 11). **Flag:** the report does not say whether Board and Talk are one screen or two. Confirm with the product lead before the figure uses both names.
- Also named: Onboarding (PDF p3), the goal map and goals view (PDF p4), the week and semester and degree views (PDF p4), the proposal card (PDF p7), the admin page (PDF p9).

## Open items

- No emotion data exists for any profile in the report or data. Emotion columns stay "not in source" until the team adds some. Do not fill them from guesses.
- Per-profile pains are only the data points above, not stated pains.
- Stage order is the report's walkthrough order, not a measured user path.
