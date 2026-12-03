# PRD v2 learner loop

This development eval runs the PostgreSQL-backed planner on named synthetic profiles. The replay takes learner state through a real proof attempt, goal switch, a 21-day study gap, and a 25% cut in available study time. It records plan versions, evidence counts, eligible quiz pools, holds, verifier results, and the first due review after the return replan. The two journeys use the same fixed inputs across candidate runs.

Use a disposable PostgreSQL instance and the same prototype dependencies and local graph support files as the metamorphic eval. Set `P1_TEST_DB_ADMIN` to a DSN with permission to create and drop databases on that instance. The learner replay and bank comparison create a seeded `funda_t_cxr_*` database, copy it for each run and drop those databases when they exit. Paired proof and second-prerequisite checks also copy their checkpoint, including the learner's exposure and clock records. These replays require PostgreSQL. The older opt-in loader tests still take a dedicated `P1_TEST_DB` starting with `funda_test_`.

```sh
python -m evals.learning_loop.run --coverage --out /tmp/funda-learning-loop.json
pytest -q evals/tests/test_learning_loop.py
```

## Shipped-bank baseline

- S026 (CSE, AI to Software) had 20 eligible questions for graph terminology. The replay stopped after seven answers because its next block offered none of them.
- C001 (Mechanical, Software to AI) had zero eligible questions for area moment of inertia. The replay stopped before submitting an answer.
- Both goal switches and reduced-hour replans produced valid plans within budget. The 21-day clock advance exposed two stale held-prerequisite entries in S026's saved plan. The first genuine replan refreshed them. Time passing wrote no mastery evidence.
- Neither baseline journey reached its target proof. Skipping their failures would overstate proof or review coverage. The perfect-answer development replay measures reachability, and the PRD's proofs surviving review per active student-week requires learner evidence.

## All loaded skills

The combined planner graph contains 3,856 skills across CSE, AI and Data Science, Mechanical, and Economics. An eligible quiz is a quiz resource with a figure-free, trusted, gradable key. This inventory precedes learner-specific filtering for exposure, time, and scheduling.

| Scope | Skills | Zero mapped quiz | Mapped, zero eligible | Fewer than 3 eligible |
| --- | ---: | ---: | ---: | ---: |
| All loaded skills | 3,856 | 2,568 | 608 | 3,339 |
| AI and Data Science | 1,512 | 734 | 231 | 1,081 |
| CSE | 1,583 | 813 | 221 | 1,145 |
| Economics | 1,503 | 965 | 253 | 1,293 |
| Mechanical | 1,431 | 877 | 278 | 1,221 |

Programme rows overlap on shared skills. Of the 4,563 eligible skill-question pairs, 2,388 use generated questions. Reaching a three-quiz pool for every loaded skill would require filling 9,802 missing skill-question pairs. A pair is a mapping, and one question may cover more than one skill. The three-item cutoff measures inventory depth.

The diagnostic queue covers every loaded skill below this cutoff, including shared skills. The proposed sort combines direct downstream exposure and the strongest downstream goal weight, then prefers smaller pools when priorities tie. It is a planning heuristic for selecting generation experiments. The bank release pipeline and its admission gates determine what ships.

## Goal weights, proof, and review

```sh
python -m evals.learning_loop.run --ranking --prerequisite-policy candidate --fresh-review \
  --out /tmp/funda-learning-loop-candidate.json
```

The ranking diagnostic sweeps the alternate goal's share from 0% to 100% at fixed total weight, learner state, and study hours. It separately runs the actual goal switch and probes elective slots and course rejection. Across both journeys, all 26 arms repeated identically with zero verifier violations. The Mechanical planner reported the same two pre-existing programme slot gaps across its arms.

