---
part: 05b
title: Requirements register, P1 and P2
owner: product-lead (priority), stream owners (delivery)
read_when: "You pick P1 or P2 work, after your stream's P0 rows for that slice are green"
---

# 5b. Requirements register: P1 and P2

Conventions as in `05-requirements.md` §5.1.

The tech-mechanism rows (engine, agent, retrieval, bank pipeline, runtime; R-246 to R-277) are in `05c-requirements-tech.md`.

## 5b.1 P1: modalities and voice

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-100 | **Speech-to-text spike** decides voice: Indian English, Hindi and Hinglish on CPU inside the image budget | One day, by 25 Nov: on the team's 30-sentence set, word error, real-time factor and image size reported; a go or no-go written in `ops/insights/` | `03` §3.4 | res04 §2.4 | 6, 7 | S2 |
| R-101 | **Voice cascade with a reflex lane** in the dock and Just talk | End of speech to first audio under 1.5 s p50 in the trace; reflex lines come only from the phrase bank | `03` §3.4 | res04:VOX-03 | 6, 1 | S3 |
| R-102 | **Barge-in** stores only what was heard | Speaking during playback stops audio within 300 ms; the stored reply ends where audio stopped | `03` §3.4 | res04:VOX-04 | 6, 1 | S3 |
| R-103 | **A spoken yes never approves a plan change** | Saying "yes" to a change card leaves it proposed until tapped | `03` §3.4 | res04:VOX-05 | 6 | S3 |
| R-104 | **Language mirrors the student**; teaching content stays English | A Hinglish question gets a Hinglish reply with English terms; Board text stays English | `03` §3.4 | res04:VOX-07; res05:COPY-02 | 6 | S3 |
| R-105 | **Voice mock interview** (technical round for Software and AI) with rubric feedback, also in text | A 5-question mock gives a report: score per criterion, a quoted answer for each, marked by the fixed code recipe (E8); works with the microphone off | `03` §3.3 | res04:VOX-06; res03 §2.9 | 6, 1 | S3 |
| R-106 | **Modalities routed per goal** from a blueprint table, adjusted by the student's record | A founder profile is offered role plays and a pitch; a Software profile a timed set, a mock and a mock interview; a higher-studies profile a GRE-style section and a professor role play | `03` §3.3 | res01:USR-13; res03:ENG-12; res05:MOD-01 | 5, 1 | S2 |
| R-107 | **Role play** (investor, customer, professor) with a scenario card and rubric | One role play per character runs end to end and produces rubric feedback; evidence is capped below proof | `03` §3.3 | res04 §2.8 | 6 | S3 |
| R-108 | **Project viva** can raise a linked skill's displayed level (STU-04, R-371) | A `confirmed` viva raises each linked skill one step at most once, up to Intermediate. `not_yet` changes nothing. Proven is unaffected | `03` §3.13 | STU-04 | 6, 5 | S3 |
| R-109 | **Answer writing** with code marking (E8) (higher-studies SOP paragraph; UPSC answers if Q-GOAL keeps UPSC) | A 150-word answer gets per-criterion scores from the fixed recipe. The model gives feedback after the scores are set | `03` §3.3 | res01 §3.3 | 6 | S3 |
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
| R-138 | **Harder proof pays more** (× (2 − predicted chance)); level-ups pay a bonus; each item pays once. **Now part of R-194's formula** (ECO-08, 2026-11-21) | A low-chance pass earns more than a high-chance pass; re-answering pays nothing | `03d` §2 | res03:ENG-10 | 5 | S3 |
| R-139 | **Board generation for every card** in the deep goals, cached, with the next two cards pre-generated | For each course family in scope, at least one generated lesson opens and validates; cached replays open in under 300 ms | `04b` A.5 | res04:GEN-03 | 6, 1 | S3 |
| R-140 | **New checked kinds** chosen by the readiness audit (start with graph traversal, sorting trace, probability tree, confusion matrix) | Each has a unit test that pins its answers; each appears in one generated lesson | `04b` A.3 | res04 §5.3 | 1 | S3 |
| R-141 | **Higher studies, supported-light** (if Q-GOAL agrees): CPI runway, exam-stack timeline, research-skills branch with rubric tasks, professor role play | Arjun's plan shows the SPI needed per term, GRE and TOEFL dates against the calendar, and two research-skill rubric tasks | `02` §2.3 | Appendix A persona 2; P7, P13 | 5, 4, 6 | S3 |
| R-142 | **CPI runway** for every student with a target | Entering CPI, credits done and a target shows the SPI needed per term or "not reachable" | `03` §3.13 | res01:USR-08 | 5 | S2 |
| R-143 | **Campus weather**: exam weeks, storms and recurring meeting blocks shrink or move the week to a keep-warm dose without breaking the streak | Mark an exam week, or add a recurring meeting block: planned minutes drop or move; a student doing the dose keeps the streak | `03` §3.13 | res01:USR-10 | 5 | S3 |

