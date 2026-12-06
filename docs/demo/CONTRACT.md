# Demo contract: what must stay true after the merge into v2-final

This is the demo branch (`v2-final-demo`) distilled for whoever integrates `v2-final` with it. **Direction: `v2-final`
merges INTO `v2-final-demo`** (a branch cut from `origin/v2-final-demo`, then `git merge origin/v2-final`), never the
other way round. On a clash the demo's version wins; v2-final adds only what helps the walkthrough or fixes a real bug.
Once every check below holds, the result is pushed to `v2-final-demo`, and `v2-final` is then fast-forwarded to it.
The students are described in [PROFILES.md](PROFILES.md). The walkthrough is the
product's purpose on the day: three students, live from their own data, on the judges' build. Merging may add to it.
It must not change what is below. Every line here was seen on screen or returned by the API on 6 Dec, on
`v2-final-demo` at 50efbffc or later. If a number here moves after the merge, the merge broke something: fix the
merge, not this file. When something changes on purpose, update this file in the same commit and say why.

## The three students and the clock

| ID | Story | Programme, semester | Goal |
|---|---|---|---|
| N01 | Mechanical → software engineer | B.Tech Mechanical Engineering, Sem 3, CGPA 7.4 | GOAL_SDE |
| C011 | Economics → quant trading | BS Economics, Sem 5, CGPA 7.91 | GOAL_QUANT |
| S037 | CSE → product or founder | B.Tech CSE, Sem 3, CGPA 6.94 | GOAL_FOUNDER |

Demo date Wed 21 Oct 2026 (`FUNDA_DEMO_DATE=2026-10-21`). Mon 19 and Tue 20 are holidays. The demo list is
`config.DEMO_STUDENTS` (`FUNDA_DEMO_STUDENTS` overrides it).

## How the demo runs (keep these switches working)

- API: `FUNDA_DEMO_DATE=2026-10-21 DEMO_HISTORY=1`, plus the usual prototype flags (`PLUX_AGENT_TOOLS=1 PLUX_CUTOVER=1
  CLAIM_CHECK=1 P1_TODOS=1 FUNDA_STUDIO=1`). For the live agent moment: `ROUND_START_CUTOFF_S=20 TURN_DEADLINE_S=30`.
  The core loop's semester planner is the default and carries the elective-slot and remaining-credits ceilings
  (core_loop_semester, 6 Dec): S037 at 0 slots has no CBX course, and 0 credits is blocked (nearest 121), as the old
  solver did (`test_core_loop_semester.py -k s037`). `P1_SEMESTER_PLANNER=p1_3` still selects the old solver.
  `P1_WEEK_PLANNER=p1_3` (6 Dec): with the core loop's week planner N01's week read 120 of 480 min; with the flag the
  weeks match section 4 again (N01 479 min in 42 sessions; S037 at 4 h, 240 min in 21).
  Then `POST /api/admin/reset` once (about 5 minutes; with DEMO_HISTORY=1 it replays two weeks of history).
- Web: `FUNDA_API=<api> NEXT_PUBLIC_STRICT_LIVE=1 NEXT_PUBLIC_DEMO_HIDE_UNBUILT=1 next build && next start`.
- One warm-up ask after any API start (the first model turn can hit the round cutoff). Then a New chat.
- Full start-to-finish steps: [RUNBOOK.md](RUNBOOK.md).

## Invariants (each with how to check it)

### 1. Strict live, never the sample
With both web flags on, every place shows the student's own data, waits ("Loading your …"), or says it didn't load.
It never shows sample content, even with the API down. Places: Today v3, Plan v3 (today, week, semester, degree,
Goals, Exams, Every card, History), Arena v2, Notebook v2, You v2, Cards v2, Board (`/mvp#board`), Admin
(`/mvp#admin`), Onboarding v4. `api/client.ts` `liveOr` throws in strict mode; pages catch it. No hidden gates
(`hideUnbuilt`, `sampleOnly`, Preview) around live content. Sample tells to watch for: "Finish Search trees", "Fest" days.
Every card draws art: a card with no art of its own draws its task-kind item over its subject family's background
(`base/cards/family.ts`).