- For S026, the Software goal's future-course fit rose from 5.2% to 33.3%. At sampled alternate shares from 25% through 99%, Software fit matched the 100% arm and AI fit was 8.9 percentage points higher. The weekly selection stayed fixed across the weight-only sweep. The native goal switch changed one weekly topic.
- For C001, the AI switch added one open elective and increased AI fit from 0% to 2.3%. With zero extra slots the course stayed eligible and left the semester plan. Rejecting the course removed it from both.
- With the candidate prerequisite picker, S026 proved graph terminology after nine distinct answers. Both policies had already cleared four routine holds at answer three. Proof survived the real goal switch. The return plan offered an ineligible quiz even though eligible unseen questions remained. Filtering the due review through the live bank version, trust, gradability, and prior exposures allowed S026 to submit a fresh review within the same 135-minute return budget and schedule the next review.
- The separate deterministic review-clock slice covers repeat reads at the due boundary, 1/3/7/14/30-day pass intervals, and proof demotion after a failed review. C001's area-moment proof remains blocked on the shipped bank.

## New question bank counterfactual

```sh
python -m evals.learning_loop.question_families --quick-only > /tmp/funda-stress-draft.jsonl
python -m evals.learning_loop.run --scenario normal-stress --factorial \
  --draft-bank /tmp/funda-stress-draft.jsonl --out /tmp/funda-stress-factorial.json
```

The Mechanical normal/shear stress replay compares two banks and two schedulers at the same learner checkpoint. Twelve original quick items across six reasoning forms were temporarily staged in a seeded disposable DB after shape, grading, and skill-tag checks. Their trust represents assumed admission. The stage is removed when the replay ends.

| Arm | Eligible quizzes | Answers to proof | Original holds cleared | Fresh review passed at day 21 |
| --- | ---: | ---: | ---: | --- |
| Shipped bank | 0 | 0 | 0 of 5 | No proof |
| Shipped bank, candidate scheduling | 0 | 0 | 0 of 5 | No proof |
| Draft bank | 12 | 9 | 5 of 5 | Yes |
| Draft bank, candidate scheduling | 12 | 9 | 5 of 5 | Yes |

The five holds cleared at the routine threshold before proof. None of the five dependent topics appeared in the week immediately after proof. Keep both metrics when comparing schedulers. The normal-stress result identifies a content bottleneck in this journey, and the shipped area-moment pilot separately showed a scheduling effect. Both results come from a perfect-answer reachability replay. Release still requires the QB-01/02 gates and reviewed seed pins. Reasoning-form holdouts and real learners' review outcomes test transfer and retention.

## Multi-programme generation wave

```sh
python -m evals.learning_loop.question_wave --out /tmp/funda-question-wave.json
```

This command generates the four pilot batches and measures what the combined planner graph constructs after assumed admission. It checks every draft against its actual skill mapping and excludes older bank releases from the baseline count.

| Skill | Graph | Reasoning forms | Shipped eligible quizzes | With drafts |
| --- | --- | ---: | ---: | ---: |
| Normal and shear stress | Mechanical | 6 | 0 | 12 |
| Partial derivatives | Shared | 3 | 2 | 14 |
| Process concept | Computer Science | 3 | 0 | 11 |
| Separable first-order ODEs | Shared | 3 | 0 | 11 |

All 48 draft questions became resources. The planner reserved one process item and one ODE item as worked exercises, leaving 46 proof-eligible additions. The number of empty pools falls from 3,176 to 3,173 in the staged inventory. The number below three eligible quizzes falls from 3,339 to 3,335. The wave verifies reachability through real graph edges and the loader. Weekly offers, proof, reviewed quality, and retention have separate checks.

## Full development cohort and advertised routes

```sh
python -m evals.learning_loop.cohort --replay-all --out /tmp/funda-cohort-stock.json
python -m evals.learning_loop.cohort --replay-all --fresh-review --out /tmp/funda-cohort-fresh.json
python -m evals.learning_loop.route_matrix --out /tmp/funda-route-matrix.json
```

The census planned all 132 visible development fixtures, including guidance and outside-goal cases.
It reads the visible `profiles/` and `named/` directories in v1 and cohort150.
The separate 31 synthetic `evals/students/records/` fixtures include nine AI & Data Science students
(R002, R005, R010, R013, R015, R018, R019, R025, R031). Their transcripts are checked by
`evals/students/check_records.py`. The transcript intake below covers that separate group.
All 132 first-week plans passed the verifier and respected their budget.
There were 101 profiles with holds and 93 with at least one zero-eligible prerequisite.
On weekly goals, 56 of 64 had an empty-pool hold.
The files are synthetic and skew towards CSE (55) and Mechanical (25), followed by Economics (10).
Seventeen of the 132 fixtures have the AI Engineer goal, and one has a Data Analytics goal
that maps to the runtime AI route. The nine AI & Data Science students above are in the transcript cohort.