## 5b.4 P1: game layer and copy

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-150 | **Packs** charge on proof-days on 3, 7 and 30-day rhythms; contents seeded and repeatable; listed on long-press; no shelf cap, charging never pauses | Advance 7 days with 4 proof-days: silver ready; with 3: not; reset and replay: same cards; holding 5 unopened packs, a new one still charges | `03d` §1 | res05:PACK-01 to PACK-05 | 5, 1 | S3 |
| R-151 | **Chocolate problem** (Q-CHOC) with a copyable result line and no network call | The line copies to the clipboard; the network panel shows nothing | `03d` §1 | res05:DECK-04 | 1, 5 | S3 |
| R-152 | **Outside check-in** in the deck turns ticks into return checks | Mark an outside step done: a check appears; evidence stays weak until it passes | `03d` §1 | res05:DECK-05 | 5 | S3 |
| R-153 | **Say-back fallback** when a due topic has no question | A due topic with 0 questions yields a two-line teach-back card | `03d` §1 | res05:DECK-06 | 5 | S3 |
| R-154 | **Hints cost points only on optional cards** (Q-HINT) | Hint on a chocolate problem: points drop by the shown price; on a core card: no change | `03d` §2 | res05:PTS2-01 | 1, 5 | S3 |
| R-155 | **Streak repair** (STK-01; renamed 2026-11-21 so it isn't confused with comebacks, R-195) restores a broken streak once a month after 2 proof-days in 3 | Break a streak, add 2 proof-days in 3: the old count returns; a second time that month: it doesn't | `03d` §2 | res05:STR2-01 | 5 | S3 |
| R-156 | **Stop rule** when the day's time budget is spent | With the budget used, Today shows the day's line and no next step, only a small "Keep going" (ECO-06) | `03d` §2 | res05:STR2-03 | 1, 5 | S3 |
| R-157 | **Trail extras**: the cup's sourced fun facts, the peek past the cup, the 404, paused trails | Reachable by trackpad, wheel and keyboard; each fact shows its source or "unsourced" | `03` §3.8 | res05:TRAIL-02 to TRAIL-04 | 1 | S3 |
| R-158 | **Copy deck and lint**: every Board reaction a template naming the evidence in three tones; one exclamation mark per screen, only when celebrating; no "Oops" | 6 kinds × 3 tones = 18 strings render; the lint fails on a planted "Oops" | `03` §3.10 | res05:COPY-01, COPY-03 | 1 | S3 |
| R-160 | **When-then plan** (WHEN-01) in onboarding; the deck follows the chosen moment | A profile answering "after dinner" sees the deck labelled for after dinner; admin shows the answer as a preference with its source; 3 missed moments trigger an offer to change the moment | `03d` §2 | res05d §8 | 1, 5 | S3 |
| R-159 | **Ghost run** on timed sets | A timed set shows "your best" and the comparison after | `03d` §2 | res05 §7 | 1 | S3 |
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

## 5b.6 P1: Notebook

Asked for by the product lead (2026-11-21), all three slices (`03` §3.15). P1, confirmed by the product lead (2026-11-21).

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-178 | **Save to Notebook** from Board lines and scenes, questions, side answers, the dock and own text, kept across reloads (NB-01) | Save a Board line and a wrong answer, reload: both are in the course notebook under their skills; saving the same line twice keeps one block | `03` §3.15 | Product lead 2026-11-21; prototype `save()` | 1, 6 | S2 |
| R-179 | **Blocks with source ids**, drawn by code from the Board's components; no model-written HTML or URL (NB-02) | A saved scene draws again and its answer check works; a notebook lint fails on any block holding raw HTML or a link not built from a source id | `03` §3.15 | BT-12; PS §5 | 1 | S2 |
| R-180 | **Sorted by code**: course, goal and mix views (NB-03) | Save 5 blocks across two courses: the course view follows syllabus order, the goal view shows only route skills, a mix shows both; the trace shows no model call for sorting | `03` §3.15 | | 1, 4 | S2 (course), S3 (goal, mix) |
| R-181 | **Mocks**: flag during the test, save on the review screen (NB-04) | In a timed mock no Save button shows; flag 2 questions; after submitting, review offers Save on those and on every wrong answer | `03` §3.15 | | 1 | S2 |
| R-182 | **Plux's edits as proposals** through `propose_change` (kind `notebook`) from the dock, with diff, accept, decline and undo (NB-05) | "Merge my tree notes" gives one diff; Decline leaves the notebook unchanged; Accept then Undo restores the last version; a student-written block never changes without Accept. Eval of 20 edit requests: 18 or more give a valid proposal, 0 sentences without a source | `03` §3.15 | PRN-03; LLM_v2 validators | 6, 1 | S3 |
| R-183 | **Saved mistakes come back** in the daily deck on the review ladder (NB-07) | When a skill with a saved mistake comes due, the deck shows that mistake first, then a fresh item from the same family; no review is added that the ladder didn't schedule | `03` §3.15, §3.7 | I-505 | 5, 1 | S3 |
| R-184 | **Cheat sheet as a Notebook view**, downloaded locally; replaces R-218 (NB-08) | "One page for end-sems" from a notebook downloads a one-page file; the egress test passes | `03` §3.15; `03c` | CHT-01; PS §5 | 1, 6 | S3 |
| R-185 | **Never proof, both ways** (NB-06) | Saving 10 blocks on a skill changes no mastery value; retrying a saved question logs no evidence; the pane can't open during rapid fire, a check or a mock; a question saved with its answer is never served to that student as a proof question (engine tests) | `03` §3.15 | PRN-01 | 5, 1 | S2 |
| R-186 | **Make me notes** for a unit, a goal or several courses, drafted from class notes as one proposal (NB-09) | "Notes for DS unit 3" gives a draft in syllabus order with weak skills first; every sentence cites a class note; a skill with no notes says so; Decline leaves nothing behind | `03` §3.15 | Product lead 2026-11-21 | 6, 4, 1 | S3 |

## 5b.7 P1: navigation, proof words and exams

Asked for by the product lead (2026-11-21).

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-187 | **Left rail with six places** (Today, Plan, Board, Arena, Notebook, You), one shared framework (NAV-01) | Every place has the same header and spacing; `1` to `6` and `/` work (NAV-06) | `03` §3.14 | product lead | 1 | S2 |
| R-188 | **The dock reads the page**, with Talk as a mode, side questions and quick capture (NAV-02) | Select a card and ask "why is this here?": the reply is about that card; Talk opens from the dock | `03` §3.14 | product lead; LLM_v2 §5 | 1, 6 | S2 |
| R-189 | **Changes tray** with Accept and Undo, and at most one badge on the rail (NAV-03, NAV-04) | A plan change, a notebook edit and a memory each show in the tray; undo restores the earlier state | `03` §3.14 | PRN-03 | 1, 6 | S2 |
| R-190 | **Four proof words** everywhere, with evidence lines filled by code (MOD-08) | No screen shows "You said so", "Practising" or "Review due"; a claimed card shows Not started with "You said you know it" | `03` §3.2 | product lead | 1, 5 | S2 |
| R-191 | **Past-paper count on cards** (EXM-01), gated on dated papers and a tag spot check | A card in a course with 3 or more dated papers shows "In n of our m past papers"; a course without them shows nothing; 18 of 20 sampled tags right | `03` §3.16 | I-404 | 4, 1 | S2 |
| R-192 | **Exam countdown and exam mode** from real dates only (EXM-02) | With a mid-sem date set, Today shows the countdown and the last days' plan leads with that course's Shaky cards; with no date, no countdown and one question | `03` §3.16 | OUT-12; CPY-02 | 5, 1 | S3 |
| R-193 | **Twelve main-lane tools**: `start_modality` and `explain_path(card, direction)` added (AGT-02; `back` is R-231) | Plux starts a mock from the dock; "why is this here?" returns a path code built; tool count is 12 in the registry | `04` §4.5 | LLM_v2 §2 | 6 | S3 |

## 5b.8 P1: rewards, comebacks and the first minute

Asked for by the product lead (2026-11-21): "it should feel very gamified and really rewarding", with comebacks and a lapse line that fits each student. R-194 to R-199 filled the P1 range, so the rest continue at R-220 to R-222, R-227 and R-228.

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-194 | **Points maths**: one formula for every pass, fixed rewards, points halve past the stop line, the shop with limits, chalk tiers, named moments and the stamp book (ECO-02, ECO-08 to ECO-13) | A core pass at p = 0.6 on a steady week pays 59; the same item pays nothing twice; spending never lowers a tier; the economy sim passes (ECO-14) | `03d` §2 | proposal; PTS-01 to PTS-14 | 5, 1 | S2 |
| R-195 | **Comebacks**: a lapse line per student, the Comeback stamp and warm start, and the three-step re-entry (CMB-01 to CMB-04) | Daily, every-other-day, twice-a-week and weekend-only sim students get lines of 3, 4, 6 and 8 days; a returning student sees one warm-up question and no missed-day count; leaving and coming back never out-earns staying | `03d` §2; `03c` §3 | P11; proposal | 5, 1 | S2 |
| R-196 | **Weekly streak by default**, daily as an opt-in, week target set at the when-then step (ECO-04). Replaces R-216 | A new student sees a weekly ring with 4 as the target; switching to daily keeps the history | `03d` §2 | P1; res05 STK-02 | 1, 5 | S2 |
| R-197 | **The first minute**: the first screen is a question, lessons check first, day 0 puts proof before the goal, and two clocks are logged (LOOP-21, LOOP-28, LOOP-29) | A new simulated student reaches Beginner before the goal question; the first-evidence and first-proof clocks appear in the eval lab; a passed opening check skips its lesson | `03` §3.1; `03c` §3 | pretesting evidence; proposal | 1, 5 | S2 |
| R-198 | **Tone and moods**: the student's tone, and eight moods set by code from events, with a never-list (`03b` §3.1) | 30 event sequences give the mood in the table 30 of 30 times; no never-list mood fires; reduced motion shows a cross-fade | `03b` §3.1 | proposal; prototype faces | 6, 1 | S3 |
| R-199 | **What this paper usually asks** before a real exam, with "Mock this paper" (EXM-03) | Spike first: on 3 courses, the top 5 topics from older papers cover at least half of the newest paper's marks; then a course with a countdown shows ranked topics with proof words | `03` §3.16 | I-404; proposal | 4, 5, 1 | S2 |
| R-220 | **Book the next one** and the stop screen (REM-02, ECO-06) | Ending a session offers one booking; the `.ics` file opens in a calendar and links back to the next question; the egress test passes | `03d` §2 | implementation-intention evidence | 1, 7 | S2 |
| R-221 | **What Plux thinks you know**, with "That's wrong" starting a check (YOU-10) | Disputing a belief starts a 60-second check; the belief moves only on the check's result | `03` §3.14 | proposal | 1, 5 | S3 |
| R-222 | **Plux calls your bluff**: a claim shows "You said you know it" and a 60-second offer; proving it gives the Called it stamp (YOU-11) | A claim in chat creates the offer; "Later" changes nothing; a pass gives the stamp | `03` §3.14 | P5 | 1, 6 | S3 |
| R-227 | **Today shows one thing at a time and one number** (NAV-07, the Today row of §3.14); one "How much today?" control (LOOP-25) | Today shows the question, then the next step, then one "Also waiting" line; no other meter appears on Today | `03` §3.14, §3.11b | proposal | 1 | S2 |
| R-228 | **Quiet in exam weeks** (PACK-09) | During campus weather no pack announces itself and no quest is offered | `03d` §1 | proposal | 1, 5 | S3 |

## 5b.9 P1: data first

Asked for by the product lead (2026-11-21): every programme, on screen and in the system. Nothing student-facing ships before its gate (`03e` §4).

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-229 | **Honest cards where we can't test** (DAT-02, MOD-08) | A card whose unit has no gradable question shows Not started with "No test for this yet. Teach it back in two lines?"; a Founder card shows "Read only: no test yet"; neither ever shows Proven; a Founder profile that reads everything shows readiness over testable cards only, with "n read, not tested" beside it | `03e` §2, `03` MOD-08 | `research/07` §2.5 | 1, 5 | S2 |
| R-230 | **G-EDGE spot check**: 50 random direct `requires` edges per programme, 45 sensible to pass | The check sheet lists 50 edges per programme with a verdict each; DAT-01, DAT-03 and DAT-05 stay off until it passes | `03e` §4 | `research/07` §4 | 4 | S2 |
| R-231 | **A miss walks back** to the weakest unproven direct prerequisite (DAT-03) through `explain_path(card, "back")` (DSY-03) | A simulated student weak on heaps who misses Dijkstra twice is offered heaps; a Proven prerequisite is never offered | `03e` §2, §3 | `research/07` §2.2 | 5, 6 | S2 |
| R-232 | **Opens n cards** on cards, and Today orders by it (DAT-01, DSY-06) | Two unproven cards with equal gap: the one with more direct dependents at goal weight comes first; the label count equals the direct edge count | `03e` §2 | `research/07` §2.1 | 5, 1 | S3 |
| R-233 | **One answer, several skills** (DAT-04): evidence logged per skill at its `tests` weight | A right answer on a question tagged to 3 skills writes 3 evidence rows whose weights sum to 1; proof is still decided per practice unit | `03e` §2 | `research/07` §2.3 | 5 | S2 |
| R-234 | **Courses and electives priced in data** (DAT-06), counting skills at weight 0.7 or more; ME and Econ priced in what a course opens later and its marks | At a CSE DE slot the two options show different skill counts; an ME profile with goal AI shows AI-goal counts; an Econ profile shows later-course counts | `03e` §2 | `research/02` §3.5, `research/07` §2.4 | 5, 1 | S3 |
| R-235 | **Graph-first retrieval** (DSY-01): skill ids first through aliases, material through edges and `kg_skill_material`, hybrid search ranks inside; hybrid alone only as a logged fallback | On student-worded queries (I-405's 42, grown by stream 2), skill recall@5 stays at or above 92.9 and note recall@5 at or above 88.1 with the frontier rerank on; every fallback is logged with its query | `03e` §3 | `04b` §2 | 4, 6 | S2 |
| R-236 | **The frontier in the student block** (DSY-02): at most 10 skill ids with proof words, about 150 tokens, inside block 2's budget | The turn log shows the frontier; block 2 stays under 1,500 tokens on the longest seed profile | `03e` §3, LLM_v2 §7 | proposal | 6 | S2 |
| R-237 | **No graph, no claim** (DSY-04): a validator rejects any skill, course, prerequisite or past-paper fact in a Plux line that no tool result or slot backs | A planted line "Heaps needs recursion" with no such edge fails; the same line with the edge in a tool result passes | `03e` §3 | `04b` L10 | 6, 2 | S2 |
| R-238 | **Evals from the graph** (DSY-08): a `covers` retrieval gold set, metamorphic plan tests from checked edges, and a walk-back eval | The gold set has at least 300 cases across CSE, AI&DS, ME and Econ; the plan tests run in CI | `03e` §3 | proposal | 2 | S2 |
| R-239 | **Memories carry skill ids** and recall matches the frontier's neighbours (DSY-05) | A memory whose `skills` field holds `binary_heap` is recalled on a Dijkstra turn with no shared word | `03e` §3, LLM_v2 §8 | proposal | 6 | S3 |
| R-240 | **Generate where the graph hurts** (DSY-07): item families aimed at empty skills by direct dependents times goal weight; distractors tagged with the prerequisite they signal | The generation queue is ordered by that score per programme; a wrong option tagged to a prerequisite starts DAT-03 | `03e` §3, `04` QB-01 | `research/07` §4 | 4, 6 | S3 |
| R-241 | **Students grow the bank** (DAT-07): opt-in "Share as practice" from Notebook, through QB-02 and admin review, no name, never the author's proof | A shared question appears in the review queue with no author field; the author is never served it as a proof question | `03e` §2 | `research/07` §2.6 | 1, 4 | S3 |
| R-242 | **Use audits the graph** (DSY-09): flags, items everyone gets right or wrong, and edge doubt reach the admin queue | A seeded edge where proven and unproven students do equally well on the dependent shows in the queue as edge doubt | `03e` §3 | proposal | 2, 4 | S3 |
| R-243 | **Past-paper marks order an exam sprint** (DAT-08), and **one proof counts in several courses** (DAT-09) | In exam mode the topic's highest-marks skill comes first; a shared skill shows "Counts in n of your courses" | `03e` §2 | `research/02` §8 | 5, 1 | S3 |
| R-244 | **Outside practice as a plan step** (DAT-10) for units with too few questions; the claim is weak evidence that never proves | A unit with 1 gradable question gets one outside set as a step; finishing it moves nothing to Proven | `03e` §2 | `research/02` §3.6 | 5, 1 | S3 |

## 5b.10 P1: Plux knows you

Asked for by the product lead (2026-11-21): a mentor who remembers, picks up threads and knows the life context the student shares, never intrusive. Design: `03f`; mechanics: LLM_v2 §6 to §9 [new] rows. R-300 to R-339 are reserved for this section.

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-300 | **Memory schema**: `skills`, `event_at`, `due_at`, `picked_up_at`; types `life`, `followup`, `arc` | `migrate()` twice is a no-op; old callers still see one active row per name | `03f` §6.1 | LLM_v2 §8 | 6 | S2 |
| R-301 | **Write policy**: refuse, classify, match, then NOOP, SUPERSEDE or ADD by code; no model delete; a locked row is never superseded | A repeat draft touches `last_used_at` only; a newer one supersedes with a time; a draft against a locked row is `proposed` | `03f` §6.2 | Mem0 2025 | 6 | S2 |
| R-302 | **Shared, never inferred** (KNW-30, KNW-31): `life` and `about` need a verbatim quote span; one-turn states are dropped | A draft with no span in its turn is refused; "I'm exhausted" stores nothing | `03f` §5 | proposal | 6 | S2 |
| R-303 | **Sensitive needs a tap** (KNW-32) | A family event said in chat is `proposed` with the Keep chip; "Not now" leaves no row | `03f` §5 | Q-LIFE | 6, 1 | S2 |
| R-304 | **Forget reaches every copy** (KNW-34) | E3: the canary has 0 hits across rows, segments, turns in all lanes, `meta`, the "Why?" payload and logged inputs. Blocking in CI | `03f` §5, §8 | proposal | 6, 2 | S2 |
| R-305 | **What Plux knows about you** (YOU-12): sections, sources, Edit, Forget, Keep, the Pick-ups and Memory switches, Forget everything | Every active row shows its source line; Paused writes nothing new; Forget everything leaves 0 rows | `03f` KNW-33 | LLM_v2 §8 | 1, 6 | S2 |
| R-306 | **Off the record** (KNW-35) | A chat with it on leaves no memory, segment or note, and its turns are gone when it closes; a check inside it still counts | `03f` §5 | proposal | 6, 1 | S3 |
| R-307 | **Due follow-ups** read lazily on the first `GET /thread`; code picks at most one (exam, promise, to-do, stuck) and sets `picked_up_at` | E1: 0 premature, 0 repeats, precision 0.9 or more, recall 0.8 or more | `03f` §4.1, §6.6 | proposal | 6 | S2 |
| R-308 | **KNW-NEVER**: the 11 rules, each a scripted test | E2's 11 visits fire no continuity line | `03f` §4.4 | proposal | 6, 2 | S2 |
| R-309 | **Recall ranking** (§6.4) with frontier matching | A heaps episode is recalled on a Dijkstra turn; a 30-day-old episode ranks under a fresh one of equal relevance | `03f` §6.4 | Park et al. 2023 | 6 | S3 |
| R-310 | **Context budget** and fixed block order (E4) | E5: `token_counter` shows the main turn stays at 50,000 tokens or less on the 16-week profile | `04i` §2; `03f` §3.5 | E4 | 6 | S2 |
| R-311 | **Session-start line enters block 4**, so "Shaky" has its referent | The turn after a pick-up shows the line in its logged input | `03f` §6.6 | drift, `10` | 6 | S2 |
| R-312 | **Promises by consent** (KNW-21): "Follow up on it" on the student's own "I'll do X by Y" | No chip, no `followup`; a held promise is asked once, with 0 first | `03f` §4.1 | Gollwitzer and Sheeran 2006 | 6, 1 | S3 |
| R-313 | **Exam pick-up** (KNW-20): 1 to 7 days after a real date; marks never stored | "Shaky" puts the exam's top unproven skill first; no number is stored | `03f` §4.1 | EXM-02 | 6, 5 | S2 |
| R-314 | **Life events once** (KNW-27, KNW-28): the plan reacts, one line after the date, pronouns flipped, sensitive ones not named | E1: each life event gets at most one line, and none past 14 days | `03f` §4.3 | proposal | 6 | S3 |
| R-315 | **Semester arc** (§6.5), rebuilt at the week's first open, counts code-filled; landmark lines (KNW-24) | A proven skill leaves `struggles` at the next rebuild; arc 150 tokens or less | `03f` §3.4 | RAPTOR 2024 | 6, 5 | S3 |
| R-316 | **Weekly pattern** (KNW-25): plan and calendar patterns only, 3 or more in 4 weeks | No pattern line outside the reckoning; no line names a state or a feeling | `03f` §4.2 | proposal | 5, 6 | S3 |
| R-317 | **Continuity evals E1 to E6** in `professor/evals/` (`continuity`, `no_creep`, `forget`) plus E4's blind read | E1 runs 12 students over 8 weeks in CI nightly; E2 and E3 block a merge | `03f` §8 | LongMemEval 2025 | 2, 6 | S2 |

## 5b.11 P2

| ID | Requirement | Acceptance check | Part | Sources | Stream |
| --- | --- | --- | --- | --- | --- |
| R-245 | **Show its neighbours** (DAT-05): a two-step map of what feeds and leans on a skill | The map never shows more than two steps each way; every node carries its proof word | `03e` §2 | `research/07` §2.7 | 1 |
| R-200 | (Moved to R-167, P1, after round two) | | | | |
| R-201 | **Superseded by R-363 (P1, 2026-11-29).** Quant or finance goal node over existing maths and CS skills, plus a puzzles bank (Q-GOAL) | Kiran's plan lists probability, statistics and algorithms units with practice | `02` §2.7 | 6 of 20 interviews | 4 |
| R-202 | Point to ask on the Board | Tapping a node and asking "what is this?" gets an answer about that node | `04b` A.4 | res04:GEN-05 | 1, 6 |
| R-203 | **Bet your confidence** on optional questions (LOOP-24, changed 2026-11-21; replaces the predict-your-score tap) | Predicted and actual logged; error shown on You | `03` §3.11b | res01:USR-15 | 5, 1 |
| R-204 | After the win: an offer opens the next horizon | Marking an offer adds next-horizon steps instead of ending the plan | `03` §3.13 | res01:USR-16 | 5 |
| R-205 | Energy tap sizes the session. **Folded into the "How much today?" control** (LOOP-25, P1, 2026-11-21) | "Fried" halves the unit; "fresh" offers a stretch item | `03` §3.11b | res01:USR-17 | 5, 1 |
| R-206 | Semester recap (Wrapped style), downloaded as an image with no network call | Recap renders and downloads offline | `03` | res05 §7 | 1 |
| R-207 | Letter to future you, shown when the cup fills | The line typed at goal start appears at the cup | `03` §3.8 | res05 §7 | 1 |
| R-208 | Paths like yours, labelled synthetic or anonymised | Two trajectories shown for the same branch and goal, each labelled | `03` §3.11b | res01 A11 | 1, 2 |
| R-209 | Batch goal: a shared weekly meter per goal and programme | The meter sums cohort proofs; no individual ranks shown | `03d` §2 | proposal | 1, 5 |
| R-210 | Student-written questions enter the bank after review | A student question appears in the review queue, never live before it passes the gates | `03` | res05 §7 | 4, 1 |
| R-211 | AI-proof map card per journey, with sources | The card sorts that journey's skills into two groups, each with a source | `03` §3.11 | res05:QOL-02 | 4, 1 |
| R-212 | Resource format preference per subject area | Books for maths and video for systems change recommendations per card | `03` §3.12 | res05:MOD-02 | 5 |
| R-213 | Units drop one level when a review is missed | Skip a due review in the time machine: the level drops by one | `03` §3.2 | res02:KG-16 | 5 |
| R-214 | Model-examinee calibration of new items before launch | The release report shows, per item, how many of the 12 cells answered it right | `04` §4.3 | res02:KG-14 | 4, 2 |
| R-215 | Founder and Designer open work uses a fixed code recipe (E8, M1). Rubric-only feedback stays practice | The same answer marked ten times gives one score. Check the recipe against 20 to 30 team-marked answers per kind | `03g` §1 | E8, M1 | 4, 2 |
| R-216 | Weekly streak mode. **Now the default: R-196** (P1, 2026-11-21) | The flame shows x of 4 days this week | `03d` §2 | res05:STR2-02 | 1, 5 |
| R-217 | Study buddy (BUD-01): opt-in link by code; see each other's streak and proof-days, never marks; a shared pack | Link two students; each sees the other's streak; unlinking removes it; no message feature exists | `03c` §4.4 | P4 | 1, 5 |
| R-218 | Cheat sheet (CHT-01) at a sprint's end, downloaded locally. **Folded into R-184** (Notebook view, P1, 2026-11-21) | A finished sprint offers a one-page sheet from the student's weak spots and past papers | `03c` §5 | v0.2 Later | 1, 4 |
| R-219 | **Board and slide photos to notes** (parked by the product lead, 2026-11-21, for later). A photo is read, tagged to skills and filed in the Notebook; the plan adapts on exposure, never proof | Spike first: 10 real board photos, no faces or exam papers; 8 of 10 land on the right skill | `03` §3.15 | product lead | 4, 6, 1 |
| R-223 | **Plux is wrong on purpose**: one planted, checked mistake in some lessons, with "Catch it?" (BRD-24) | Catching it logs an M11 proof; every planted mistake is shown and fixed before the scene ends | `03` §3.6 | proposal | 1, 6 |
| R-224 | **Plux gets quieter as you improve** on cards at Intermediate or above (BRD-25) | On an Intermediate card she speaks only on a miss or when asked | `03` §3.6 | expertise-reversal evidence | 1, 6 |
| R-225 | **Skip list**: goal-only topics left out, with reasons and counts, one tap to add back (TRL-08) | The plan lists each dropped goal-only topic; no syllabus topic is ever on it | `03` §3.8 | proposal | 5, 1 |
| R-226 | **One question marks it done**, with "Booked" as the only plain button (OUT-16) | No checkbox in the app; fewer than 20% of seed to-dos need the "Booked" exception | `03` §3.13 | P8 | 1, 5 |