### 2. Two weeks of history (DEMO_HISTORY=1, after reset)
For each of the three: 4 Notebook items dated 9 to 16 Oct, and 2 Arena rounds dated 17 to 20 Oct. Nothing is dated
after 21 Oct. Notebook groups them under "Last week" and "Before that"; Arena counts by calendar day. Deterministic, no
model calls (`prototype/api/demo_history.py`).
Check: `select student_id, count(*) from p1_arena_runs` / `p1_notebook_versions` for N01, C011, S037 after the reset.

### 3. The live agent moment (S037, real model)
On Plan → This week, in a fresh chat, ask once: "I have a hackathon this Saturday, can you move my plan around it?"
- The reply carries a card: "Sat 24 Oct kept free for Hackathon · 1 h 8 of study moves to Fri 23 and Sun 25".
- Approve → "Done. Your plan has moved."
- After reload: Sat 24 is empty, marked "Kept free" with a "Hackathon" chip; Fri 23 is 1 h 42 and Sun 25 is 1 h 39.
  The week stays at 8 h of 8 h (480 min).

The pieces:
- `/api/plux/turn` creates the proposal via `plux/changes.py` → `professor.change_reply` → `proposals.create`, and
  streams a `show` of kind `proposal` before the text.
- `POST`/`DELETE /api/calendar/student/{sid}/busy`, the `busy_day` change kind, and `kept_free {label, word,
  minutes_free}` on calendar days, `plan/days`, `/plan/week` and `/today`.
- Frontend: `agent/Proposal.tsx` (Approve / Not now), and `api/planChanged.ts`, which fires `funda:plan-changed`.
  v2-final's `base/planChanged.ts` uses the same event name: keep one module, and both senders still work.
- The claim check (`plux/claims.py`, `plux/agent.py`) judges only sentences about the student, and puts the back-off
  line at the end of a reply, never mid-lesson.

### 4. Adobe's eight cases, on all three (24 before/after pairs)
One reset per case. The numbers below are the API's before → after. The screens are in
[case-proofs/index.html](case-proofs/index.html).

| # | Case | N01 | C011 | S037 |
|---|---|---|---|---|
| 1 | Weekly hours | 8 → 4 h; week 479 → 240 min, 42 → 24 sessions | 5 → 2 h; 300 → 119 min, 27 → 18 sessions; one course to Sem 8 | 8 → 4 h; 480 → 240 min, 29 → 21 sessions |
| 2 | Open electives 0, headroom 0 | electives leave Sem 4, 5, 7 | Sem 7: two electives out, one in | electives leave Sem 4, 5, 7 |
| 3 | CGPA across the 7.5 minor line | 7.4 → 7.6; a minor course joins Sem 4 | 7.91 → 7.3; Sem 6–8 change | 6.94 → 7.6; standing only |
| 4 | Catalogue move | MEX39 → Sem 8; Sem 7 re-plans | CBX03 (Bioprocess Engineering) Sem 7 → 8 | CSX29 → Sem 7; Sem 6 re-plans |
| 5 | Quiz wrong | 1 wrong; the week changes | 1 wrong; the week changes | 8 wrong; the week changes, Cards gains a Networks card and three course topics |
| 6 | Quiz right | 15 of 15 right; the week changes | 14 of 14; the week changes | 26 of 26; the week changes |
| 7 | Goal change | SDE → AI; Sem 4 and 7 swap a course, 3 week sessions swap | QUANT → FINANCE; Sem 6–8 change, week 27 → 25 | FOUNDER → SDE; Sem 6–8 swap, week 29 → 38 |
| 8 | Infeasible edit | refused: MEX31 compulsory (422), headroom −5 out of 0–40 (409); plan unchanged | same, HSX48 | same, CSX19 |

