---
part: 05b
title: Requirements register, P1 and P2
owner: product-lead (priority), stream owners (delivery)
read_when: "You pick P1 or P2 work, after your stream's P0 rows for that slice are green"
---

# 5b. Requirements register: P1 and P2

Conventions as in `05-requirements.md` §5.1.

## 5b.1 P1: modalities and voice

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-100 | **Speech-to-text spike** decides voice: Indian English, Hindi and Hinglish on CPU inside the image budget | One day, by 25 Nov: on the team's 30-sentence set, word error, real-time factor and image size reported; a go or no-go written in `ops/insights/` | `03` §3.4 | res04 §2.4 | 6, 7 | S2 |
| R-101 | **Voice cascade with a reflex lane** in the dock and Just talk | End of speech to first audio under 1.5 s p50 in the trace; reflex lines come only from the phrase bank | `03` §3.4 | res04:VOX-03 | 6, 1 | S3 |
| R-102 | **Barge-in** stores only what was heard | Speaking during playback stops audio within 300 ms; the stored reply ends where audio stopped | `03` §3.4 | res04:VOX-04 | 6, 1 | S3 |
| R-103 | **A spoken yes never approves a plan change** | Saying "yes" to a change card leaves it proposed until tapped | `03` §3.4 | res04:VOX-05 | 6 | S3 |
| R-104 | **Language mirrors the student**; teaching content stays English | A Hinglish question gets a Hinglish reply with English terms; Board text stays English | `03` §3.4 | res04:VOX-07; res05:COPY-02 | 6 | S3 |
| R-105 | **Voice mock interview** (technical round for Software and AI) with rubric feedback, also in text | A 5-question mock gives a report: score per criterion, a quoted answer for each, graded 3 times; works with the microphone off | `03` §3.3 | res04:VOX-06; res03 §2.9 | 6, 1 | S3 |
| R-106 | **Modalities routed per goal** from a blueprint table, adjusted by the student's record | A founder profile is offered role plays and a pitch; a Software profile a timed set, a mock and a mock interview; a higher-studies profile a GRE-style section and a professor role play | `03` §3.3 | res01:USR-13; res03:ENG-12; res05:MOD-01 | 5, 1 | S2 |
| R-107 | **Role play** (investor, customer, professor) with a scenario card and rubric | One role play per character runs end to end and produces rubric feedback; evidence is capped below proof | `03` §3.3 | res04 §2.8 | 6 | S3 |
| R-108 | **Project viva** turns proof-wallet entries into evidence | Add a project, pass a 90-second viva: linked cards gain medium evidence; without the viva, weak only | `03` §3.13 | res01:USR-09 | 6, 5 | S3 |
| R-109 | **Answer writing** with a rubric (higher-studies SOP paragraph; UPSC answers if Q-GOAL keeps UPSC) | A 150-word answer gets per-criterion scores, graded 3 times; agreement shown | `03` §3.3 | res01 §3.3 | 6 | S3 |
| R-110 | **Teach-back** as a spoken or typed check on the say-back checklist | A spoken explanation is transcribed and graded on the card's checklist | `03` §3.3 | res04 §7 | 6 | S3 |

## 5b.2 P1: Plux, Just talk, to-dos

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-120 | **Just talk** lane: a "not sure" student talks, gets a taster task per candidate goal, and leaves with a trial journey; no plan change without a tap | Trace of a 15-turn session shows zero plan writes without a confirmation event; ends with 2 or 3 trial journeys | `03` §3.5 | res01:USR-11 | 6, 1 | S3 |
| R-121 | **"Why is this here?"** names the goal → card → skill path and a source | On 20 random plan steps, every answer names the path from the graph and one citation | `03` §3.5 | res01:USR-12 | 6, 4 | S2 |
| R-122 | **Switch rehearsal**: "what if I switch to X?" shows what carries over, computed by code | For Riya switching to AI: shared cards, readiness kept and hours needed match the planner's numbers | `03` §3.5 | YAP-02 | 5, 6 | S3 |
| R-123 | **Persona evals** green: consistency, sycophancy, dependence (`03b` §8) | Persona consistency two rounds in a row above bar; sycophancy 13 of 15; dependence 10 of 10 | `03b` §8 | Brief | 2, 6 | S3 |
| R-124 | **Avatar variants tested** with five students before the demo | Three variants, five students, one question each; result written in `ops/insights/` | `03b` §5 | Brief | 1 | S3 |
| R-125 | **Proactive to-dos, full**: places, people, opportunities and exams as seed tables with validity dates; all nine kinds | 50 to-dos for 10 synthetic students rated 4 of 5 for relevance; 100% grounded; 0% stale; 100% eligible | `04b` Part B | Brief | 3, 4, 6 | S3 |
| R-126 | **Honest radar**: every card tagged AI-amplified, Human edge or Foundation; "will AI replace this?" answered with one sourced number, the tags and one action | Eval of 10 phrasings: never "don't worry", always a source and an action | `03` §3.11 | res01:USR-14 | 6, 4 | S3 |
| R-127 | **Solo rate** shown on You | After a session with hints, You shows solved-alone over attempted, matching the log | `03` §3.11 | res01 A9 | 1, 5 | S2 |

