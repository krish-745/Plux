# Prototype 1.1, Part 4: adapt to how each student behaves, and the test panel

> Part of `docs/architecture/prototype-1-1-plan.md`, split out to keep each file loadable. Written 16 Nov by tech-pm. Everything here is a plan, not a decision, unless it is marked **Agreed** or **Tested**.

## Where this comes from

| Source | What it adds | Where it lives |
| --- | --- | --- |
| Engine loop review (tech-2, 16 Nov) | Onboarding, personalisation, adaptation, mastery, triggers and events: today versus proposed, labelled Agreed, Tested, Meeting or New | `Engine-Loop-Improvements.pdf` (not in git; summarised below with its labels) |
| Adaptive difficulty (tech-2, 16 Nov) | Six steps: pick by level, a confidence number, step down on a slip, attempts and time, difficulty learned from answers, wiring | `docs/architecture/adaptive-difficulty.md` |
| Retention pipeline (tech-2, 16 Nov) | The review ladder, the shadow log, pooled FSRS-6 behind a guard, per-student scale | `docs/architecture/retention-pipeline.md` |
| 16 Nov meeting | Graph source, onboarding, checks, mastery | `ops/insights/2026-11-16-meeting-kg-source-mastery.md` |
| Retention background | Revision results and the review log task | `ops/insights/I-505-retention-and-revision.md` and `ops/tasks/T028-log-every-review.md`, both on main, not on this branch. `experiments/retention/` is on `wbs/5.1-research` |
| Lead's notes on the test panel (16 Nov) | The admin page becomes a test panel. One-click suite, scenario presets with variables, day/week/year views, graphs and tables, automatic graders, Langfuse for LLM calls, a model dropdown, students you can read at a glance | This file, section P1 |

**The one idea behind Part 4.** Today a student is a profile plus right or wrong answers, and the engine's numbers are fixed. Part 4 makes the loop read **behaviour**: pace, gaps between sessions, skips, hints, "Don't know", repeats, forgetting. A few of the fixed numbers then **drift per student over time, within limits, and always back toward a default.** A test panel shows all of it, so we can see what the product does for each kind of student without opening the product.

## Rules for all of Part 4

