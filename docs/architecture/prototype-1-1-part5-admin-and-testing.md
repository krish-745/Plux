# Prototype 1.1, Part 5: the admin console, automated testing and the cohort view

> Part of `docs/architecture/prototype-1-1-plan.md`. Written 16 Nov by tech-pm. It builds on Part 4's P1 (the test panel and the scenario presets) and replaces nothing there: P1's asks, presets and graders stay, and this part says how the console looks, what it shows, and how the tests run on their own. Part 3's R steps and Part 4's P steps keep their numbers.

## What this part adds

1. **A cohort home screen.** Every programme against every goal, across all five graphs, with charts and a retention curve.
2. **A student page** that shows the whole journey: the onboarding answers as given, every answer, every plan version and its trigger, mastery over time, and sources.
3. **Fast-forward** in several custom ways, always on a sandbox copy.
4. **Automated testing with Langfuse:** suites that run on a schedule or on a push, with scores, runs compared side by side, and regressions flagged.
5. **A serious look for `/admin` only:** dense, quiet, built for reading numbers. The student-facing app keeps its own design.

## A. Every graph is in

tech-1's branch (4.1, synced here at 00ae118) holds five graphs in one database:

| Graph | Holds | Goals in `goals.json` | Students in the seed (60 synthetic + 3) |
| --- | --- | --- | --- |
| `common` | first year, IDE and HSS pool, shared by `cs` and `me` | — | — |
| `cs` | CSE with SDE and AI material | Software engineer, AI engineer | 23 CSE |
| `me` | Mechanical | **none yet** | 12 ME |
| `founder` | founder track | Founder | any programme |
| `design` | design track | Designer | any programme |

**Goals in the seed profiles** (`journey`, 60 synthetic students, some with more than one goal): product 22, SDE 13, AI 12, designer 10, none 30. No seed student has Founder, and **"product" has no graph at all**. The grid's columns come from these counts, not from the graphs alone.

Gaps that change the plan:
- **The engine's world loads only the CSE graph** (`prototype/api/engine.py:80`, `real_run.make_world()`). What an ME seed student actually gets is **not checked yet**: R0 checks it (plan, courses, `verify.py`). If ME students are planned on CSE courses, the console marks those cells "not valid" until C0 lands. C0 builds one world per programme (`cs` and `me`, each with `common`), plus goal-only graphs (`founder`, `design`) read through R1's `graphs_for`.
- **ME has no goals.** An ME student can still pick Founder or Designer, or no goal, which follows the programme only. Writing ME goals is tech-1's call. The console shows the empty cells rather than hiding them.
- 25 seed students are in programmes with no graph (EE, Chemical, Civil, Engineering Physics, Economics). They stay in the seed but are grouped as "no graph" and left out of the per-graph numbers.

### C0. One world per programme (open decision: it reaches into stream 5's `make_world`, and ME needs programme rules from tech-1; about 2 days, owner to agree)
- `World` holds a planner world per programme graph, chosen by the student's programme: `cs` → CSE world; `me` → ME world (graph from Postgres through R8's adapter, since there's no ME `graph.json` path in `make_world`).
- A goal from `founder` or `design` adds that graph's skills through R1 (two calls, merged).
- **Check:** an ME seed student gets an ME plan that passes `verify.py`, with 0 CSE-only courses. A CSE student with a Founder goal gets founder skills in the plan.

## B. The cohort home screen

The first thing the admin sees. It's built from saved runs, never computed on page load.

> **Proposed 17 Nov (Part 8, section E):** the console opens on a **"Who needs attention?" list**, and this grid becomes the second view. Every view is titled with the question it answers, carries one line of plain words written by code, shows how many students each number covers with a **Simulated** tag, and has one main button. Part 8 gives the eight views as questions, the plain labels for engine terms, and what replaces what. It adds no charts to the list below.

**The grid:** rows are programmes (`cs`, `me`, "no graph"), columns are goals (SDE, AI, Founder, Designer, no goal). Each cell shows:
- student count;
- median mastery on goal skills, and its change since the last run;
- **share on track**: E10's "reached goal" projected to the horizon. A student is off track when T4 (goal out of reach, under 20%) has fired and not cleared;
- false-Proven rate (E9);
- questions available per goal topic: the bank limit from I-502 #1. A cell where most topics have no question says **"blocked by question bank"**, so a low number isn't read as the student's fault;
- a small sparkline of mastery over the run.

Empty cells (ME × SDE, ME × AI, every "no graph" cell) show why they're empty.