Longitudinal replay covered all 62 weekly-goal fixtures with a first-week hold and an alternate weekly goal.
Two weekly fixtures had no held prerequisite. The other 68 fixtures were in guidance or outside modes.
The deterministic selector prefers held topics with at least two eligible offers when available, which
isolates picker behavior on a tractable topic. The inventory and population counts above measure the
empty pools this selector can bypass.

| 62 matching stock-proof journeys | Stock review picker | Fresh eligible review picker |
| --- | ---: | ---: |
| Reached proof before goal switch | 27 | 27 |
| Proof survived the first due review in the replay | 1 | 25 |
| Passed proof, return plan offered no fresh eligible quiz | 26 | 0 |
| Passed proof, due review absent from return plan | 0 | 2 |
| Saved plan stale immediately after the study gap | 11 | 11 |
| Over budget on the return replan | 0 | 0 |

The route audit exercised every combination advertised by onboarding (7 programmes × 9 goals).
There were 28 weekly routes, 14 outside-goal routes, and 21 guidance routes.
All 35 outside/guidance pairs had zero checkable academic subjects. Four weekly M.Tech routes also had zero
checkable academic subjects. These counts refer to the academic diagnostic surface. Founder and Designer
have separately mapped outside-goal targets.

The question priority queue counts distinct fixtures held behind each skill, then uses direct dependents
to break ties. The top gaps include programming paradigms (48 held, zero eligible), multivariable chain
rule (46, two), preorder traversal (34, one), partial derivatives (31, two), and normal/shear stress (22,
zero). These synthetic counts expose where the fixtures get stuck and inform what to generate and recover.

## Cohort-priority generation and the review bottleneck

```sh
python -m evals.learning_loop.question_wave --wave priority --out /tmp/funda-priority-wave.json
```

The next batch uses the measured cohort priorities, adds an Economics-specific pool, and addresses the
two exhausted review pools. Twelve drafts per skill passed shape, grading and graph staging.

| Skill | Shipped eligible | With drafts |
| --- | ---: | ---: |
| Programming paradigms overview | 0 | 11 |
| Multivariable chain rule | 2 | 14 |
| Preorder traversal | 1 | 13 |
| Stress–strain relation | 0 | 12 |
| RNN introduction | 0 | 11 |
| k-nearest neighbors | 0 | 11 |
| GLM components (Economics) | 0 | 11 |
| Memory hierarchy and locality | 3 | 15 |

Of 96 drafts, 92 were built as eligible quizzes and four as worked exercises.
Five targeted skills moved out of the zero-eligible group, and seven crossed the three-quiz inventory floor.
Programming paradigms is a finite bank of 12 authored scenarios.

The two cohort reviews still missing after the picker change had exhausted the memory-hierarchy pool.
With the memory-hierarchy drafts staged and the same fresh-review picker, both C006 and S026 retained proof
on their first due review within the same 135-minute return budget. This isolates a content gap after
proof, before review. These results use assumed admission and perfect answers. Release review and
reasoning-form holdouts remain necessary to establish item quality and transfer.

## Cross-branch fixture census and paired bank comparison

The census found **163 distinct visible learner fixture IDs** across 57 live Entire branches
and 39 additional local branches at the 2026-12-02 snapshot. It counted visible v1
`profiles/` and `named/` (63), the additional cohort150 profiles (69), and transcript
`records/` (31). It excluded duplicate copies of IDs, their companion events and labels,
and sample app-seed rows. The 228 distinct visible blobs include earlier revisions of the
same v1 learners. PRD v2 specifies 30 additional sealed holdouts, for 193 including that
split. No holdout input or label was used. The development cohorts are present on
`wbs/2.2-cohort-150` at `9286167f` and the learning-loop branch, while the
`wbs/2.1-synthetic-profiles` tip at `cc791a14` holds the 63 v1 profiles.

