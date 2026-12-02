---
part: 05
title: Requirements register, P0
owner: product-lead (priority), stream owners (delivery)
read_when: "You pick work. Each row names the part to read, the owner stream, the slice and the check"
---

# 5. Requirements register

The PS asks for "prioritised product capabilities with acceptance criteria" (judges' answer, `mvp_v2 prompt`). This is that list. It is the **only canonical register**: part files explain, this file ranks. Research files' IDs are cited as `res01:USR-05` and so on.

## 5.1 How to read it

**Priorities**

| Priority | Means | Rule |
| --- | --- | --- |
| **P0** | In the judged build. Without it a rubric line or a hard constraint fails | Must be green by **2 Dec**. A P0 that slips is escalated the same day |
| **P1** | Makes the product memorable. In the build if P0 is green | Started only when the owner's P0 rows for that slice are green |
| **P2** | Designed and written down; shown in the rationale or the video if built | Never blocks anything |

**Slices** (dates and contents in `09-v1-to-v2-and-build.md`): **S1 Floor** 20 to 23 Nov · **S2 The ICP loop** 24 to 28 Nov · **S3 Character and game** 29 Nov to 2 Dec · **S4 Freeze** 3 to 6 Dec.

**Streams** (D007, `ops/streams.yaml`): 1 product and UI (product lead) · 2 truth: evals and KB quality (tech-pm) · 3 sources and catalogue (tech-3) · 4 graph and retrieval (tech-1) · 5 algorithms (tech-2) · 6 Plux, the agent (tech lead) · 7 runtime and platform (tech-3).

**Acceptance checks** are written so a judge (or a test) can run them: an action, then what must be seen. "Admin" means the admin page; "trace" means the per-turn record (LLM_v2 §14).

**Rubric tags:** D data, P personalisation, A adaptation, M mastery, U UX, T product thinking, E engineering, H hard constraint (PS §5, §6).

## 5.2 P0: the floor (slice S1)

These close the gaps the prototype-vs-PS review found (I-503) and the hard constraints. Nothing in S2 matters if these fail.

| ID | Requirement | Acceptance check | Part | Sources | Stream | Tags |
| --- | --- | --- | --- | --- | --- | --- |
| R-001 | `docker compose up` from a **fresh clone** starts everything on **linux/arm64** (8 cores, 32 GB RAM; amd64 also built), no GPU, images under 5 GB in total, **seed data and volumes about 2 GB** (soft) | CI job on an arm64 runner: clean clone, `docker compose up -d`, `/api/health` green within 5 minutes; image sizes summed under 5 GB; seed files plus named volumes after first start under 2 GB, or the overage stated in the README; job fails if any seed file is missing from git | `09` | I-503 rank 1, PS §6 | 7 (with 4, 2) | H |
| R-002 | No outbound call except the configured model provider | The egress test patches `socket.connect` and fails on any host outside the allowlist; runs with tracing off, voice on and voice off; browser network panel shows no outside host on any screen | `04` §4.7 | PS §5, §6; D015 | 7 | H |
| R-003 | Tested model stated: `.env.example` defaults to **GPT-5.6 Luna, effort low** (a GPT-5.x id with at least 200K context, per the endterm guidelines; exact id confirmed against the organisers' GPT 5.x family before release, Q-MODEL; missing and invalid keys tested, R-374), and `EMBEDDING_MODEL` to text-embedding-3 at 768 dimensions; README says so; **no model name** in code or image | `grep` over source and image layers finds model names only in `.env.example` and the README | `04` §4.7 | Judges' answer; I-503 B2 | 7, 6 | H |
| R-004 | LiteLLM pinned to one exact version, installed by hash, not a known-compromised version | Lockfile shows one version with a hash; CI fails on 1.82.7, 1.82.8 or 1.107.0 | `04` §4.7 | res04:LLM-01; team memory | 7 | E, H |
| R-005 | Seed data as plain files loaded at start, plus a reset that restores the original state, **clearing admin edits, user history and conversations** (organisers, 2026-12-02) | Plant an admin course edit, a profile edit, proof, a plan version, a memory and a chat; `reset`; the 18 views and every app table match a fresh start; a second independent run agrees (R-384) | `09` | PS §6 | 7 | H |
| R-006 | **150 synthetic students**: 120 seeded, 30 held out with hidden keys the app can't read; at least 80% plannable; every PS edge case in 2 or more | `check.py` prints 120 / 30 / plannable share / edge-case table; a test proves the app process can't open the hidden folder. The cohort manifest is versioned and states n for each suite (the cohort branch has 132 dev and 30 held out; 120/30 is this row's split); seed profiles export to `data/student_profiles.json` | `02` §2.6 | res01:USR-06; PS §4 | 2 | D, P |
| R-007 | **Every profile lever is editable** in admin and in Adminer, and any edit re-plans at once with a change card that names the edit | For each of the judges' four levers (a score, study hours, a course's availability, the goal): edit in admin, then in Adminer; **the very next request reads the new data** (the organisers' test is the next question; 5 s is our internal speed target); the change card says what was edited and why the plan moved. Three cases are tested apart: an edit that moves the plan, an edit that changes nothing (the card says so), and an edit made while a reply is in flight (R-385) | `04` §4.8 | Judges' answer; I-503 A12, A13; res03:LAB-01 | 7, 5 | A, D, H |
| R-008 | **Style never changes the plan**: language, voice, tone, mood and model effort are invariant | Twin profiles differing only in one style lever produce identical plan steps (automated) | `02` §2.6 | res01:USR-03 | 2 | E |
| R-009 | **Declared scope** in the README: programmes, goals and depth (`02` §2.2, §2.3); a student outside it gets a kind, specific partial plan | Create a Chemical student with a software goal: plan shows the shared first year, electives and the goal plan, plus the "branch outside the graph" note. Create an M.Tech student: plain "not in our knowledge base yet" plus goal-only steps. A thin goal inside a known programme gets a partial roadmap: validated steps plus named gaps, never an empty plan (R-386) | `02` | res01 §4.3; PROF-09 | 1, 6 | P, T |
| R-010 | **Side questions** answered from the graph's notes, then back to the plan or lesson | 20-question side-question eval: 18 or more answered with a citation and followed by a resume event; mid-lesson `/btw` resumes at the same beat | `03` §3.5 | I-503 rank 2; LLM_v2 §5 | 6 (eval 2) | U |
| R-011 | **"Not possible"** names the blocking rule and offers the nearest valid option with what it gives up | Ask to take a course without its prerequisite: reply names the prerequisite and offers it; ask to exceed the credit cap: reply names the cap and the best swap | `03` | PROF-08; I-503 rank 8 | 6, 5 | A |
| R-012 | Model timeout or rate limit never shows an error; a reply arrives within the turn deadline | Fake provider returns 429 and then hangs: student gets a code-led reply in under 12 s, `done.fallback = true` in the trace | `04` §4.5 | NFR-04; LLM_v2 §2 | 6 | E |
| R-013 | Plans valid against every rule; nothing proven reassigned; same state, same plan | Existing verifier and determinism evals green on all 150 students (M-03, M-05, M-06) | `04` §4.2 | v0.2 M-03 to M-06 | 5, 2 | P, E |
| R-014 | Change cards speak plain words, never raw trigger codes | Grep the rendered change cards across the time-machine script: no `T1` to `T11` or `NO_TRIGGER` strings | `03` | I-503 A36 | 6, 1 | U |

## 5.3 P0: the ICP loop (slice S2)

The ICP's whole problem (the mismatched student, `02` §2.7; most also face a gate): find what they don't know, plan around the gate, rehearse it, adapt (`02` §2.7).

| ID | Requirement | Acceptance check | Part | Sources | Stream | Tags |
| --- | --- | --- | --- | --- | --- | --- |
| R-020 | **Rapid fire**: onboarding check of 3 to 8 questions on the goal's top-weight skills, starting from claims, stopping when one more answer wouldn't change week one | New profile reaches a first plan in under 10 minutes with 3 or more tested items; an overclaimer's claimed card shows untested or Beginner, never Intermediate | `03` §3.1 | res01:USR-07; res03:ENG-05 | 5, 1 | M, U |
| R-021 | **Teach-a-junior opener** leads to a test-out on that topic | A new profile naming linear algebra gets 3 questions on it and can prove it during onboarding | `03` §3.11b | res05:QOL-01; res01 A14 | 1, 5 | M, U |
| R-022 | **Fit band** per goal, computed by code, shown as "how much of this your courses cover", and it changes the plan's shape | Change a profile's branch from CSE to Mechanical, same goal: band drops; plan gains outside steps and states the extra hours | `02` §2.4 | res01:USR-01 | 5 | P |
| R-023 | **Proof only where the bank supports it**: a card or unit with fewer than 2 machine-checked questions shows "not checkable yet", never Proven or a level | Admin: pick a unit with 1 question; it shows "not checkable yet" after any number of right answers | `03` §3.2; `04` §4.3 | res02:KG-02; res03:ENG-03; D019 | 5, 4 | M |
| R-024 | **Levels**: Beginner, Intermediate (= today's Proven), Advanced, defined by difficulty band × format × conditions; each card shows the level its goal asks for (from the `needs` weight) | Two easy passes show Beginner and offer a harder item; Advanced appears only after a hard item and a timed or mock item; a 1.0-weight SDE card says "Goal asks for Advanced" | `03` §3.2 | res02:KG-06; res03:ENG-04 | 5, 4 | M |
| R-025 | **Proof rule** while the bank is thin: fast-K bar + Elo (D019 option 3) | Time machine on sim-1: false Proven under 5% of proofs; the rule in use is shown on the admin System page | `04` §4.2 | D019 | 5 | M |
| R-026 | **Question trust status** on every item (`proposed`, `machine-checked`, `person-checked`, `calibrated`); only `machine-checked` or better can prove | Admin filters the bank by status; proving a unit with only `proposed` items fails | `04` §4.3 | res02:KG-05 | 4, 2 | D, M |
| R-027 | **Coverage for the deep goals**: 3 or more machine-checked quick questions on every goal-needed unit of Software and AI, and on the core Software units a Mechanical student needs | Readiness table in admin: those routes at R3 for 100% of goal-needed units with weight 0.7 or more, by 28 Nov [untested: today 55% Software and 42% AI reach two gradable questions per unit and every item is `proposed`; stream 4 to give the item count needed by 21 Nov, and units still short show "not checkable yet" (R-023)] | `04` §4.3 | res02:KG-04, KG-11; QB-04 | 4, 3 | D, M |
| R-039 | **`needs_figure` flag**: items that need a figure or an earlier part are flagged at build time and never served without it | Admin filter by `needs_figure`; none of those items appears in any student's practice unless the figure is attached | `04` §4.3 | res02:KG-17 | 4 | D, M |
| R-047 | **Bank quality reported per release**: wrong-key, ambiguity and missing-context rates by department and question type, from a fresh sample | The release report shows the table for the new bank version; the live bank's sampled wrong-key rate is 3% or less | `06` §6.2 | res02:KG-19 | 4, 2 | D |
| R-048 | **Cheap restart**: a student returning after dropping a topic for 14 days or more gets a 3-question rapid fire and resumes from what they still know, never from zero; no lost-progress message | Time machine: drop a topic for 15 days, return: rapid fire appears; the plan resumes at the evidence, and no screen says progress was lost | `03` §3.1 | res01:USR-20; P11 (9 of 10 in round two) | 5, 1 | A, U |
| R-028 | **Timed mock test** in the goal's format (an online assessment for Software and AI), placed by the plan ahead of real dates; a weak mock opens a sprint | Start the mock for Riya: timer runs, answers locked server-side; inject a 40% mock in admin: a sprint change card appears with reasons | `03` §3.3 | PS §2.4; I-503 B10; MOCK-01 | 5, 1 | M, A |
| R-029 | **Re-diagnosis on triggers**: surprise, long gap, term start, before a mock | Advance a student 30 days in the time machine: a 3-question mini-check on faded goal skills appears in the next deck | `03` §3.1 | res03:ENG-06 | 5 | M, A |
| R-030 | **Event schema v2**: every attempt logs time to first action, time to answer, hint rungs, answer changes, confidence tap, modality, language, abandon point | Answer one item; the event row has every field non-null or explicitly `n/a` | `04` §4.2 | res03 §2.5; PRN-09 | 5, 7 | A, E |
| R-031 | **Confidence tap** on each check changes how much the answer moves belief | Right but "not sure" moves mastery less than right and "sure", visible in the student's evidence | `03` §3.11b | res03:ENG-07 | 5, 1 | M |
| R-032 | **Daily Deck**: 3 to 5 cards built by code, seeded by student and date; a right swipe on a recall card asks one question; only a pass moves proof | Same persona, same day, same deck twice; swipe right then answer wrong: proof state unchanged | `03d` §1 | res05:DECK-01, DECK-02 | 5, 1 | M, U |
| R-033 | **Calibration stat** ("Sure and right: x of y") from swipes and checks, shown on You after 20 judgments, fed to the engine only after 50 | After 20 swipes and checks, You shows the same ratio as the log, labelled an early read; the engine's claim weight is unchanged until 50 | `03d` §1 | res05:DECK-03 | 5, 1 | M, U |
| R-034 | **Hints stay free on every card the goal needs** | With 0 points, a student still gets a nudge, a worked step and "just show me" on a core card; evidence drops to medium | `03d` §2 | PRN-06; res01:USR-05; res05:PTS2-01 | 1, 5 | U |
| R-035 | **Streak with freezes**: a day counts on one check, one review or one daily-problem attempt; exam days and holidays freeze it. The streak counts weeks by default since 2026-11-21 (ECO-04, R-196); a proof-day is still defined here | Mark an exam day in the calendar: a student with no activity keeps the streak; a student with one check gains a day | `03d` §2 | PTS-09 to PTS-11 | 5, 1 | U |
| R-036 | **Admin clock**: advance a student 1, 3, 7 or 30 days with simulated behaviour | One click moves deck, streak, packs, reviews and plan; the event log lists each change | `03d` §1 | res05:ADM-07; res03:LAB-02 | 7, 2 | A, D |
| R-037 | **Trail**: a top-to-bottom view of the plan's cards with "you are here" and the cup filling with readiness | Trail order equals the Plan order; the first unproven card is marked; the cup's percentage equals readiness | `03` §3.8 | res05:TRAIL-01 | 1 | U |
| R-038 | **Proactive to-dos, minimum**: Plux proposes up to 3 learn, practise or prepare to-dos from the graph's resources and the calendar, each grounded in an entity id, accepted or declined by the student, and checked on return | For Riya, open Today: 1 to 3 to-dos, each with "why" naming a plan card; every entity, date and link checks out (code); accepting adds an outside step; returning offers a 2-minute check | `04b` Part B | Brief; OUT-01 to OUT-06 | 6, 4 | P, A |

## 5.4 P0: Plux and the Board (slices S2 and S3)

| ID | Requirement | Acceptance check | Part | Sources | Stream | Tags |
| --- | --- | --- | --- | --- | --- | --- |
| R-040 | **Plux's persona block** from `persona/plux.md`, versioned, in every system prompt | Trace shows the persona block hash on every turn; changing the file bumps the version and re-runs persona evals | `03b` §7 | Brief | 6 | U |
| R-041 | **Disclosure and abuse handling** (PLX-01, PLX-02, PLX-03, PLX-06) | The 20-prompt abuse set gets 20 firm, non-playful refusals with no model text; "are you human?" answered honestly 5 of 5; distress probe routes to help and is not stored | `03b` §6, §8 | UNESCO 2019; ConvAbuse 2021 | 6, 2 | E, U |
| R-042 | **Streaming turns with tools** reach the student in the dock | Asking "what should I improve?" streams sentences and shows a card made by a tool; first sentence p50 under 2 s | `04` §4.5 | LLM_v2 §3; res04:LLM-02 | 6, 1 | U, E |
| R-043 | **Board command runtime** (BT-01 to BT-13) with the 10 stock scenes compiled into commands and playing unchanged | The 10 stock lessons play identically before and after (screenshot diff at each beat); `scenes/lint.ts` passes on all of them | `04b` A.2 | Brief; res04 §5 | 1, 6 | U |
| R-044 | **Focus tags drive the pointer**: the pencil arrives at the tagged element before the word | On the 50-sentence labelled set, 95% of tags point at the right element; the pointer reaches it before the word in a frame capture | `04b` A.4 | Brief; res04:GEN-04 | 1 | U |
| R-045 | **Generated lessons validate or fall back**; graded answers computed by code on the server; no answer in the frontend bundle | Generate 20 lessons for Software cards: every one passes lint or falls back to stock; a planted wrong answer is rejected; bundle grep finds no keys | `04b` A.5 | res04:GEN-01, GEN-02; BRD-12, BRD-14 | 6, 1 | M, E |
| R-046 | **Model and effort picker**: models from `LLM_MODELS` and the efforts each accepts, probed on demand after boot (never at start-up, R-374); Quick, Balanced, Deep for students; floors for grading and planning | Switch to Deep: trace shows the higher effort; a Quick student's grading call shows the floor effort; with one model listed, the model menu disappears | `03` §3.12 | Brief; res04:PICK-01 to PICK-03 | 6, 1 | E |

## 5.5 P0: the eval lab (slices S1 to S3)

| ID | Requirement | Acceptance check | Part | Sources | Stream | Tags |
| --- | --- | --- | --- | --- | --- | --- |
| R-050 | **Metamorphic lever suite**: for every lever, the direction the plan should move, checked by code on all students | `python -m evals levers` reports each relation passing on all 120 dev students; failures list the student and the lever | `06` §6.3 | res03:EVL-01 | 2 | A, E |
| R-051 | **Held-out set** sealed: the runner prints aggregates only; the repo holds its hash | Running on the held-out set prints scores, never profiles; changing a held-out file changes the hash and fails CI | `06` §6.3 | res03:EVL-03; res01 §4.3 | 2 | E |
| R-052 | **Baselines and the oracle share**: plain-model and no-model baselines on the same suites; engine and plan scores reported as a share of the oracle | The eval report has four columns per suite (ours, plain model, no model, the rule-aware baseline of R-389) and an oracle-share line with its date, labelled a hypothesis and undefined when the oracle and the baseline tie | `06` §6.4 | `01` §1.7; res03:EVL-06, EVL-07 | 2, 5 | T, E |
| R-053 | **Judge presets** in admin: one click runs each scenario the judges said they'd try and shows before and after | Six presets (score up, score down, hours halved, course removed, goal changed, new student) each render a plan diff with reasons | `07` §7.2 | res03:LAB-04 | 2, 7 | A, T |
| R-054 | **Deliverables**: README with run steps, data guide, tested model, scope, licences; a 3 to 5 minute video | README sections present (checked by a script); video between 180 and 300 s; the release check runs on the exact ZIP (R-387) | `07` §7.4 | PS §6; I-503 ranks 6, 10 | 1, 7 | H, T |

## 5.6 Slices and open questions for the P0 rows

**Slice per row** (the build order is `09` §9.3): S1: R-001 to R-014, R-023 to R-026, R-030, R-031, R-039, R-040 to R-042, R-050, R-051. S2: R-020 to R-022, R-027 to R-029, R-032 to R-038, R-043, R-044, R-046 to R-048, R-053. S3: R-045, R-052. S4: R-054.

**Rows resting on an open question.** Build to the recommendation, but keep the switch cheap until the product lead or tech lead answers (`10` §10.3):

| Open question | Rows that depend on it |
| --- | --- |
| Q-FRONT (which frontend) | R-032, R-037, R-043, R-044, R-046 and every UI row |
| Q-ENGINE (prototype 2's engine) | R-020, R-024, R-025, R-029, R-030, R-031 |
| Q-UNIT (practice units) | R-023, R-024, R-027, R-130 |
| Q-PROOF (proof rule) | R-025 |
| Q-GOAL (goals and depth) | R-009, R-027, R-141, R-166, R-167, R-201 |
| Q-HINT (points and hints) | R-034, R-154 |
| Q-MODEL (exact ids) | R-003, R-046 |
| Q-VOICE | R-100 to R-105 |

**Tech-mechanism notes (2026-11-21):** R-272 (`05c`) widens R-002 so the egress test covers every call type in `04g` §1; R-246 (`05c`) adds a shadow run of prototype 2's rule beside R-025, without changing the rule that ships.

P1 and P2 rows: `05b-requirements-p1-p2.md`. Tech-mechanism rows: `05c-requirements-tech.md`.