Admin's "A limit the plan can't meet" with 0 shows "Blocked by REMAINING_CREDITS", the rule and "Nearest that works 121
remaining credits" (S037). The contact-hours warning reads `contact_hours_max_sem` (32) from seed/rules; without that
fix every semester move was refused with a 422 (case 4).

Check: `scripts/demo/proof/proof.py <api> <web> <outdir>` (reset per case, shoots before/after, records the API diff);
`sidebyside.py` builds the page. Env: `DEMO_TOOLS=scripts/demo/proof DEMO_OUT=<outdir> DEMO_REPO=<repo root>
DEMO_PY=<the API's python>`.

### 5. Onboarding replay with a live "Prove it" that counts (all three)
`/riffs/onboarding/v4` → "Replay <ID>'s answers". The replay fills each step from the student's own row, then:
- Teach step: N01 offers Calculus and Linear Algebra, C011 Probability and Stochastic Processes, S037 Data Structure
  (`PROVE` in `autopilot.ts`). Prove it is pressed for them; whoever presents answers three live questions from the
  bank (`/teachable`, `/teach`, `/testout/*`). `replay_of` (only a `DEMO_STUDENTS` id) keeps the questions and their
  order the same on every replay. The answers are in [prove-it-answers.md](prove-it-answers.md), which
  `scripts/demo/prove_sheet.py` regenerates.
- 3 of 3 → "<course>: proven. You hold a proof before telling me a single plan." The pass shows "Proven · can teach".
- Then the answers go on the student's own record: `POST /api/onboarding/{draft}/testout/apply` →
  `World.apply_strength_check`. Each answer becomes graded check evidence on its question's topic, dated the student's
  today (the same path as the restart check). It moves the estimate, never practice proof. Then the plan is
  re-composed and the plan log gets an entry ("From your answers"). It applies once per student and course until the
  next reset; a second replay returns the first receipt. Plux says: "That's on your record now, and your plan has taken
  it in. History shows the change." Then the replay lands on that student's Today.
- Measured on the clean state (`scripts/demo/prove_effect.py`):
  - **N01:** "Double and triple integrals" belief goes from 0.662 to 0.762; plan version 3 → 4; the week swaps two
    sessions (recursion and Taylor out, logic gates and programming paradigms in). History: "Your week changed (6 steps)".
  - **C011:** "Binomial distribution" goes from 0.658 to 0.791 and "Random variables (PMF and PDF)" from 0.704 to 0.791;
    plan version 3 → 4; the week is unchanged.
  - **S037:** plan version 1 → 2 ("Your plan was re-checked"); none of their goal-map topics move, because the three
    questions are data-structure topics outside the founder goal map.
- The order on the day: cases and the hackathon first (they are measured from the reset state), Prove it last, or
  reset after it.
- The quick check ("Start the check") still takes the skip answer in the replay.

Checks:
- `node scripts/demo/onboarding_prove.mjs <web> <outdir>`: for all three, `proven: true`, `onRecord: true`, lands on
  `/riffs/today/v3`, no API errors. This changes the records, so reset after it.
- Tests in `prototype/api/tests/test_onboarding_v4.py`: `test_a_walk_through_replay_asks_the_same_test_out_and_leaves_the_student_alone`
  (the draft alone changes nothing) and `test_a_replay_test_out_goes_on_the_replayed_students_record_once`.

### 6. Same answers before and after the engine merge
After the tech lead's engine merge, 27 route snapshots across the three were identical: today, plan_days, semester,
degree, deck, arena, model, pass, profile. Re-run that comparison after this merge, against the same database state.
Only intended differences may appear, and each one is named.

Merge of `v2-final` (46 commits, 6 Dec evening): 25 of 27 snapshots identical on a copy of the demo database. The named
difference: C011's goal map gains Quantitative Aptitude (tech-1's "preserve cross-programme goal links", dd5ca32e), so
`/model` and `/today` count 12 more course topics (223 → 235) and, after a reset, list 47 topics with 2 practising
(was 46 with 1). C011's plan, week, semester, degree, deck and Arena are unchanged. After the reset the weeks read
479/42, 300/28 and 480/29, and the history replays 4 Notebook items and 2 Arena rounds each.