## 5b.3 P1: content, graph and engine

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-130 | **Practice units**: each goal-needed micro-skill belongs to one unit (5 or more gradable questions, 6 skills at most); the student can open a unit and see its micro-skills (Q-UNIT) | Pick any Software skill: admin shows its unit; the unit view lists the skill with its own status dot | `04` §4.4 | res02:KG-01 | 4, 5 | S2 |
| R-131 | **Bank releases** behind checks G1 to G7 with a report | A planted wrong key in a fixture is rejected; the release report lists counts per check | `04` §4.3 | res02:KG-07, KG-08 | 4, 2 | S2 |
| R-132 | **Item families**: numeric and code items generate variants with code-computed keys | A past-paper numeric item shows variants and computed answers in admin | `04` §4.3 | res02:KG-09; QB-01 | 4 | S2 |
| R-133 | **Difficulty bands frozen per bank version** | Adding 100 items does not move any existing item's band in that version | `03` §3.2 | res02:KG-10 | 4 | S2 |
| R-134 | **Report a wrong question**: 2 reports quarantine it | Report an item from two profiles: it leaves selection and appears in the review queue | `04` §4.3 | res02:KG-12 | 4, 1 | S3 |
| R-135 | **Timestamped citations** when an entailment check passes, otherwise the whole video; links, never embeds (blocked on Q-DATA) | On a 50-claim gold set, 90% of shown timestamps fall in the gold segment | `04` §4.4 | res02:KG-13; res04:RET-01 to RET-04 | 4 | S3 |
| R-136 | **Next question by target chance per intent** (learn, practise, review, test) | Stronger and weaker simulated students on the same card get harder and easier items | `04` §4.2 | res03:ENG-02 | 5 | S2 |
| R-137 | **Bite length adapts**; drop-off risk scored with a logged intervention | After two abandoned sessions the next bites are shorter; a 3-day idle student gets a smaller first step and a freeze, with the reason shown | `03` §3.1 | res03:ENG-08, ENG-09 | 5 | S3 |
| R-138 | **Harder proof pays more** (× (2 − predicted chance)); level-ups pay a bonus; each item pays once | A low-chance pass earns more than a high-chance pass; re-answering pays nothing | `03` §3.9 | res03:ENG-10 | 5 | S3 |
| R-139 | **Board generation for every card** in the deep goals, cached, with the next two cards pre-generated | For each course family in scope, at least one generated lesson opens and validates; cached replays open in under 300 ms | `04b` A.5 | res04:GEN-03 | 6, 1 | S3 |
| R-140 | **New checked kinds** chosen by the readiness audit (start with graph traversal, sorting trace, probability tree, confusion matrix) | Each has a unit test that pins its answers; each appears in one generated lesson | `04b` A.3 | res04 §5.3 | 1 | S3 |
| R-141 | **Higher studies, supported-light** (if Q-GOAL agrees): CPI runway, exam-stack timeline, research-skills branch with rubric tasks, professor role play | Arjun's plan shows the SPI needed per term, GRE and TOEFL dates against the calendar, and two research-skill rubric tasks | `02` §2.3 | Appendix A persona 2; P7, P13 | 5, 4, 6 | S3 |
| R-142 | **CPI runway** for every student with a target | Entering CPI, credits done and a target shows the SPI needed per term or "not reachable" | `03` §3.13 | res01:USR-08 | 5 | S2 |
| R-143 | **Campus weather**: exam weeks, storms and recurring meeting blocks shrink or move the week to a keep-warm dose without breaking the streak | Mark an exam week, or add a recurring meeting block: planned minutes drop or move; a student doing the dose keeps the streak | `03` §3.13 | res01:USR-10 | 5 | S3 |

