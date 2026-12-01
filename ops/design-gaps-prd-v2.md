# Design gaps against PRD v2 (temporary note, 2026-11-30)

**Temporary.** This note gets folded into the PRD parts (`03`, `05b`) and `ops/design-todo.md` after the product lead's feedback, then deleted. Not committed.

**Read against:** PRD v2 on **main** (2.1-draft plus the 29 Nov endterm pass, 26 files). The `prd-v2` branch is the 19 Nov copy and is out of date. **Compared with:** the design prototype `/mvp` (`wbs/1.1-ui-prototype`, 7a945c1), the holo card and pack (`wbs/1.3-holo-card`, 345a14e), and MVP 1.1's `prototype/web` (`wbs/2.5-prototype-1-1`) where it has a screen the design prototype lacks.

**Status words:** **Exists** = the screen is there and matches the PRD. **Partial** = the screen is there but misses PRD states or rules. **Missing** = no screen in any branch. **Elsewhere** = MVP 1.1 has it working but not in the Board look.

**Priority:** **D0** = a P0 row cannot pass without this design. **D1** = P1 row in S2 or S3 with high judge visibility. **D2** = P1 or P2 that can wait or be cut. The P0 freeze is 2 Dec; S4 (3 to 6 Dec) takes no new features.

## 1. Five gaps under everything

These cut across every place. Fix them first, or every screen below needs reworking twice.

| # | Gap | Today | PRD v2 says | Rows | Pri |
| --- | --- | --- | --- | --- | --- |
| G1 | **Which frontend is judged** | Two apps: the design prototype (Board, holo, avatar) and MVP 1.1 (real API, mock, admin) | Q-FRONT: MVP 1.1 as the base, design components ported in. Still listed as open in `10` §10.3 | All S2 rows | D0 |
| G2 | **Navigation** | Floating tab bar with 4 places (Today, Plan, Board, You), prompt bar on top | A left rail of 6 places (adds Arena, Notebook), dock under every place, changes tray, one badge, keys `1` to `6` and `/` | NAV-01 to NAV-07; R-187, R-188, R-189 | D1 (structural) |
| G3 | **Proof language** | Five words, including "You said so" and "Practising" (`journey.ts` `PROOF_WORD`; `ops/design-todo.md` still asks for 5 states) | Four words (Not started, In progress, Shaky, Proven) with a code-filled evidence line, plus a level (Beginner, Intermediate, Advanced), "Goal asks for Advanced", "not checkable yet" and "Read only" | MOD-01 to MOD-08, DAT-02; R-023, R-024, R-190, R-229 | **D0** |
| G4 | **Who Plux is on screen** | **Settled (product lead, 2026-11-30):** no woman persona; Plux keeps its current face, the ink face in a cap that matches the brand mascot. PRD `03b` §5 updated; R-124 withdrawn | 03b §5, MOOD-01 to MOOD-04; R-198 | Done |
| G5 | **States** | Mostly the happy path on sample data | Every model surface has a code-led fallback (PRN-12); loading names its step; offline, failed save, model down, over daily cap, no key | R-011, R-012, R-260, R-271, R-273, R-374 | **D0** |

## 2. The map, by place

### Onboarding

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| Hello, AI disclosure | Exists | PLX-01, R-041 | "Meet Plux." with the fixed line "Plux is an AI. It can be wrong…" on /mvp; "professor" stays only on the frozen `/` | — |
| Teach-a-junior opener and test-out | Exists | LOOP-23, R-021 | Built on wbs/1.10 (`mvp/onboard.ts`): teach tiles, a 3-question test-out with the first-evidence clock, and "Nothing yet" into a 3-minute micro-lesson | — |
| Rapid fire | Exists | LOOP-20, LOOP-21, R-020 | 3 to 8 questions, early stop on the first gap, dots with no score, "Found one" with its card. Answers are taps; voice answers are deferred (handoff) | — |
| Goal pick, "Not sure yet" | Exists | YAP-01 | "I'm not sure yet" opens a three-question talk (enjoy, tried, afraid) that ends in two or three trial journeys, worked out by code (`trialsFrom`) | — |
| Interest vs evidence, fit band | Exists | IVE-01, R-022, R-340 | In Plan's Goals view (built with Plan). Day 0 has no evidence yet, so onboarding doesn't repeat it | — |
| When-then moment, week target | Exists | WHEN-01, ECO-04, R-160 | Its own step after time: moment chips or a typed one, and 2 to 7 proof-days. The deck is labelled for the moment, and the ring and lapse line use the target | — |
| First screen is a question | Exists | LOOP-28, R-197 | Built on wbs/1.10: the door question on Today (`doorAsked`), once a session, with "Not now" | — |