1. **Replay stays exact (PS section 5, A9, A10).** A per-student value is a pure function of that student's event log up to the current time. Replaying the log gives the same value and the same plan. Nothing is learned "live" outside the log. **Adapters apply at replay time, never at write time:** we store raw seconds, expected time, attempts and hints, and derive pace, repeat weight and the rest whenever the log is replayed. Scaling at write time would make an admin edit's replay differ from a fresh run.
2. **Pooled values change only at set points.** A number fitted across many students goes into a frozen, versioned file, and only if it beats the default on held-out answers (the guard in `retention-pipeline.md`, step 3). Every plan version records the params version it used.
3. **Shrink toward the default.** A per-student value is `(n0·default + n·observed) / (n0 + n)`, clipped to its bounds. With few answers it stays near the default; with many it moves.
4. **One student model for mastery.** `kt_engine`, fed through the evidence path, decides mastery and proof, as in W3. Under `d017` (already the prototype's preset, `prototype/api/config.py:60`) its proof gate also needs the Elo estimate it keeps inside itself (`kt_engine.py:66-85`, `ELO_K`). That is still the one model. The diagnostic's grid posterior (`prototype/api/diagnostic.py`) only chooses the next question and when to stop. Choosing never decides mastery. `engine/diagnose.py`'s Elo (adaptive-difficulty 4.1–4.5) is stream 5's. We use it only once tech-2 wires it (their step 4.6), and the plan then names which model makes each decision.
5. **Never shame.** No streak guilt and no "you missed N days" (PRN-08). Every message about behaviour is checked by a grader (P1).
6. **Signals stay on our machine** and go through LiteLLM only when an LLM is involved.

## Who builds what

Stream 2 (tech-pm) builds what sits in `prototype/`, `evals/` and `kb/src/kb/eval/`:
- event capture;
- the parameter registry and adapters;
- onboarding v2;
- the test panel, the scenarios and the graders.

Everything in `engine/`, `experiments/prototype_1/` (normaliser, triggers, `kt_engine`, settings), the Professor's question generation and the question data becomes a **task for its owner**, with our adapter as a bridge until it lands. Each row below says which.

---

## P0. Capture behaviour (stream 2, 1 day)

Today only the score goes in (`World._event`). Of the 11 named events, only answers and `review_due` exist.

| Event | Fields | Written by | Feeds | Today |
| --- | --- | --- | --- | --- |
| `answer_given` | item, score, **seconds**, **attempts**, **hints** (separately), **dont_know**, optional **confidence** tap | check, practise and review screens | ability; T1, T2, T8 | score only; hints counted as attempts |
| `session_started` / `session_ended` | planned minutes, actual minutes | web app | real pace; T9 | not read |
| `step_skipped` | step, reason (optional tap) | week screen | rebalance the week; pace after several skips (ADP-04) | named, not read |
| `topic_revisited` (new) | topic, already proven? | practise screen | archive via T1 | doesn't exist |
| `plan_changed` (new) | version, **trigger**, event id behind it, changed items | engine adapter | the panel's day/week/year views | trigger sometimes missing |
| `exam_near` | course, date | calendar or admin | T10 | named, not built |
| `grade_entered` | course, grade, by student or admin | Stage B card, admin | update cards, maybe move a course | named |
| `kb_changed` | what changed | admin or stream 4 | re-check plans against live Postgres (R8) | named; the planner reads JSON |

- **Storage:** an append-only `p1_signals` table in Postgres (`student_id`, `t_days`, `kind`, `jsonb`), read during replay. Answers still go through the existing evidence path. The extra fields (seconds, attempts, hints, dont_know) go in `p1_signals` under the same event id until `event_store` carries them (a task for tech-2; ADAPTIVE_DIFFICULTY open question 4).
- **"No trigger, no version" (Meeting):** the adapter refuses to save a plan version without a trigger and an event id. Small changes are logged quietly; only real ones show on the student's screen.
- **Check:** a test replays a student's log twice and gets the same `p1_signals`-derived values and the same plan hash.

## P2. Numbers that adapt: the parameter registry (stream 2 builds the registry; owners change their code)

New `prototype/api/params.py`. It lists every number the loop uses: default, where it lives, scope (fixed, per student, or pooled), the behaviour that moves it, bounds, n0, and who owns the code. The panel shows each student's values as "default → now, because …". `experiments/prototype_1/settings.py` `ASSUMED` stays the source for stream 5's numbers. The registry reads it and adds the adaptive ones, so there is one list.

| Number | Default (code today) | Scope | Moved by | Bounds | How it's used | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| Personal pace (seconds vs expected) | 1.0 | per student, n0 = 10 | median of time ÷ expected over correct answers | 0.5–2.5 | On replay, the adapter scales `expected_time` by pace before the normaliser, so the slow penalty (`SLOW_RATIO` 1.5) and the rapid-guess cut (`RAPID_RATIO` 0.15) apply to the student's own pace. **Part 4 follows the PDF: slow and right is never a penalty.** Adaptive-difficulty 4.4's small time cut applies only beyond 2× the student's own pace | adapter: us. Proper fix in `normalizer.py`: tech-2 |
| Rapid-guess cut per question | 0.15 × expected | pooled, frozen file | per-question time distribution (Wise and Kong) | 0.05–0.3 | Fast and wrong counts less. This is the normaliser's existing weight, made per question. It is not e3's guess-aware scoring, which T020 rejected (I-502 #8). Repeated fast-wrong answers trigger a kind check-in, never a penalty | tech-2 |
| Weekly hours | profile hours | per student, n0 = 2 weeks | actual ÷ planned session minutes (the pace dial, Agreed) | ±30% per week, 2–40 h | sizes the week | us (adapter feeds `StudentProfile`) |
| Session length | onboarding answer | per student | median real session | 10–90 min | block size; the restart session after a gap | us |
| Week-one size | average pace | per student | onboarding seconds per question × hours (New, Yudelson 2013) | — | first week fits the student | us |
| Practice target band | 70–85% chance right | per student, n0 = 20 | moves 5 points easier after wheel-spin or two skips, back up after clean runs | 65–90% | which question next (adaptive-difficulty 4.1) | tech-2 (engine); our picker uses it in the prototype |
| Support rung | open question | per student and skill | one rung down on a miss, up on a clean answer: worked example → hinted → MCQ → open (adaptive-difficulty 4.3) | 4 rungs | format of the next question | tech-2 rule; tech-1 format tags; Professor delivers hints (tech lead) |
| Revision share of the week | 10% | per student, n0 = 3 weeks | failed reviews raise it, clean reviews lower it (I-505: 10–20% is enough) | 10–25% | the Revision block | us in the adapter; planner: tech-2 |
| Review gaps | ladder 1, 3, 7, 14, 30, 60, 120 days (D017, Tested) | fixed live; per-student scale **in shadow only** | `student_scale` (retention step 4) | — | due dates; FSRS and the scale stay in shadow until the guard says yes | tech-2. Engine files not pushed yet: **waits on tech-2's push** of `engine/review.py`, `fsrs.py`, `review_log.py`, `personal.py` |
| Drift threshold (T9) | none | per student | 2 × their median gap between sessions, at least 3 days | 3–21 days | when "drifting away" fires | us (signal); trigger: tech-2 |
| Repeat archive threshold (T1) | none | fixed, proposed 3 | revisits of a proven topic | — | "you've already got this", then archive | product lead decides: auto or ask first |
| Repeat evidence weight | full | per item | the k-th repeat of the same item counts `1/k` | ≥ 0.1 | 50 repeats can't prove a skill | tech-2 (normaliser); adapter until then |
| Ability step size | fixed `ELO_K` 0.4 | per student and skill | shrinks as answers grow (Pelánek; New) | — | fixes "3 of 3 right → 0.54". This is D019's option 3 (fast-K bar + Elo, already in `experiments/t020`): about half a day to port into `kt_engine` once D019 is decided | tech-2, after D019 |
| Question difficulty | fixed label | pooled, replayed in order | answers (adaptive-difficulty 4.5) | 1–10 | demonstrated, not claimed | tech-2 |
| Proof bar 0.85, pass 0.70, T2 `STRUGGLE_P` 0.60, T4 `DIVERGENCE_P` 0.20 | as in code | **fixed for the demo** | refit from real activity at set points only (PDF §3) | — | listed in the panel as "assumed". T4 is 20% in code, 25% in memory: the doc says 20% | tech-2 |

## P3. Triggers and the engine preset

| Trigger | Change | Label | Owner |
| --- | --- | --- | --- |
| T1 fast-forward | fires at the level the goal needs ("understands" or "can implement"); also archives topics the student keeps redoing | Meeting | tech-2 |
| T2 struggle | wheel-spin, 10 tries without 3 right in a row (`d017`), then step down to guided practice or a prerequisite | Tested, Agreed | in `d017` |
| T3 done but not checked | also covers everything onboarding was unsure of: 5-minute checks first in week one | Meeting | tech-2 + onboarding v2 (us) |
| T4 goal out of reach | keep options A and B; threshold stays 20% | Meeting | — |
| T7 admin edit | must read live Postgres (R8 adapter) | Meeting | us (R8) |
| **T8 slow but right** (new) | several right answers well over the student's own pace: add fluency practice, never lower mastery | New | tech-2; adapter emits it until then |
| **T9 drifting away** (new) | no session for longer than the drift threshold: bring reviews forward, offer a short restart, no guilt message. One search on drop-off and nudges is still owed before T9 is final (PDF) | New | tech-2 |
| **T10 exam coming** | exam within N days: a sprint week of review and timed sets on that course | Agreed (ADP-10), not built | tech-2 |
| **T11 review due** | a ladder date is reached: add a short review card to the week, at most 8 a week | Agreed (D017), not built | tech-2 |

- **Rules for all triggers:** one re-plan per block; every version names its trigger; priority T7, T6, T5, then struggle, then the rest.
- **`d017` is already live in the prototype** (`P1_PRESET` defaults to `d017`, `prototype/api/config.py:60`): proof bar plus Elo, wheel-spin, the ladder, block re-plan. So the meeting's "3 of 3 right → 0.54" was seen under `d017`, and the fix is the shrinking ability step (P2), not a preset switch. The review ladder is in the preset, but nothing acts on `review_due` yet. That is T11.
- **Trigger names:** T8–T11 follow tech-2's review. W4's `T8_PROFILE_UPDATE` (main plan) is renamed `T12_PROFILE_UPDATE` to avoid the clash, if tech-2 agrees.
- **Bridge or wait (open decision):** T8, T9 and T11 are tech-2's to build in `triggers.py`. Our adapter can emit them from `p1_signals` so the panel's presets can pass before tech-2 lands them, or we wait and the presets show as failing.

## P4. Mastery and retention, as the student sees it

- **Levels (Meeting, New):** tried → understands → can implement → keeps it. A strong first try can jump a level, and a weak result drops one. Until stream 6 tags questions by level, we map by format: `mcq`, `msq`, `numeric` and `short` test "understands"; `code` and `long` test "can implement". "Keeps it" is a passed review after at least 14 days. **The product lead decides** whether levels are shown and what they're called.
- **Strength bar** that fades over time, from `kt_engine`'s own decay evaluated at clock time. It's the same source as Part 5's retention curve, so the two never disagree. The `d017` ladder already in `kt_engine` (`next_review_day`) decides when reviews come due, so this doesn't wait on tech-2's push. Fading shows even when the student is away, because the clock moves, not only new answers.
- **Revision block** in every week, at the revision share from P2. Prerequisites of the next topics come first (I-505).
- **Partial review credit (FIRe, New):** passing a harder topic gives part of a review's credit to the prerequisites it used. Task for tech-2. Not in the prototype until they agree.
- **Review log (T028):** the store is ours. A `p1_review_log` table holds `review_rows` output once tech-2 pushes `review_log.py`. Until then the panel's retention view uses the ladder alone.
- **Over-practice stop:** stop asking once more answers wouldn't change the estimate (Pelánek and Řihák 2018). It's the same rule as the onboarding stop.
- **What we don't claim:** FSRS and the per-student scale didn't beat the ladder on our simulated students (I-505). They stay in shadow and are reported as "built, not better yet".

## P5. Onboarding v2: how it differs from what's built (stream 2)

Built Part 2 differs from the review in five places. v2 is **judged against v1 on E1**: v1 currently misses its 20% bar, with a gain of 1.5–4.1% over 63 students × 3 seeds. v2 must beat v1's RMSE with equal or fewer questions, and report time taken.

| Part | Built (v1) | v2 | Label |
| --- | --- | --- | --- |
| Where we start | Claims set the prior (`PRIOR_MEAN`) | Grades and finished courses set the prior. An **optional** CGPA and grade-band screen moves into Stage A (about 30 s more). Claims only choose what to test first, never the result | Meeting, New |
| Follow-up | Claims are two buttons | The LLM maps the student's words to cards, then asks one multi-select tap: "Which of these have you used?" | Meeting |
| Which question | 2–3 per area, rising difficulty | From the middle of a prerequisite chain (`prereqs()` from R3). A right answer marks the skills below as likely known; a wrong one marks those above as likely unknown (ALEKS-style). Replaces the +0.15 skip-level raise | Meeting, New |
| Stop | Cap 8, 2–3 per area (`STAGE_A_CAP`, `PER_SUBJECT_MAX`) | Stop when one more answer wouldn't change week one's plan. Guards: at most 3 per card, about 12 total (the PRD's number; v1's 8 is under it) | Meeting, New |
| "Don't know" | A miss with no guess behind it | Its own answer: a "teach here" marker. In `kt_engine` it is not a failed attempt; it's a gap with no guessing noise | New |
| After onboarding | The check can be skipped; claims stay "you said" | Week one opens with 5-minute checks on anything still unsure (T3). Unsure means check, never skip | Meeting |
| Two kinds of knowing | One score | "Understands" and "can implement" tested separately, and implementing only when the goal needs it | Meeting |

## P6. What the student sees for each behaviour (added 17 Nov; proposed)

P0 to P5 say what the engine reads and changes. This table says what the student is shown, so no behaviour changes the plan silently and none is turned into a verdict. Part 8 (section D) walks one student through four of these moments and lists the small builds as S1 to S6.

| Behaviour we read | What the student sees | Never |
| --- | --- | --- |
| Slow and right (T8) | "You get these right. A few quick ones to make them faster." | A lower mastery, or the word "slow" |
| Away for a while (T9) | Strength bars a little lower, and one short restart session first | A count of missed days, or a pile of overdue work |
| A weak check (T2) | The change, its reason in one sentence, and "Was this right? Yes / Not this" | A raw trigger code, or a change with no reason |
| Many hints, or fast wrong answers | "Want me to walk through one first?" | A penalty, or "you're guessing" |
| The same proven topic again and again (T1) | "You've already got this. Keep it, or move on?" | A silent archive, unless the product lead picks auto |
| Said it, never tested (T3) | "You told us you know this. Two quick questions to count it." | Treating the claim as proof, or as a lie |
| A review comes due (T11) | One short card, with the last time it was seen | More than 8 a week (D017) |
| A flagged generated question | "Thanks. This one won't count, right or wrong, until we've looked." | A wrong key costing the student, or flags used to keep only right answers |

These are product proposals: they go to the product lead through D008 (trail #4) before any is built. Each sentence is written once, in one file, with one sentence per trigger. A test fails when a trigger has none (Part 8, S1). Copy goes through `/humanizer` and the no-guilt grader (P1 #6).

## P1. The test panel (stream 2; the lead's notes, every item kept)

> How the panel looks, the cohort home screen, student journeys, fast-forward modes and automated testing with Langfuse are in Part 5 (`docs/architecture/prototype-1-1-part5-admin-and-testing.md`). Everything below stays as is.

`/admin` becomes the **test panel**: the control panel for the whole product, so testing never needs the product's own screens. LLM call details stay in Langfuse, and each run links to its traces.

**What the lead asked for, each one in:**

| # | Ask | How |
| --- | --- | --- |
| 1 | Run the whole suite with one click | **Run all** runs E1–E14 and every scenario preset, with live progress, then a results table with pass/fail and a diff against the last run |
| 2 | Run one scenario with changed variables | Pick a preset, edit its variables, then **Run this** |
| 3 | Presets for situations | The scenario table below |
| 4 | Day, week and year views | **Day:** a timeline of events, triggers and plan versions. **Week:** the plan diff per week (added, removed, why). **Year:** lines for mastery, proven skills, retention, chance of reaching the goal, and hours planned against hours done |
| 5 | Graphs and a table | Charts for the year view and comparisons. A table per run: scenario, student, graders, key numbers |
| 6 | Automatic graders | **Deterministic** checks from each scenario's expected behaviour, plus an **LLM judge** for Professor replies, plan explanations and the "no guilt" rule. The judge goes through LiteLLM and is off with no key |
| 7 | Inspect LLM calls in Langfuse | A trace link per run and per item. Langfuse is dev-only and optional: the panel works without it |
| 8 | Model dropdown | Lists models from the LiteLLM config. It applies to the Professor, explanations, question generation and the judge in that run only. Compare two models with the same seed and scenario side by side |
| 9 | "What is S066?" | Every student is shown by a plain label, for example "CS year 2 · low CGPA · 6 h/week · goal: SDE", with the id small and grey. A league table sorts students from struggling to doing well, coloured by the graders |
| 10 | See how each change affects each student | Changing one variable re-runs that student. The panel shows a before/after diff of plan, mastery and triggers |

**How a run works:**
- Each run uses a **throwaway Postgres schema** (`run_<id>`) and its own `World`, so demo students and live data are never touched. The schema is dropped after the run. Results are saved in `p1_runs` (`jsonb`) and `evals/out/`.
- Simulated answers need a **behaviour simulator** that doesn't exist yet. Today `World.simulate_week` draws right or wrong from one `quality` (0.9, 0.6 or 0.25), and `evals/sim`'s source is on `wbs/2.2-harness` (only `.pyc` files here). New `evals/behave.py` (ours) generates seconds by pace, session gaps, skips, hints, guesses, repeats and forgetting from the scenario's variables, seeded.
- **Graders report "blocked by question bank" separately from "failed".** A topic with fewer than 2 gradable questions can't be proven under `d017` however well the student does (I-502 #1, D019), so it never counts against the engine.
- **The first panel run is a baseline, and four of the lead's five presets will fail it** (not studying, slow, revision, repeats), because T8, T9, T11 and the archive aren't built. That is the point: the table shows what's missing, then turns green as P0–P4 land.
- The lead's critique ("what is S066?") is read here as the current `/admin` page, which lists the seed students by id. Confirm with the lead that this is the screen meant.
- The clock advances day by day up to the run's horizon. Each day records: plan version and trigger, planned and done minutes, mastery, proven skills, reviews due, retention and signals.
- Runs are seeded, so the same scenario, seed and model give the same numbers. Only the LLM judge's text can differ, and it's scored separately.
- **Semester roll-over:** grep found no code that moves `current_semester` as the clock runs, so the year view stops at the semester end and says so until a roll-over is built (Part 5, D).

**Variables for any run:** programme and year, CGPA and backlogs, hours a week, sessions a week, pace factor, accuracy per area, forgetting rate, hint habit, guess habit, repeats of the same item, skip rate, exam date, goal(s), engine preset (`baseline` or `d017`), model, seed, horizon (7, 30 or 365 days).

### Scenario presets: the table that ties it together

The lead's five come first. Each one names the behaviour, what we expect, and how a grader checks it.

| Preset | Variables | Signal → trigger | Expect: day | Expect: week | Expect: year | Graders |
| --- | --- | --- | --- | --- | --- | --- |
| **Low CGPA** | CGPA 5.2, 2 backlogs, 10 h/week | grades → T4 if the goal is out of reach; CGPA-floor constraint | First sessions on a backlog course's prerequisites | Credit load within the cap; backlogs before electives | Backlogs cleared; goal reach shown honestly, with options A and B | `verify.py` passes; 0 plans over the cap; backlog planned within 4 weeks |
| **Not studying** | 0 sessions for days 8–20, then back | session gap → T9 | Nothing new piles up while away; strength bars fade | On return: a short restart session; reviews brought forward; no topic flood | Goal date moves, and it says why | No guilt wording (word list + LLM judge); restart ≤ 15 min; ≤ 1 re-plan per block |
| **Studies slowly** | pace × 2, accuracy normal | slow and right → T8 | Fluency practice appears | Week sized to real pace; hours not overrun | Same mastery as a fast twin; finishes later | Slow twin's mastery ≥ fast twin's − 0.05; planned ≤ available minutes |
| **Needs revision** | forgetting rate × 2 | review due → T11 | Review cards on ladder dates | Revision share rises within 10–25%; ≤ 8 reviews a week (D017's guard; I-502 #3 found reviews never exceeded 7.7% of a week, so the cap rarely binds) | Retention at term end + 45 days beats the same run with the ladder off | Review cap kept; retention gain > 0 |
| **Same question 50 times** | repeats = 50 on a proven item | `topic_revisited` → T1 archive | The picker doesn't re-serve recently seen items | "You've already got this"; topic archived (or asked, per the product lead) | No mastery inflation; time moves to new topics | Mastery gain from repeats 2–50 ≤ 0.05; archive fired; 0 extra re-plans |
| Hint and guess habits (proposed) | hints before trying; fast wrong answers | hints, rapid guesses | Guided mode; fast-wrong counted less | A kind check-in if it keeps happening | — | Weights as specified; no penalty wording |
| Overclaimer (proposed) | claims high, answers low | claims vs tests → T3 | Week one opens with checks | Claims don't change mastery | — | Mastery from claims alone = prior only |
| Strong and honest (proposed) | claims high, answers high | T1 fast-forward | Fewer questions; skips what's known | Never assigned mastered content (PS 2.3) | Reaches the goal sooner | 0 mastered items planned again |
| Exam in 10 days (proposed) | exam date | `exam_near` → T10 | Sprint week offered | Timed sets on that course | — | Sprint within 1 day of the event |
| Admin edit mid-run (proposed) | score edit on day 15 | T7 replay | — | Plan replays from the edit | Same as a fresh run with the edited data | Replay hash equals the fresh run |

### Evals the panel shows (adding to E1–E8)

| Eval | Measures | Source |
| --- | --- | --- |
| E9 false-Proven | share of proven cards the hidden truth says aren't known | PDF §8, stream 2 ask |
| E10 reached goal | share of simulated students reaching the goal level by the horizon | PDF §8 |
| E11 onboarding cost | questions asked and minutes at onboarding (v1 vs v2) | PDF §8 |
| E12 plan churn | plan changes per week, versions without a trigger (must be 0), topics added and removed in the same week (must be 0) | PDF §8, the meeting |
| E13 retention curve | recall against days since the last review, per scenario (the meeting's retention study) | PDF §8 |
| E14 scenario graders | pass rate of every preset's graders | this section |

### Open decisions (not decided here)

| Question | Who |
| --- | --- |
| The panel was asked for "by tonight", and it needs R0 first (the stack doesn't seed since the 4.1 sync). Does the panel go **ahead of** Part 3's retrieval and sources? Proposed tonight cut: P1 items 1, 2, 3, 5, 9 and the week view on the current `World`, with the five lead presets. Then the day and year views, the LLM judge and the model dropdown | tech-pm |
| Does the test panel ship in the submission? PS deliverable 1 asks for data control. Proposal: ship it with the LLM judge off unless there's a key, and Langfuse never shipped | product lead + tech lead |
| Our adapter emits T8, T9 and T11 until tech-2 builds them, or we wait and those presets stay red | tech-pm, with tech-2 |
| Show mastery levels, and their names | product lead |
| Archive a topic automatically, or ask first | product lead |
| 12-question onboarding guard vs v1's 8 and D017's 4 extra checks per card | tech lead |
| Judge model for LLM-as-judge (different from the model under test) | tech lead |

## Order and size

| Step | Needs | Size |
| --- | --- | --- |
| R0 repair (Part 3) | Docker | half a day |
| P1a panel, tonight cut | R0 | 1 day |
| Behaviour simulator (`evals/behave.py`) | — | 1 day |
| P0 behaviour capture | R0 | 1 day |
| P2 registry and adapters | P0 | 1 day |
| P3 trigger signals (T8, T9, T11 bridge if agreed) | P0 | half a day (our side) |
| P1b day and year views, LLM judge, model dropdown | P1a, P0 | 1.5 days |
| P5 onboarding v2 | R3 `prereqs()` | 2 days |
| P4 levels, strength bar, revision block | P2, tech-2's push | 1 day |
| E9–E14 | P1a | with each step |

## Tasks to file (on main, numbered at filing)

- **Stream 2 (tech-pm):** P1a test panel; P0 behaviour capture; P2 parameter registry and adapters; P3 trigger bridge (if agreed); behaviour simulator; P5 onboarding v2; E9–E14.
- **tech-2 (stream 5):** personal pace in the normaliser; shrinking ability step; repeat weight; T8–T11 in `triggers.py`; practice picker and target band (adaptive-difficulty 4.1–4.2); push the retention engine files; `event_store` fields for seconds, attempts, hints and dont_know; FIRe partial credit.
- **tech lead (stream 6):** runtime questions by level with a difficulty tag and a repeat check; hints for the support rung; how to grade written answers.
- **tech-1 (stream 4):** format and level tags on questions; worked examples per skill.
- **product lead:** levels shown and named; auto-archive or ask; whether the panel ships.

## Also from the review, proposed but not scheduled

These are listed so nothing is dropped silently. Each one needs a yes before it gets a step.
- **Outside work** (external courses, internships) as evidence and plan items, at a lower weight than a graded check (Meeting).
- **Shadow week:** for the first week, log what the plan would change without changing it, then check the changes were sensible (New, Duolingo's Birdbrain).
- **Topics nobody can prove:** list them as "can't be proven yet, no questions", and generate questions for them at runtime (Meeting; stream 6).
- **"Find my gaps"** on demand (up to 12 questions), and **pacing toward proof** (A21), moved here from Part 3.

## Check: Part 4 is done when

1. **Run all** in the panel finishes, and every lead preset has a grader result in the table.
2. A changed variable re-runs one student and shows a before/after diff.
3. The day, week and year views render for one scenario. The year view says if it's capped at one semester.
4. A replay of any run gives the same numbers (except the judge's text), and demo students are unchanged after a run.
5. E12 shows 0 versions without a trigger, and 0 topics added and removed in the same week.
6. E1 for onboarding v2 beats v1 with no more questions.
7. With no keys set, the panel works and makes no LLM or Langfuse calls (egress test green).