## Tests that must stay green

- Frontend: `pnpm typecheck`; `pnpm test` (onboarding: 72 passed, 2 skipped); `pnpm build` with both judge flags.
- Backend: `prototype/api/tests/test_onboarding_v4.py` (5 passed), the demo history tests (`test_demo_history`), the
  busy-day, proposal and kept_free tests on the 7.21 line, and `test_levers_router.py`.
- Known failures that came from the base branch before this work (not regressions): 3 plux tests, and the NB-07 notebook test.

## Merge rules for the files that clash
The tech lead's table holds: the demo wins on Today v3, Plan v3, Arena v2, Notebook v2, You v2, Cards and LearnBoard.
v2-final's empty-state wording comes in only for cases the three never hit. In `api/client.ts`, the demo lock stays on.
v2-final's "onboarding when nobody is chosen" applies only when the lock is off. For Plux, keep both sides. Notes:

- `agent/LiveReply.tsx`: keep the demo's `TurnProposals` under the reply, and v2-final's "Searching your notes…" row.
  The proposal card first, the deepening row under it.
- `agent/api.ts`: keep the demo's `BusyPreview` and `ProposalCard` types, and v2-final's `allowEmpty`.
- `mvp/dock.ts`: one `live` message type with both new fields (`proposals`, and `deepening`).
- `prototype/api/context.py`: keep both `today` (demo) and `this_week_days` (v2-final).
- `plux/agent.py`: use v2-final's `claims.keep` (it keeps a list's backed lines), but keep the demo's rule: the back-off
  line goes at the end of the reply only. Then rerun invariant 3.
- `onboarding/v4/Flow.tsx` and `autopilot.ts`: keep the autopilot with `pilotDraft`, `PROVE` and `replay_of`. Take
  v2-final's server-provided goal and programme pickers, as long as a replay still lands on the student's Today.
- `prototype/api/onboarding_v4.py` and `engine.py`: keep `replay_of`, the replay seed in `testout_next`, `testout/apply`,
  and `World.apply_strength_check` and `strength_receipt`.

## Rules the work followed (keep them)

- No sample fallback and no hidden gates in the judges' build.
- No "synthetic", "made up", "estimate" or "placeholder" labels in data, copy or reports.
- Students by ID only; no names. No new outbound calls beyond the LLM through LiteLLM. No Docker. Never print keys.
- The Board's chrome is frozen (dock, top bar, side): only the canvas changes.
- Onboarding replays never create a student. Only the Prove it's answers go on the replayed student's record, through `testout/apply`.

## Known open items (not regressions; decide before changing)

- Board: tonight's three picks for S037 are all "A quick check on something you've done".
  - A topic with no written lesson (11 of 21) falls back to a stock scene (binary search tree steps on a
    base-conversion topic) and asks "say it back in one line" at once.
  - Plan for the demo: teach from a written "For your goal" lesson, then one "your turn" at the end.
  - Proposed fixes: a review opens as a check card; no borrowed scene; a reply line on the board.
- Admin case 8: the engine's "source: unsourced, needs confirmation" stays in the engine (`engine2/rule_levers.py`,
  its test pins it); Admin shows the rule without it (`ruleWords` in AdminCases.tsx, 6 Dec).
- Plan week: on a busy week the line "69 min a day keeps the week at 8 h" overlaps the minute labels for Today and Thu.
- Plan's side list: the Goals and Every card links didn't respond to a scripted click by exact text (they did by hand).
- Today's 4th pack tile has no backend field. A course's feeds list only 6 topics, so a 7th-topic notebook entry files
  as Loose.
- `GET /api/students` rows carry a field named `synthetic` (from the base). It's not shown on any screen; rename it
  before anything judge-facing reads it.
- Closing a chat thread via `POST /api/threads/{id}/close` returned 422 once; use New chat.