## 5b.4 P1: game layer and copy

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-150 | **Packs** charge on proof-days on 3, 7 and 30-day rhythms; contents seeded and repeatable; listed on long-press; no shelf cap, charging never pauses | Advance 7 days with 4 proof-days: silver ready; with 3: not; reset and replay: same cards; holding 5 unopened packs, a new one still charges | `03` §3.7 | res05:PACK-01 to PACK-05 | 5, 1 | S3 |
| R-151 | **Chocolate problem** (Q-CHOC) with a copyable result line and no network call | The line copies to the clipboard; the network panel shows nothing | `03` §3.7 | res05:DECK-04 | 1, 5 | S3 |
| R-152 | **Outside check-in** in the deck turns ticks into return checks | Mark an outside step done: a check appears; evidence stays weak until it passes | `03` §3.7 | res05:DECK-05 | 5 | S3 |
| R-153 | **Say-back fallback** when a due topic has no question | A due topic with 0 questions yields a two-line teach-back card | `03` §3.7 | res05:DECK-06 | 5 | S3 |
| R-154 | **Hints cost points only on optional cards** (Q-HINT) | Hint on a chocolate problem: points drop by the shown price; on a core card: no change | `03` §3.9 | res05:PTS2-01 | 1, 5 | S3 |
| R-155 | **Comeback** restores a broken streak once a month after 2 proof-days in 3 | Break a streak, add 2 proof-days in 3: the old count returns; a second time that month: it doesn't | `03` §3.9 | res05:STR2-01 | 5 | S3 |
| R-156 | **Stop rule** when the day's time budget is spent | With the budget used, Home shows the stop line and no next step | `03` §3.9 | res05:STR2-03 | 1, 5 | S3 |
| R-157 | **Trail extras**: the cup's sourced fun facts, the peek past the cup, the 404, paused trails | Reachable by trackpad, wheel and keyboard; each fact shows its source or "unsourced" | `03` §3.8 | res05:TRAIL-02 to TRAIL-04 | 1 | S3 |
| R-158 | **Copy deck and lint**: every Board reaction a template naming the evidence in three moods; one exclamation mark per screen, only when celebrating; no "Oops" | 6 kinds × 3 moods = 18 strings render; the lint fails on a planted "Oops" | `03` §3.10 | res05:COPY-01, COPY-03 | 1 | S3 |
| R-160 | **When-then plan** (WHEN-01) in onboarding; the deck follows the chosen moment | A profile answering "after dinner" sees the deck labelled for after dinner; admin shows the answer as a preference with its source; 3 missed moments trigger an offer to change the moment | `03` §3.9 | res05d §8 | 1, 5 | S3 |
| R-159 | **Ghost run** on timed sets | A timed set shows "your best" and the comparison after | `03` §3.9 | res05 §7 | 1 | S3 |
| R-161 | **Class recap** (CLS-01): two quick questions after each timetabled class on that lecture's topic | A student with Thermodynamics at 10:00 sees a recap card after 11:00 with two items on that week's topic | `03c` §5 | `seed/timeslot.csv`; P7 | 5, 4 | S3 |
| R-162 | **Reminders without the network** (REM-01): session-start line plus an `.ics` export of study moments, mocks and deadlines | The `.ics` downloads and imports into a calendar app; the network panel shows no request | `03c` §4.3 | PS §5 | 1, 7 | S3 |
| R-163 | **Quick capture** (CAP-01): "learnt X today" in the dock becomes a claim and a check in tomorrow's deck | Type "learnt Bernoulli today": tomorrow's deck has one item on it; the claim stays weak until passed | `03c` §5 | P8 | 6, 5 | S3 |
| R-165 | **Course-pattern practice**: for a course with past papers in the seed, practice follows that paper's format and is labelled with its source; generated items are labelled as generated | Open practice for a course with past papers: items match the paper's formats and show "past paper, year" or "generated" | `04` §4.3 | res01:USR-19; P9 | 4, 5 | S2 |
| R-166 | **Try before you pay**: a free two-week structured sprint for UPSC or CAT that ends with the student's own follow-through numbers; no paid link anywhere | A UPSC profile starts the sprint; at day 14 it shows days done, checks passed and hours, and no coaching link appears | `02` §2.3 | res01:USR-21, A15; P19 | 5, 1 | S3 |
| R-167 | **UPSC, supported-light**: weekly track beside the degree, optional-subject chooser, CGPA protection, answer writing, prelims-style items only with official keys (moves R-200 up after round two) | Sana gets two optional routes with trade-offs, a weekly track with sourced links that shrinks in exam weeks, and an answer-writing check | `02` §2.3 | Appendix A persona 3; 2 of 30 | 4, 5 | S3 |