```sh
python -m evals.learning_loop.bank_comparison --wave first --wave priority \
  --replay-all --out /tmp/funda-bank-comparison.json
```

The comparison derives its learner, skill, and goal-switch cases from the shipped-bank
intake. It reruns the same cases in independent learner stores against the shipped release and
the release with draft rows temporarily staged. Both arms use the same candidate prerequisite and
fresh review selection. Without a replay flag it evaluates first-week intake only. The output
includes per-programme and goal receipts, errors, individual cases, and optional zero-based
`--shard INDEX COUNT` partitioning of the fixed replays.

At seed zero, staging the earlier 144 drafts reduced profiles with an empty prerequisite pool
from 93 to 76 out of 132. Held-topic–empty-pool pairs fell from 1,524 to 829, with zero intake
errors and zero budget overruns on both arms. A smaller inventory bottleneck can coexist with the
same number of first-week holds. The replay reports holds cleared, dependent topics actually
scheduled, proof and first due-review outcomes separately.

## Larger question wave and transcript intake

```sh
python -m evals.learning_loop.question_wave --wave scale --out /tmp/funda-scale-wave.json
python -m evals.learning_loop.bank_comparison --wave first --wave priority --wave scale \
  --reference-wave first --reference-wave priority --transcripts --replay-all \
  --out /tmp/funda-scale-comparison.json
python -m evals.learning_loop.transcripts --out /tmp/funda-transcript-intake.json
```

The expanded wave adds 494 staged drafts across 51 skills. PostgreSQL constructed 463
as proof-eligible quizzes and 31 as worked exercises. Each skill reached at least three
eligible quizzes. The new drafts had no exact normalized stem collisions with the active
release or with each other. Thirty-four variants whose differences were limited to labels
or context wording were excluded from the systems export. The scale wave alone reduced
globally empty prerequisite pools from 1,247 to 1,212 of 1,733. The QB-02 release checks,
source rights audit and transfer evaluation have separate bars.

[Source coverage for every scale-wave skill](fixtures/scale_sources.json) records the exact
curriculum path and available graph route IDs. Thirty-eight skills have a directly linked note
or past-paper item. The other 13 use supplemental references alongside the curriculum. The
stems use original scenarios. A full provenance review of the active bank and its source maps
is tracked with T041. The original 144-draft comparison arm retains three duplicate stems
for reproducibility.

| Same learner intake and replay cases | Shipped bank | 144 earlier drafts | 566 total drafts | 638 total drafts |
| --- | ---: | ---: | ---: | ---: |
| Profiles with a held skill behind an empty pool, of 132 | 93 | 76 | 23 | 12 |
| Held-topic–empty-pool pairs | 1,524 | 829 | 162 | 12 |
| Reached proof and passed the first due review, of 62 | 0 | 30 | 32 | 32 |
| Original holds cleared | 0 | 263 | 339 | 339 |
| Cleared topics scheduled in the immediate proof replan | 0 | 1 | 1 | 2 |

The two expanded runs used the same 62 learner, prerequisite and goal-switch cases and
fixed prerequisite and review policies. The full wave covers every one of the 60 skills in
the original shallow-pool queue. All 12 remaining empty-pool pairs in the synthetic cohort
involve MIPS branches and procedures. In the full run, 264 of the 339 cleared holds still
had another prerequisite, 73 were deferred, and two were scheduled. Sixty-eight
guidance/outside-mode cases plus two weekly profiles without a held prerequisite are
counted in intake. The 62 replays used perfect answers to measure reachability. They had
zero state loss on goal change and zero reported verifier violations.

### Following a cleared prerequisite into the plan

Six paired replays compared the ordinary weekly builder with moving a newly cleared topic
up its own course queue. Both arms scheduled one of 57 first-clearance observations.
Thirty-nine still had another gate, 12 had an unmet ancestor missing from the week, three
could only gain a slot by changing protected allocations, and two remained deferred.
All 59 tested queue moves passed the verifier and stayed within the same weekly cap.
The three allocation conflicts include displacing existing goal practice. The candidate
therefore produced zero additional scheduled topics under the protected allocation rules.
Run `evals/tests/test_learning_loop_continuation.py` against disposable PostgreSQL to
reproduce the comparison.