> **Drift flagged 17 Nov, not resolved here:** D016 says Mechanical students reach the Software and AI goals from the CSE pool at plan time, so ME × SDE and ME × AI shouldn't be empty. 6 seed students are in those cells (4 SDE, 2 AI), and the PRD's lead student is one of that kind. See Part 8, point 7b.

**Charts below the grid** (each with a table view, for reading exact numbers):

| Chart | Shows | Built from |
| --- | --- | --- |
| **Retention curve** | Recall estimate against days since the last review, one line per programme or goal. Labelled "model's estimate". **One forgetting source for the whole console:** `kt_engine`'s own decay (`FORGET_RATE` 0.002 a day, `experiments/prototype_1/kt_engine.py:133`; the 0.90 floor there applies to evidence counts, not recall), evaluated at clock time, since `kt_engine` only applies it when an answer arrives. Part 4's strength bar uses the same number. The `d017` ladder (`kt_engine.py:92-100`, `next_review_day`) decides only *when* reviews come due. It is already live, so T11 and the strength bar don't wait on tech-2's unpushed `engine/review.py`. With the behaviour simulator, a second line shows simulated true recall | per-skill state + clock |
| Mastery over time | median and spread, by day, week or semester | run snapshots |
| Proven skills over time | stacked: proven, understands, tried, not started (levels from Part 4 P4) | run snapshots |
| Trigger mix | count of each trigger per week; versions with no trigger shown in red (must be 0) | `plan_changed` |
| Plan churn | topics added and removed per week, per student | `plan_changed` |
| Onboarding funnel | how many students finish each step, time per step, questions asked | `p1_onboarding` |
| Hours planned vs done | per programme, per week | session signals (Part 4 P0) |
| Struggling to thriving | students sorted by a plain score (on track, mastery gain, struggle fires), coloured by graders; click goes to the student | runs |
| Bank coverage | per graph and goal: topics with 0, 1, 2 or 3+ gradable questions | SQL over `kg_questions` (R0's count) |

**Filters on every chart:** programme, goal, scenario preset, engine preset, model, run. The time range is day, week, semester or year.

## C. The student page: the whole journey

Opened from any cell, chart or table row. Students are shown by a plain label (Part 4 P1 #9), with the id small and grey.

1. **Onboarding as given.** Every step's answer from `p1_onboarding` (`facts`, `check_state`, `reveal`, each with its source): programme, year, unticked courses, goals, sharpen answer, claims, each check question with its answer, and hours. A "you said" claim sits next to what the check found. This storage already exists, so it's a view. One addition: `p1_onboarding` keeps only `created_at` and `finished_at`, so each PATCH also writes a timestamp into `facts`, which gives time per step (needed by the funnel chart). Seed students have no onboarding record: their page shows the seed profile with source "seed". Reset clears onboarded students as before (A9).
2. **Timeline.** One row per event: answers (with seconds, attempts, hints and "Don't know" once P0 lands), sessions, skips, triggers, plan versions and admin edits. Zoom from a day to the whole year. Click a plan version to see its diff and the event behind it.
3. **Mastery map.** The goal's skills as a grid by level, with strength bars that fade. Click a skill for its evidence and sources (Part 3 R4).
4. **Plan now.** The week, the semester plan, and why each item is there.
5. **Parameters.** Part 4 P2's adaptive values: "default → now, because …".
6. **Compare.** Pin two runs or two students and see them side by side.
7. **What the student told us** (proposed 17 Nov). Their "Not this" taps on plan changes and their question flags, in the timeline next to the change or question they belong to (Part 8, S5 and S6). It is the only part of this page that isn't the engine talking about the student.

## D. Fast-forward, done several ways

Always on a **sandbox fork**: a copy of that student's log in a throwaway schema (Part 4 P1). The real student is never changed, and the fork can be saved as a scenario.

| Mode | What happens |
| --- | --- |
| Idle N days | The clock moves and nothing is answered. Shows fading, T9 and reviews coming due |
| N days with a behaviour preset | The behaviour simulator plays the preset (slow, not studying, revision, repeats, and so on) |
| Until an event | Run until a trigger fires, a topic is proven, an exam date arrives or the goal is reached, with a cap on days |
| Script | A list of steps: "day 3: fail 2 on recursion; day 10: skip 2 steps; day 20: admin edit" |
| To the semester end | Uses the semester calendar. The macro plan covers the current to the last semester (`experiments/prototype_1/macro.py:89`), but grep found no code that moves `current_semester` as the clock runs. Until a roll-over exists, this mode and the year view stop at the semester end and say so |
| Branch and compare | Fork at day N, run two variants (preset, model, a parameter), and show both on the same charts |

## E. Automated testing with Langfuse

> **Changed by Part 6 (section E):** the lab's Langfuse runs in events-only mode, so dataset runs and listed scores are off. The console's own run tables are the comparison view, and Langfuse holds traces, with outcomes on spans. The dataset table below is the target layout if the lab's mode changes (tech-3's call). Model calls go through the door (Part 6 L1), and every run reports cost and fallbacks.

**JSON in `evals/out/` stays the source of truth.** Langfuse is dev-only and never in the submitted compose. The console works with no Langfuse.

**Step 0 (before anything else):** confirm that Datasets, Runs and Scores render on the team's self-hosted Langfuse (4.80). The 15 Nov handoff saw some list endpoints return 404, and `python -m evals.onboarding --upload` hasn't been run yet. If those pages don't render, the console's own run tables are the view, and Langfuse holds traces only.

| Suite | Contents | Langfuse dataset | Scores per item |
| --- | --- | --- | --- |
| `onboarding` | E1–E3 (built) and onboarding v2 vs v1 | `onboarding-diagnostic` | RMSE, questions, minutes |
| `professor` | E4 smoke and E6 side questions | `professor-smoke`, `side-questions` | grounded, resolvable, judge score |
| `retrieval` | E5 | `retrieval` | recall@5, MRR, page hit |
| `sources` | E7 | `sources` | has sources, resolves, anonymity |
| `isolation` | E8 | — (pass/fail) | leaks |
| `loop` | E9–E13 over the cohort, per programme × goal | `loop-cohort` | false-Proven, reached goal, churn, retention |
| `scenarios` | E14, every preset | `scenarios` | each grader |

**How it runs on its own:**
- **Bring the harness over first (half a day).** The top-level `python -m evals` runner, `evals/sim` and `evals/kb_gold.py` exist here only as `.pyc` files. Their source is on stream 2's `wbs/2.2-harness`. Merge or cherry-pick them, as W5 planned.
- **Run time is real.** The cross-check's 63 students × 6 weeks took 47 minutes (0.2 to 1.6 s per event). R0 measures time per event under `d017`. Tiers: **quick**, 12 students (2 per programme × goal cell) × 30 days, a few minutes; **cohort**, 63 students × 1 semester; **year**, 12 students × 365 days, nightly only.
- One command, `python -m evals --all --upload`, behind the console's **Run all** button. **Run all is a background job:** the console shows progress and reads saved results, and closing the page doesn't stop it.
- **On push to `wbs/2.5-*`:** a git `pre-push` hook (local, opt-in through `scripts/`) runs the quick tier (`onboarding`, `sources`, `isolation`, `scenarios` at 30 days). There's no CI runner with a database yet. Nightly, while the dev machine is up: the full set with 365-day scenarios. A scheduled job needs a yes before it's set up, since it spends tokens when the LLM judge is on.
- Each run is named `<git sha>-<preset>-<model>-<date>` and records its params version (Part 4 rule 2).
- **Regression check:** each score is compared with the last green run on the same suite. A drop past its tolerance (per score, written in the suite) marks the run red in the console and in Langfuse. A run is never "better" on one seed alone; seeds are listed.
- **Graders:** deterministic first. An LLM judge only where text quality matters (Professor replies, explanations, the no-guilt rule). The judge runs through LiteLLM, uses a different model from the one under test, and is off with no key.
- **Model dropdown:** the same suite across two models, side by side, same seeds.
- **Live traces:** in a dev tracing session with demo or synthetic students, app requests link to the student's timeline (C2) by request id.
- **Privacy:** only synthetic and demo students are ever traced or uploaded to Langfuse. Real users' onboarding and journeys stay in Postgres and are never traced.

## F. How the console looks

Scoped to `/admin`, with its own layout. The student app's design is unchanged.

- **Tone:** quiet and dense, built for reading numbers. Neutral greys with one accent colour, and red, amber and green only for grader status. No illustrations or playful copy. Tabular numerals, left-aligned labels, right-aligned numbers.
- **Layout:** a left nav (Cohort, Students, Scenarios, Runs, Graphs data, Settings), a top bar with the run picker, time range, programme and goal filters, and the model and preset in force. Every number links to where it came from.
- **Tables first:** sortable, with sticky headers, row counts and CSV export. Charts always have a table view.
- Light and dark mode, and it still works at phone width (tables scroll inside their card).
- **Before building:** load the `design`, `ui-craft` and `dataviz` skills, and keep chart colours to the `dataviz` palette.

**Patterns to borrow** (first written from memory. Rows marked "17 Nov" were found by a web search on that date and read as search summaries; **the pages themselves weren't opened**, so open one before copying from it. The rest are still unchecked):

| Product | Pattern | Checked |
| --- | --- | --- |
| Langfuse, Braintrust | Experiment runs side by side with score diffs per item | Langfuse: datasets, experiments and annotation queues where a person scores replies, 17 Nov ([docs](https://langfuse.com/docs/evaluation/evaluation-methods/annotation-queues)). Braintrust not checked |
| Grafana | One time-range picker driving every panel; small-multiples | not checked |
| Amplitude, Mixpanel | Retention curves and cohort tables by start week | not checked |
| ALEKS teacher reports | Class mastery pie and per-student learning progress | 17 Nov: the pie shows class progress by topic area; the Time and Topic report opens on one week and drills down to a student's answers ([basics](https://www.mheducation.com/support/aleks-support-center/knowledge/aleks-reports-basics.html), [guide](https://www.mheducation.com/unitas/school/explore/sites/aleks/reports-time-and-topic-report.pdf)) |
| Khan Academy teacher dashboard | Skill-by-student mastery grid by level | 17 Nov, partly: mastery progress sits under a class Progress view, and the product has changed its reports, so read the current page before copying ([help](https://support.khanacademy.org/hc/en-us/articles/360031123551-How-can-I-monitor-Mastery-progress-)) |
| ASSISTments reports (added) | Hardest problems first; CSV export | 17 Nov, vendor page ([reports](https://www.assistments.org/data-reports)) |
| Linear, Vercel dashboards | Dense, quiet UI; keyboard navigation; one accent | not checked |
| PostHog | A per-user event timeline you can scrub | not checked |

Reviews of learner dashboards (Jivet et al., [LAK'18](https://dx.doi.org/10.1145/3170358.3170421); Bodily and Verbert, 2017) report weak grounding in learning theory and mixed reactions to peer comparison. Part 8, section E takes one design rule from that area, one button per view. The rule is our reading, not a quoted finding.

## What the T020 experiments mean for this console

The experiments are stream 2's cross-check (`evals/plans/t020-rescore-2026-11-14.md` on `wbs/2.2-harness`) and tier 1+2 (`experiments/t020/TIER12-results.md` on `wbs/5.2-t020-tier12`). The recommendations are in `ops/insights/I-502-tier12-recommendations.md`. That file is what "I-502 #" means below. `experiments/t020/T020-results.md` also carries the id I-502 in its front matter, but it's tech-2's full T020 write-up. Status in prototype 1.1:

| I-502 # | Recommendation | In prototype 1.1 now | The console shows |
| --- | --- | --- | --- |
| 1 | 3+ questions per goal topic | No. 56–60% of goal topics had none (tech-1). Re-count on the 4.1 graphs in R0 | the bank coverage chart, and "blocked by bank" in the graders |
| 2 | Keep V7 until the bank grows, not bar + Elo | **No.** The prototype runs `d017` (steady-K bar + Elo): `P1_PRESET` isn't set in any compose or env file, so `prototype/api/config.py:60`'s default applies. The PDF's "the live setting is still `baseline`" describes `experiments/prototype_1`'s own default, not the prototype. D019 (proposed, for tech-pm and the tech lead) recommends fast-K bar + Elo. Undecided | a preset switch, so V7, `d017` and fast-K can be compared on the same cohort |
| 3 | A failed review → back to Practising | Built by tech-2 in preset `i502` on `wbs/5.1-research`. Not on this branch | — |
| 4 | Harder or fresh review questions | Same: in `i502`, not here | — |
| 5 | Check offer near 0.6 | Not built anywhere | — |
| 6 | Measure the half-life and gate on real answers | Waits on a pilot | the retention curve labelled "model's estimate" |
| 7 | Wheel-spin per course | In `i502`, not here | trigger mix chart |
| 8 | Re-plan once per session | Yes: `d017` re-plans once per block | plan churn chart |
| 9 | e8 checker patch | With the tech lead | — |

The cross-check's end-to-end run is the reason for section A. 35 of 63 students got no plan because their goals had no map, and the T2 struggle trigger fired 1,923 times in 6 weeks. The console's first cohort run repeats that measurement on the 4.1 graphs.

## Order and size (after R0)

| Step | Needs | Size |
| --- | --- | --- |
| E0 Langfuse pages check | Tailscale up | 30 min |
| Bring the harness over | — | half a day |
| C0 one world per programme (if agreed) | R0, R8 adapter for ME | 2 days |
| Console shell, nav, run picker, tables (F) | P1a | 1 day |
| Cohort grid and charts (B) | C0, saved runs | 1.5 days |
| Student journey page (C) | P0 for full event detail; onboarding view needs nothing | 1 day |
| Fast-forward modes (D) | behaviour simulator (Part 4) | 1 day |
| Suites, regression check, push and nightly runs (E) | E0 | 1 day |

## The whole release in one order, with a proposed cut line

> **Superseded by Part 7** (`prototype-1-1-part7-full-retrieval.md`). The cut line below was this session's estimate. Retrieval, hybrid search, RAG and page citations are now core, and the rest is ordered "after core". Kept here for the history.

Parts 3 to 6 add up to about 23.5 working days for one person. The date in tech-2's doc is 6 Dec, about 14 working days away. This is a proposed order for tech-pm to decide. Nothing is cut until tech-pm (and the product lead, for features they asked for) says so.

| # | Step | Days | Running total |
| --- | --- | --- | --- |
| 1 | R0 repair, baseline, timing per event, what an ME student gets | 0.5 | 0.5 |
| 2 | Bring the harness over | 0.5 | 1 |
| 3 | P1a test panel, tonight cut (Part 4) | 1 | 2 |
| 3b | Model door and the Professor gold eval (Part 6 L1, L5) | 1 | 3 |
| 4 | R1–R5: sources from the database to the website, plus Part 6 L6–L8 (course facts, name-free lookup, past questions) | 4 | 7 |
| 5 | Console shell, cohort grid, student journey with onboarding view (B, C, F) | 2.5 | 9.5 |
| 6 | P0 behaviour capture and the behaviour simulator | 2 | 11.5 |
| 7 | Suites, regression check and Langfuse traces (E) | 1 | 12.5 |
| 8 | R8 planner from Postgres (and C0 if agreed) | 2 | 14.5 |
| — | **proposed cut line** (about 14.5 days, against about 14 left: half a day over, so tech-pm drops or moves something) | | |
| 9 | R7 size sweep, kind B and RAG side questions | 2 | 16.5 |
| 10 | P5 onboarding v2 | 2 | 18.5 |
| 11 | P2 parameter registry, P3 trigger bridges | 1.5 | 20 |
| 12 | Fast-forward modes beyond idle and preset (D), the year view | 1 | 21 |
| 13 | P4 levels, strength bar, revision block | 1 | 22 |
| 14 | Part 6 L2 context budgets, L3 typed memory, L4 thinking fold | 1.5 | 23.5 |

**Cost of the cut:** no RAG answers to side questions (A35), onboarding stays v1 (E1 still misses its 20% bar), and numbers don't adapt per student yet. The console shows those presets as red, which is honest about what's missing. **Saving:** with sources visible and a working console, the release lands within about half a day of the date, and tech-pm closes the gap. One alternative is to swap 9 for 8, if RAG matters more to the rubric than planning from Postgres.

## Open decisions

| Question | Who |
| --- | --- |
| C0: one world per programme (touches stream 5's `make_world`; ME programme rules from tech-1) | tech-2 + tech-1, asked by tech-pm |
| Where the cut line goes | tech-pm, and the product lead for anything they asked for |
| D019: which proof rule the prototype runs (V7, `d017` or fast-K). It's addressed to tech-pm | tech-pm + tech lead |
| Move prototype 1.1 to tech-2's `i502` preset (I-502 #3, #4, #7)? tech-2 is waiting on this | tech-pm |
| ME goals: write some, or leave ME on programme-only plans | tech-1 + product lead |
| A nightly scheduled run (it spends tokens when the judge is on) | tech-pm |
| Which of the "patterns to borrow" to follow | product lead |

## Check: Part 5 is done when

1. The cohort grid shows all five graphs' cells. ME students have ME plans that pass `verify.py`. Empty cells say why.
2. The retention curve, mastery over time, trigger mix and bank coverage render from a saved run, each with a table view.
3. A student page shows that student's onboarding answers exactly as stored, and a timeline from day 0 to the run's end.
4. Each fast-forward mode runs on a fork, and the real student is unchanged afterwards (hash check).
5. `python -m evals --all --upload` runs every suite, writes JSON, and (with Langfuse up) shows runs side by side with regressions marked. With no keys, it writes JSON only and makes no outbound calls.