## 5b.5 P1: platform and lab

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-170 | **Two simulated cohorts**, one deliberately mis-specified | The engine accuracy report shows both cohorts side by side | `06` §6.3 | res03:EVL-02 | 2 | S2 |
| R-171 | **Red team, system, referee loop** with shrinking | A round log lists generated cases, failures, shrunk cases and the regression tests added | `06` §6.5 | res03:EVL-04 | 2 | S3 |
| R-172 | **LLM judges** used only after agreement with people | κ against human labels shown beside every judge score | `06` §6.3 | res03:EVL-05 | 2 | S3 |
| R-173 | **12-cell benchmark** (Luna, Terra, Sol × none to high) per call type, with baselines | README table: quality, latency, cost per cell and the lift over the plain model | `06` §6.4 | res03:EVL-06 | 2, 6 | S3 |
| R-174 | **Langfuse experiments** per suite, off in the shipped build | No keys: egress test passes; with keys: each run appears as an experiment with scores | `06` §6.6 | res03:EVL-08; D015 | 2 | S2 |
| R-175 | **Dev-only MCP server** over the admin and eval API, off in the judged compose | Claude Code creates a profile, runs an eval set and reads a trace through it; the judged compose doesn't start it | `04` §4.7 | res04:DEV-01 | 6, 7 | S2 |
| R-176 | **Rate-limit fallback** to another listed model or a code-led reply | Forced 429: reply within the turn deadline; trace names the fallback | `04` §4.7 | res04:LLM-04 | 6 | S2 |
| R-177 | **Graceful degradation** on a model without tools or JSON schema | With such a model in `LLM_MODEL`, chat still answers via the fallback path | `04` §4.7 | res04:LLM-03 | 6 | S2 |

## 5b.6 P2

| ID | Requirement | Acceptance check | Part | Sources | Stream |
| --- | --- | --- | --- | --- | --- |
| R-200 | (Moved to R-167, P1, after round two) | | | | |
| R-201 | Quant or finance goal node over existing maths and CS skills, plus a puzzles bank (Q-GOAL) | Kiran's plan lists probability, statistics and algorithms units with practice | `02` §2.7 | 6 of 20 interviews | 4 |
| R-202 | Point to ask on the Board | Tapping a node and asking "what is this?" gets an answer about that node | `04b` A.4 | res04:GEN-05 | 1, 6 |
| R-203 | Calibration game (predict your score) | Predicted and actual logged; error shown on You | `03` §3.11b | res01:USR-15 | 5, 1 |
| R-204 | After the win: an offer opens the next horizon | Marking an offer adds next-horizon steps instead of ending the plan | `03` §3.13 | res01:USR-16 | 5 |
| R-205 | Energy tap sizes the session | "Fried" halves the unit; "fresh" offers a stretch item | `03` §3.11b | res01:USR-17 | 5, 1 |
| R-206 | Semester recap (Wrapped style), downloaded as an image with no network call | Recap renders and downloads offline | `03` | res05 §7 | 1 |
| R-207 | Letter to future you, shown when the cup fills | The line typed at goal start appears at the cup | `03` §3.8 | res05 §7 | 1 |
| R-208 | Paths like yours, labelled synthetic or anonymised | Two trajectories shown for the same branch and goal, each labelled | `03` §3.11b | res01 A11 | 1, 2 |
| R-209 | Batch goal: a shared weekly meter per goal and programme | The meter sums cohort proofs; no individual ranks shown | `03` §3.9 | proposal | 1, 5 |
| R-210 | Student-written questions enter the bank after review | A student question appears in the review queue, never live before it passes the gates | `03` | res05 §7 | 4, 1 |
| R-211 | AI-proof map card per journey, with sources | The card sorts that journey's skills into two groups, each with a source | `03` §3.11 | res05:QOL-02 | 4, 1 |
| R-212 | Resource format preference per subject area | Books for maths and video for systems change recommendations per card | `03` §3.12 | res05:MOD-02 | 5 |
| R-213 | Units drop one level when a review is missed | Skip a due review in the time machine: the level drops by one | `03` §3.2 | res02:KG-16 | 5 |
| R-214 | Model-examinee calibration of new items before launch | The release report shows, per item, how many of the 12 cells answered it right | `04` §4.3 | res02:KG-14 | 4, 2 |
| R-215 | Founder and Designer rubric tasks scored by a judge checked on a gold set | Judge agrees with the hand-scored gold set on 80% or more | `02` §2.3 | res02:KG-15 | 4, 2 |
| R-216 | Weekly streak mode | The flame shows x of 4 days this week | `03` §3.9 | res05:STR2-02 | 1, 5 |
| R-217 | Study buddy (BUD-01): opt-in link by code; see each other's streak and proof-days, never marks; a shared pack | Link two students; each sees the other's streak; unlinking removes it; no message feature exists | `03c` §4.4 | P4 | 1, 5 |
| R-218 | Cheat sheet (CHT-01) at a sprint's end, downloaded locally | A finished sprint offers a one-page sheet from the student's weak spots and past papers | `03c` §5 | v0.2 Later | 1, 4 |