C structs accounted for 236 second-prerequisite holds across 24 learners in the full
comparison. Three high-impact cases used the same saved plan after proving programming
paradigms. The first-proof plan scheduled zero of 39 tracked dependents. The stock second
check scheduled 19, and the fresh-item selection scheduled 20. The active routine gate
opened after three answers in both arms. Stock hit an untrusted, ungradable item after
four answers and reached second proof in none of the three cases. Fresh-item selection
reached second proof in all three after nine answers each.

The saved plans stayed within the unchanged weekly caps with no verifier violations.
The replay estimates 61 answer minutes for both proofs with fresh-item selection. Each
replan uses the full weekly cap, so cumulative effort and competition from due reviews
remain untested. Run `evals/tests/test_learning_loop_prerequisite_sequence.py` against
disposable PostgreSQL to reproduce the paired cases.

### Transcript intake

The separate transcript lane loaded all 31 visible records with their actual registration,
including all nine AI & Data Science fixtures. The planner saved 23 verified weeks, seven for
AI & Data Science, and stopped on eight rule or offering conflicts. The shipped bank left all
23 saved plans with at least one empty prerequisite pool. With all 638 drafts staged, 15 of the
23 had such a hold. Registration conflicts and study budget results were identical. The fixture
summaries lack item IDs and answers, so this lane verifies intake and week plans. It never
turns transcript summaries into proof. The receipt preserves reported vs effective registration,
grade history and constraint fields. Known gaps include use of 0.5 for both a passing CD and an
undisclosed grade, and separate curriculum slot and credit semantics the prototype does not
represent.

### Residual first-week prerequisite pools

```sh
python -m evals.learning_loop.question_wave --wave residual --out /tmp/funda-residual-audit.json
python -m evals.learning_loop.bank_comparison --wave first --wave priority --wave scale --wave residual \
  --reference-wave first --reference-wave priority --reference-wave scale --transcripts --replay-all \
  --out /tmp/funda-residual-comparison.json
```

The residual wave adds 50 original drafts for MIPS branches and procedures, data
communication basics, rules of inference, structural induction and recursion, and
logical clocks. All five had empty eligible pools in the shipped release. The disposable
loader built 49 eligible quizzes and one worked exercise, with at least three reasoning
forms and nine eligible items per skill. The audit found no normalized duplicate stems,
active-bank collisions, or placeholders in the residual wave. The
[source manifest](fixtures/residual_sources.json) resolves the curriculum nodes and
supporting references. Seed values change item order and answer positions. Repeated seeds
within the same reasoning form are unsuitable as independent transfer evidence.

Across the 688 staged drafts and 68 targeted skills, the graph audit built 650 eligible
quizzes and 38 worked exercises. Globally, empty prerequisite pools fell from 1,247 to
1,199 of 1,733, and pools below three eligible quizzes fell from 1,350 to 1,283. All draft
IDs were accounted for. The three duplicate stems in the 144-draft pilot are retained for
historical replay and require correction before any release review.

| First-week or replay outcome | Shipped bank | 638 drafts | 688 drafts |
| --- | ---: | ---: | ---: |
| Cohort learners with an empty held pool, of 132 | 93 | 12 | 0 |
| Held-topic pairs with an empty pool | 1,524 | 12 | 0 |
| Saved transcript weeks with an empty held pool, of 23 | 23 | 15 | 0 |
| Proof followed by a passed first due review, of 62 | 0 | 32 | 32 |
| Cleared topics scheduled immediately | 0 | 2 | 2 |

The same 62 replay cases were selected in the 638- and 688-draft runs. The 50 residual
items closed the observed first-week inventory gaps in the two visible cohorts. Proof
and immediate scheduling matched across the two staged runs. There were zero replay
errors, verifier violations or losses of proof at goal switch. Eight transcript plans
still stopped at academic constraints. The study staged drafts in disposable PostgreSQL
under assumed admission.
