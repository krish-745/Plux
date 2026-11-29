---
part: 03c
title: A day with Plux, and the loops that bring students back
owner: product-lead
read_when: "You need how a student actually uses Plux day to day and over the first month, or the product, retention and growth loops"
depends_on: "03-experience.md; 03b-plux.md; 04b-board-tools-and-todos.md"
---

# 3c. A day with Plux, and the loops

## 1. A weekday for the ICP

Riya: Mechanical, year 2, leading journey software, exploring AI and data (her fit band shows AI and data fits her timetable better, which is exactly what her first checkpoint will weigh; Q-RIYA); 8 hours a week; her when-then moment is "after dinner" (WHEN-01). Desktop first; nothing here needs a phone layout.

| When | Where | What happens | What the engine gets |
| --- | --- | --- | --- |
| First open of the day | Today, the session-start line [new, `03f` §4] | At most one continuity line, chosen by code: "{course} mid-sem is done. How did {skill} go?" if an exam passed, else "Last time you paused at {step} in {skill}. Pick it up there?" Nothing if she opened with a task | A follow-up closed; "Shaky" reorders the week |
| Between classes, 4 min | Today → **Daily Deck** | 3 recall cards (two hold their reviews, one drops a rung), the chocolate problem skipped, an insider card on what a data-analyst online assessment usually has | 3 checks, 1 skip, confidence taps, calibration ratio |
| After a lab class, 2 min | Today → **Class recap** [new, CLS-01] | Plux knows her timetable, so after Thermodynamics she gets two quick questions on today's lecture topic | Evidence on a **degree** course: protects CGPA, not only the goal |
| After dinner, 10 min | **Board** | One lesson on probability trees: Plux draws, her pencil points, Riya misses once, walks it, passes the variant alone; the card moves to Intermediate | 5 to 8 events, a level change, points |
| After the lesson | Today → **Coming up** | Plux suggests one to-do: a 12-minute lecture segment on conditional probability before Thursday's quiz, with a 2-minute check when she's back | A proposed to-do, accepted |
| Any time | Dock | "Why is linear algebra before ML?" Plux answers from the plan's path, with a source, and returns to where Riya was | Nothing written; a memory if she says something durable |
| Any time | Dock | She types "shifting hostels this weekend". The weekend dose shrinks at once (TODO-05); on Monday, once: "After the hostel move, an easy start. One review?" Never asked about again (`03f` KNW-27, KNW-28) | A `life` row that expires a week after the date |

Riya never sees a list of ten things. Every screen has one primary action (v0.2 HOME-06), and the day ends with the stop line when her time budget is used (ECO-06).

## 2. A week