### Today

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| Today layout | Exists | NAV-07, R-227 | Built: one question, one next step, one "Also waiting" line with counts (deck, to-dos, changes, packs), proofs this week with the ring. See ops/handoffs/2026-12-01-prd-v2-build.md | D1 |
| Daily Deck (swipe) | Exists | DLY-01 to DLY-07, R-032, R-031 | Built (Today.tsx DailyDeck), plus the class recap card | **D0** |
| Proactive to-dos | Exists | TODO-01 to TODO-04, R-038, R-125 | Built (Today.tsx TodoList): card, Accept / Skip with a reason, "Why this?", return check | **D0** |
| Comeback | Exists | CMB-01 to CMB-04, R-048, R-195 | Built, now triggered by the CMB-01 lapse line (rhythm.ts) | **D0** |
| Streak, weekly ring, stop line | Exists | ECO-04, ECO-06, R-035, R-156, R-196 | Ring with the week target; stop line with "Keep going" (points halve, ECO-10); exam and weather days excused from the gap | D1 |
| Packs | Exists | PACK-01 to PACK-09, R-150 | Shelf (#today/packs): charging and charged, long-press contents, bronze, silver, gold, exam-week quiet; opens with the holo pack | D1 |
| Exam countdown | Exists | EXM-02, R-192 | Header tile from real dates only, "When's your DS mid-sem?" ask, after-exam pick-up (R-313). Exam mode reordering the plan is deferred (handoff) | D1 |
| Continuity lines | Exists | KNW-20 to KNW-29, R-313, R-314 | Exam, promise and life-event lines, one a day, by code (rhythm.ts) | D1 |
| Weekly reckoning | Exists | OUT-13, KNW-25, PLX-10 | #today/week: day tiles, kept of planned, one pattern (3+ instances), "anything outside?" | D2 |
| Campus weather | Exists | OUT-12, R-143 | "Slammed this week": 5-minute dose, what slips, Undo | D2 |
| Class recap, .ics, booking | Exists | CLS-01, REM-01, REM-02, R-161, R-162, R-220 | Recap cards after a timetabled class; "Book the next one" downloads an .ics made in the browser | D2 |

### Plan

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| The trail (top to bottom, cup) | Exists | TRL-01 to TRL-07, R-037 | Built (Trail.tsx), Plan's first view on /mvp; Q-TRAIL answered by the product lead 2026-11-30 | **D0** |
| Trail extras | Exists | TRL-03 to TRL-06, TRL-08, R-157, R-207, R-225 | Sourced cup facts, the letter at the cup, the skip list with Add it back, the peek past the cup (scroll resists), the 404 with the next goal. Cup-full maintenance view deferred (handoff) | D2 |
| Plan nodes and cards with levels | Exists | MOD-01 to MOD-08, R-023, R-024, R-190, R-229 | Levels and the four words; "Counts for", "Opens", "In n of our m past papers" (now gated per EXM-01); the honest radar tag on every card | **D0** |
| Change cards | Exists | R-014, R-254 | ChangeCards: plain words, before and after, the factor, Undo; the Degree move toast on Plan | **D0** |
| Degree, Skills, Fork | Exists | PLAN-01, v0.2 §5 | Plus the Goals view: interest and evidence side by side, the fit band, the override line, "Which do you want to test first?" (R-340, R-342 copy, R-343) | D1 |
| Deep-goal maps | Exists | 03g §4, KG-04 | Quant, Designer, Founder, UPSC and higher studies, drawn in Goals with stops, how each is proven, and the goal mock. Not full personas yet (handoff) | D1 |
| CPI runway | Exists | OUT-14, R-142 | Under Degree: CPI, credits, target; SPI per term or "Not reachable" with the best reachable target | D2 |
| Exam view: what this paper asks | Exists | EXM-03, R-199 | #map/exam, from the exam tile: topics by count, the student's proof word, years on hover, gated; "Mock this paper" opens a 25-minute mock in its format | D1 |

### Board

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| Lesson player and stock scenes | Exists | BRD-10 to BRD-14, R-043 | 15 components, 17 stock scenes, side question, Save to notes | — |
| Pointer and focus tags | Exists | BRD-22, BT-01 to BT-13, R-044 | Built on wbs/1.10: focus tags in `scenes/focus.ts`, linted by the validator; the pencil arrives before the word | — |
| Check first, then the lesson | Exists | LOOP-29 | Built on wbs/1.10: `openCheck` and `missStart` in `scenes/arc.ts`, tested in `checkfirst.test.ts` | — |
| Generated lesson states | Exists | BRD-20, R-045, R-139 | Thinking pose past 600 ms, stock fallback, and now a per-card cached replay that opens in one step, with the next two cards written ahead. R-045's 20-lesson run needs the backend writer (handoff) | — |
| New components | Partial | BRD-21, R-140 | BRD-21's seven are built with stock scenes (`scenes/wide.ts`). R-140's audit kinds (graph traversal, sorting trace, probability tree, confusion matrix) are deferred, see the handoff | D1 |
| Level-up moment, stamps | Exists | ECO-09, ECO-11 | The proven reveal, +points with the level-up bonus paid once (25 or 120), and the First try, Called it and Level up stamps. Other ECO-11 stamps belong to the stamp book on You | — |
| Plux gets quieter, Catch it | Missing | BRD-24, BRD-25, R-223, R-224 | P2, outside every slice (`10` line 191). Deferred with its cost in the handoff | D2 |

### Arena (new place)

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| Arena home | Exists | 03 §3.14, MOD-10, MOD-11, R-106 | Up next mock, rooms picked for the goal with the rest on request, a Studio shelf, past results with feedback | — |
| Timed mock | Exists | MOCK-01, R-028 | In the Board look: brief, the timed set with the notebook closed, results, Save on flagged and wrong (R-181), the sprint card on a weak mock. The server lock is the backend's | — |
| Practice, hints | Exists | R-034, R-130, R-165 | Hint rungs free on goal cards, "past paper, {year}" source labels | — |
| Voice mock interview | Exists | M5, R-105 | Interview room with the voice orb, step-out line, per-criterion report with quotes, typing with no mic | — |
| Role play, viva, answer writing, teach-back | Exists | M6 to M9, R-107 to R-110, R-371 | Scenario cards, 12-turn cap, rubric report. Answer writing is the Studio's Pad; teach-back is a card in Today's deck | — |
| Studio: Canvas, Pad, Sheet, Talk, Game | Exists | STU-01 to STU-05, M12 to M23, R-355 to R-368 | Five workspaces on Arena's home (Talk is the pitch room), a report card with code's checks and where they point, Practised until the κ gate, Save to notebook. One task each; more tasks per workspace are deferred in the handoff | — |
| Timed set, ghost run, chocolate problem | Exists | M3, M10, R-151, R-159 | The Studio's Game: 80 items in 8 minutes, the ghost after the run, a spoiler-free result to copy. The chocolate problem is a card in Today's deck | — |

### Notebook (new place)

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| Course notebook (slice A) | Exists | NB-01 to NB-04, NB-06, R-178 to R-181, R-185 | The page filed by code in syllabus order with mastery dots, course, goal and mix shelves, the empty state. Board lines, side answers, scenes and deck misses save into it and survive a reload; a saved scene draws again with its check, as practice; the notes pane shuts during checks | — |
| Plux's edits as a diff | Exists | NB-05, R-182 | One proposal beside its block with Accept, Decline, Edit and Undo, and the version history with restore. The dock's propose_change is the backend's | — |
| Make me notes, cheat sheet | Exists | NB-08, NB-09, R-184, R-186 | Make me notes drafts from class notes as one proposal, weak skills first, every line cited, a skill with no notes says so, Decline leaves nothing. The one-page view downloads on this computer | — |

### You

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| What Plux thinks you know | Exists | YOU-10, R-221 | Four proof words with the why line, "That's wrong" opening a 60-second check | — |
| What Plux knows (memory) | Exists | KNW-33, KNW-34, YOU-12, R-305 | Sections, a source line per row, Edit, Forget, Keep, Pick-ups and Memory switches, Forget everything with one confirmation, the empty state | — |
| Stamp book, chalk tiers, shop | Exists | ECO-02, ECO-11, ECO-12, R-194 | You → Stamps and chalk: the tier from the lifetime total (100 × n², stars past 10), the stamp book with counts (Board and Game stamps collect into it), the shop with its limits; spending never lowers the tier. Kept across reloads | — |
| Sure and right, solo rate | Exists | DLY-06, AIR-05, R-033, R-127 | Two rings on Your proof, waiting until 20 sure answers and 5 solo tries | — |
| Settings | Exists | PLX-09, MDL-01 to MDL-04, LANG-01, R-046 | Quick, Balanced, Deep with a speed hint and the chat-only line; the model menu only with more than one model; the conversation language (English, Hinglish, Hindi) with teaching kept English; tone | — |

### Dock and Just talk

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| Dock | Exists | NAV-02, R-042, R-188 | In the left agent sidebar: streaming sentence by sentence with the tool's card, answers about what's selected, quick capture with Undo, `/btw` side questions kept out of the thread with Keep as a note, talk | — |
| Dock fallbacks | Exists | R-011, R-012, R-260, R-271, R-374 | Blocked names the rule and offers the nearest option; slow and down models get a code-led reply that says so; "Out of words for today" past the cap (dev flags `?dev&model=`, `?dev&words=0`) | — |
| Changes tray | Exists | NAV-03, NAV-04, R-189 | Today's changes from the dock, Accept or Undo on each, one badge | — |
| Just talk (full screen) | Exists | YAP-01 to YAP-05, R-120, R-122 | Talk opens full screen from the dock: "Why is this here?" and a switch rehearsal with carry-over and hours, never changing the plan itself. Trial journeys are in onboarding's "I'm not sure yet" | — |
| Voice states | Exists | VOX-01 to VOX-05, R-101 to R-104 | Ready, Listening, Thinking with the reflex line, Speaking, Cut off (barge-in), No voice with typing taking over; a spoken yes never approves a change. Speech to text is the backend's | — |
| Off the record, Keep this, abuse and distress lines | Exists | KNW-32, KNW-35, PLX-02, PLX-06, R-303, R-306 | The sidebar's Off the record switch and line (back on the record drops those turns; nothing drafted); Keep this · Not now on a sensitive thing, kept 14 days; harassment gets the fixed line and a repeat ends the turn, logged; distress goes to the counselling centre and Tele-MANAS, keeps nothing and quiets the continuity line for 24 hours | — |

### Admin and eval lab

| View | Status | Rows | What's lacking | Pri |
| --- | --- | --- | --- | --- |
| Admin console | Exists | R-007, R-025 to R-027, R-036, R-039, R-053, R-246 | On /mvp at `#admin`, plain tables in five tabs. Students and clock (+1, 3, 7 or 30 days with a simulated student and an event log; injected events); judge presets for six levers with before and after, reasons and the change card that names the edit; the lever suite run live; catalogue edits that re-check plans; the question bank by trust status with the figure flag and R3 coverage; the proof rule beside its shadow. The full MVP 1.1 set (attention feed, funnel, twins, cost) is not ported, see the handoff | — |
| Eval lab | Exists | EVL-01 to EVL-06 | `#admin/evals`: bars that rise after two passing runs, the 12-cell model grid per call type with the default picked by code, held-out aggregates and baselines with the oracle share, and the generator-and-judge review queue. Only the lever suite runs live; the rest are sample numbers labelled so until `python -m evals` is connected | — |

## 3. What I'd do in the next two days

The P0 freeze is 2 Dec. In order, smallest change first:

1. **Settle G1 and G4 with the leads** (half an hour). Every other line depends on which app we port into and which face Plux has.
2. **G3, proof language on cards and Plan nodes** (D0). The four words, the evidence line, the level chip, "not checkable yet" and "Read only". This also fixes the stale rule in `ops/design-todo.md`.
3. **Onboarding: teach-a-junior, test-out, rapid fire** (D0). It's the first 3 minutes a judge sees.
4. **Today: Daily Deck and the to-do card** (D0), with Today cut down to one question, one next step and "Also waiting".
5. **The trail with the cup** (D0). Answer Q-TRAIL first.
6. **G5, the fallback and error states** for the dock and the model (D0). Cheap, and they stop a demo from breaking.
7. **Arena shell with the mock in the Board look** (D0 for the mock), then the rail (G2) so Arena and Notebook have a home.

Everything marked D2 stays out until after the freeze, or goes on the cut list (`08` §8.3).

## 4. Questions for the product lead

- **Q-FRONT:** is it settled that MVP 1.1 is the base and the design prototype's pieces get ported in? Design work goes into whichever app is judged.
- ~~**Plux's face**~~ settled 2026-11-30: the current face stays, no woman persona.
- **Q-TRAIL:** does the trail replace Plan's main view, or sit as a tab?
- **Rail:** six places in a left rail means the floating tab bar goes. OK to replace it, keeping the prompt bar's look for the dock?
- **Admin look:** fine to leave admin in MVP 1.1's plain kit with one readability pass?