| Day | Moment | Loop gear |
| --- | --- | --- |
| Monday, first open | **Weekly reckoning**: three lines (planned, proven, changed) and up to three change cards; "anything you did outside I should know?" (OUT-13); at most one pattern from the last 4 weeks ("{missed} of {total} missed decks fell on fest days. Smaller deck on those days?", `03f` KNW-25); the semester arc is rebuilt here, lazily | Week |
| Monday to Friday | Deck and class recaps on weekdays; two or three Board sessions; one or two to-dos | Session |
| Wednesday | A recalibration probe of 2 or 3 interleaved questions sits in the deck (LOOP-20) | Session |
| Friday | A quest with a true deadline (a timed set before Sunday's contest) | Week |
| Weekend | A **timed mock** (every 2 weeks; weekly in the last 6 weeks before a gate), or a voice mock interview | Week |
| Every 3 and 7 days | Bronze and silver packs charged by proof-days | Session and week |
| Exam weeks | **Campus weather**: reviews only, 5-minute keep-warm dose, streak frozen, class recaps turn into exam sprints | Semester |

## 3. The first month

| Day | What happens | Why it matters |
| --- | --- | --- |
| Day 0, about 10 minutes | In this order (LOOP-21): Plux introduces herself. "What could you teach a junior?" → a 3-question test-out that can prove the card (first evidence in under 3 minutes). Then the goal. Rapid fire on the goal's top skills finds one gap, with no score shown. First 5-minute Board lesson, starting with its check (LOOP-29). Only then: the fit band, the when-then moment and week target (WHEN-01, ECO-04), and the trail with a head start. The session ends by booking the next one (REM-02). | Time to first evidence under 3 minutes, first proof under 10 (LOOP-21); a win before any question about the future; endowed progress |
| Day 0, after the lesson | Chalk tier 1 and the First try stamp, usually (ECO-11, ECO-12) | The first reward lands in the first session |
| Day 1 | First Daily Deck at her moment | The habit starts on her own trigger |
| Day 3 | First bronze pack (if 2 proof-days) | First variable reward, earned |
| Day 7 | First week kept (ECO-04), around chalk tier 3; first weekly reckoning; silver pack; the first mock is placed on the plan, short and early (MOCK-01) | Adaptation becomes visible; the gate becomes real |
| Day 10 to 14 | First re-check probe; first proactive to-dos accepted and returned | Outside work becomes evidence |
| Day 14 to 21 | First mock. A weak section opens a sprint with reasons; a strong one skips content | The ICP's whole problem, solved once |
| Day 30 | Gold pack with a boss challenge and a recap of the month; a light checkpoint (the Fork if she holds two journeys) | Fresh-start landmark; explore then converge |
| Any day after a gap past her lapse line | **The comeback** (CMB-01 to CMB-03): one warm-up question she'll likely get right, the Comeback stamp, one optional "what got in the way?", then a smaller Today. No missed-day count, no backlog | The strongest pattern in our interviews is starting and stopping (P11, 9 of 10). Coming back must cost nothing |
| First visit of a new semester | Plux reads last semester's arc once: "Last sem: {proven} cards proven, {skill} the hard one. Start there?" A goal older than 90 days gets "You picked {goal} in {month}. Still the plan?" (`03f` KNW-24) | A fresh-start landmark that remembers |
| Day 66 to 70 | The habit milestone (ECO-07); a steady student reaches chalk tier 10 around here (ECO-12) | The window the product protects ends with the biggest reward |

### 3.1 How day 0 gets there fast (LOOP-21, `03` §3.1)

1. **Proof before the goal.** Plux says hello, asks "What could you teach a junior?" (LOOP-23), and gives three questions on it. The goal question comes after, so the student holds a proof before saying anything about their future.
2. **Code picks the test-out topic** from the student's claim most likely to be true (the highest prior among their claims).
3. **The test-out can prove the card.** Its three items are written to meet CARD-09 (two strong passes on different items, one an unseen variant), so passing it reaches Intermediate.
4. **A path for a student who claims nothing:** a 3-minute Board micro-lesson on one first-year skill the goal needs, then a check, which ends at Beginner.
5. **Everything else waits.** The fit band, the when-then moment and the trail come after the first lesson, when the student has a reason to care.

## 4. The loops

### 4.1 The product loop

Plan → Do → Prove → Adapt, at three speeds (v0.2 §4), now fed by more modalities and more events:

```
 goal + degree + evidence ──► plan (code) ──► one next step ──► do it (Board, deck, mock, voice, outside to-do)
          ▲                                                              │
          └── adapt (code, change cards) ◄── evidence with strength ◄────┘
```

### 4.2 The data flywheel (our moat)

More events per minute → better calibration → plans that feel right ("it knew what I didn't") → more return visits → more events. Every mechanic in the game layer is judged by whether it **adds evidence** to this loop: the deck adds reviews and calibration, packs reward proof-days, to-dos bring outside work back as checks, voice adds spoken evidence, the when-then plan makes the loop turn daily.

### 4.3 The retention loop

| Trigger | Action | Reward | Investment |
| --- | --- | --- | --- |
| Her own when-then moment; the session she booked last time (REM-02); a card fading; a real exam's countdown (EXM-02); a change waiting in the tray | The first question (LOOP-28), then the deck (4 minutes) or one Board session | A card moves; a level; "+{points}" with a stamp; the week's ring; a chalk tier filling; Plux names the evidence | Proof, calibration, a memory the student can see and forget (`03f` KNW-33), a promise they asked her to hold them to (KNW-21), a to-do accepted, the next session booked |

What we deliberately don't use: guilt, fake urgency, leaderboards, chance rewards that cost anything (PRN-08, NOT-04).

**When the loop breaks, the comeback restarts it.** With no push allowed, a lapse can't be fixed by reminding harder. Two things carry it instead. Before she leaves, the booked session (REM-02), real exam dates (EXM-02, EXM-03) and class recaps (CLS-01) give her reasons to return that aren't us nagging. When she returns, the thread is picked up where it stopped (`03f` §4.1), never by counting the gap, and the comeback (CMB-03) makes the first minute a win and the plan smaller, and asks once what got in the way. Measured by M-25 and M-25b (`06`).

**Reminders without an outbound call** [new, REM-01]. Push notifications need an outside push service, which PS §5 rules out. Instead: (a) Plux's session-start line and the desk carry everything waiting; (b) **"Add to my calendar"** downloads an `.ics` file of the student's study moments, mock dates and deadlines, created locally and imported by the student into whatever calendar they use, with no network call from us.

### 4.4 Growth loops

All work inside one institute's deployment, with no outside service.

| Loop | How it turns | Guard |
| --- | --- | --- |
| **Shareable proof** | The chocolate problem's spoiler-free result line and the semester recap are copied or downloaded and shared in batch groups; friends join to try today's problem | Copy-to-clipboard and image download only; nothing about rank or grades |
| **Batch goal** | Everyone on the same goal and programme fills one weekly meter; new students raise it | No individual ranks (ECO-05) |
| **Study buddy** [new, BUD-01] | Two students on the same deployment link with a code; each sees the other's streak and proof-days (never marks or answers); a shared pack charges when both are active | Opt-in; either can unlink; no messaging feature |
| **Seniors' knowledge** | Seniors add insider cards and "path like mine" notes; reviewed before they appear | Reviewed; labelled by origin; anonymised |
| **Question flywheel** | A student who proves a card may write one question for it; it enters review, then the bank; a thicker bank lets more cards be proven, which brings more students to the Board | Never live before it passes the gates (R-210) |
| **The institute loop** | Admin keeps the catalogue current; every edit re-plans affected students with a change card; good data makes better plans, which earns the institute's trust | Edits audited; sources kept |

## 5. Gaps found, and features that fill them

| Gap | Feature | Priority |
| --- | --- | --- |
| The degree's own classes barely appear day to day; CGPA matters late (P7) | **CLS-01 Class recap**: after each timetabled class (from `seed/timeslot.csv`), two quick questions on that lecture's topic; the degree courses get evidence and exam sprints start from it | P1 |
| No way to be reminded without an outbound call | **REM-01** session-start line plus an `.ics` export | P1 |
| Learning alone; peer influence drives goals (P4) | **BUD-01** study buddy, opt-in, no messaging | P2 |
| Students don't know what to do after a win (P2) | After the win (OUT-15) | P2 |
| Exam crunch has no tailored artefact | **CHT-01 Cheat sheet**: at a sprint's end, one page from the student's own weak spots and past papers, downloaded locally (v0.2 Later). Now a Notebook view (`03` §3.15 NB-08, R-184) | P1 |
| "I learnt something in class" has nowhere to go | **CAP-01 Quick capture** in the dock ("learnt Bernoulli today"): becomes a claim plus a check in tomorrow's deck | P1 |

These are added to the register as R-161 (CLS-01), R-162 (REM-01), R-163 (CAP-01), R-217 (BUD-01) and R-218 (CHT-01) in `05b`.
