# PRD v2 delivery tracker recovery

The tracker review covers all 263 active requirement IDs in the four PRD v2 registers at `8aaff527`. The 264 IDs from `e4adeb07` are still present in the register, including R-124, which the product lead withdrew in `555b7928`. The sizing table in 05c repeats 33 IDs. The ticket revisions retain their existing owners and statuses. T062–T093 are the 32 reviewed additions. Six have `owner: null` and an explicit decision to unblock them. A mapped requirement remains open until its ticket's acceptance check runs on the named candidate.

## Integration order

1. T054 records the active backend, planner, reset contract and exact API, bank and seed revisions. The integration base is `38d630cd`, the bank reconcile is `e9a6d702`, and the unified-backend comparison is `247c83ca`. The tech lead and runtime owner select the shared candidate. The product lead selected `frontend/` and `/mvp` for the judged app in `1d15af5d`.
2. T056 and T059 start with Adobe case 1 using a single hours edit, persisted read-back and the independent verifier. Cases 2 and 3 require T033's sourced policy inputs. Cases 5 and 6 use twins from the same immutable baseline.
3. T055 checks egress, privacy, deterministic replay and held-out integrity on that same candidate. T064 consumes those outcomes and the independent T059 receipts.
4. Each owner reports the candidate and exact command, the observed pass or failure, the next dependency and any skip. Use the existing task and Entire trail for the stream. A shared branch tip or smoke pass has its own scope.

## Recovery results

| Check | What ran | Result |
| --- | --- | --- |
| Adobe case 1 | `prototype/api/tests/test_study_hours_edit.py` on `64a3e0be`, offline twice and against disposable PostgreSQL 16 with the provider off | 3 → 1.5 hours persisted, 179 → 90 planned minutes, only the weekly plan changed, nine old blocks deferred, verifier clear. The change card states both values. Adminer and per-card deferral cost remain open. |
| T057 and T069, Designer and Founder | `prototype/api/tests/test_goal_practice_serving.py` on isolated merge `6b974b8c` | 432 and 369 eligible questions respectively. Neither natural nor switched goal plans served an eligible item for those goals. The planner puts external goal targets in outside study. OUT-03 records completion and T069 needs the graded OUT-04 return check. |
| R-368 and R-363, mock forms | `scripts/check_deep_goal_mocks.py` on `501b1e40` | Baseline GATE has 13 G1 failures in 195 items, 11 involving answer keys, and omits Compiler Design. The separate original-only draft builds three disjoint 65-question, 100-mark forms using nine new dual-checked items. Student-session scoring remains open. Quant's three forms still have an empty market-making section. |
| T041 and R-378, learning sources | `python3 docs/sources/deep-goals/check_map.py` on `4e33f958` | Documented learning-source gaps fell from 17 to 13. Three mappings reuse licensed material in `d7f472e0`. One new GDS learning note has a pinned source record and licence. |
| R-347 and R-350, archive intake | `python3 scripts/archive-intake.py /path/to/data.zip` on `4e33f958` | 8,687 payload PDFs, 8,687 PDF metadata sidecars and 7,951 distinct payload size-and-CRC pairs. Of 96 sampled PDFs, 15 had sparse or absent text in the first four pages and 15 matched existing catalog SHA-256 entries. The automated sample leaves human labelling and claim-level citations open. |

The bank v33 counts, measured as goal units with at least three machine-checked items, are Software 47/253, AI 69/316, GATE 330/738, Quant 151/240, Designer 52/83, and Founder 44/72. Deep readiness also requires the goal's course links, graded proof and a running goal-level mock. These results use the release denominator at `e9a6d702`.

The local replay candidate `7c107b2a` combines the integration base, the bank reconciliation and the Adobe case 1 fix. Nine focused tests passed on PostgreSQL 16.16 with pgvector 0.8.7: study hours, stored hints and figure handling, Ground, and the stubbed-provider API egress check. The egress fixture now explicitly exercises the provider fallback with no stored hint. The check covers the prototype API and does not cover browser, worker or voice traffic.

The repository overlap check failed on the existing origin refs, including cross-stream merges and divergent files. Local ticket IDs are unique and the registry mapping resolves at `e4adeb07`. The temporary PostgreSQL replay exercises the API and seed path. The Compose release gate and shared backend selection are still open.

## Learner runtime follow-up

The combined prototype candidate `7bb35d8f` was replayed against disposable PostgreSQL 16.16 with the model provider stubbed or off. The focused group passed 44 tests and nine subtests. A separate run with the full default cohort verified that every seed profile has a step, outside activity, or an explicit coverage state. Reset clears both new attempt stores. The existing retrieval alias-ranking and past-paper citation tests also failed on the untouched `7c107b2a` baseline.

- R-363. `GET /api/students/{sid}/mock/quant` lists forms. `POST /api/students/{sid}/mock/quant/{form_id}` starts or resumes the test. Submit answers and quotes at `/action`. The replay ran 80 timed arithmetic questions, 15 probability and expected-value questions, 10 sequences and 60 market-making turns. All three forms have checkable objective keys, including 19 exact fraction keys. Attempt retries and changed bank fingerprints are checked. The current mock status script reports all three Quant forms passing their format check.
- R-152 and T069. `POST /api/students/{sid}/outside/{skill}/check` issues a trusted and gradable question for a current offered Designer or Founder step. Submit at `/check/answer` with its opaque attempt ID. A correct answer persists the step's checked status. Misses, stale questions and unoffered steps were exercised. Goal mastery remains governed by the engine's proof policy.
- R-378. `bfd456a7` adds three attributed CC BY 4.0 learning notes covering design-tool practice, acquisition channels and pitching. The source-map check passes with ten remaining documented learning-source gaps.
- Product integration. `/mvp` currently has no production API binding for these flows. T054 still needs a shared backend and learner-identity contract. Compose configuration validates locally. An image build and full Compose run require the Docker daemon.

## Interrupted comparison and recovery

| Candidate | Observed in the disposable PostgreSQL replay |
| --- | --- |
| Unified backend `247c83ca` | Health, Today, onboarding finish and study-hours editing were available. S026 went from 3 to 1.5 hours and 179 to 90 planned minutes. Reset restored 179 minutes. The sampled Quant, return-check, engine2 levels and lever routes were absent. |
| Joined backend `a2de30c7` | All sampled routes were mounted. S026 went from 3 to 1.5 hours and 179 to 89 planned minutes. Reset restored 179 minutes. Prototype v1 remains the planner and engine2 remains in shadow. |
| Recovered runtime `956a6c61` | 133 tests and nine subtests passed on disposable PostgreSQL 16.16 with seven seed profiles. The suite covered the GATE draft, Quant, retrieval, sources, bank, return checks, reset, Adobe case 1, engine2, planner levers and provider-stubbed API egress. The lever fixture now uses S014, a learner registered for the dependent course. |
| Citation follow-up `dbbbe257` | 138 tests and nine subtests passed on disposable PostgreSQL 16.16. A fresh seed passed 45 focused retrieval, source and note checks. |
| Prerequisite check follow-up `9f9d64fe` | 141 tests and nine subtests passed on disposable PostgreSQL 16.16. The focused suite passed 19 checks. Another 18 fixture tests skipped because they require a separate `experiments/kg/pull.sh` checkout. |
| First-plan and solver outcomes `3b14a825` | 142 tests and nine subtests passed on disposable PostgreSQL 16.16 in the standard API checkout. The separately provisioned file-backed suite passed all 49 tests, including the 18 earlier skips. |
| Trusted assessment proof `479802db` | 145 tests and nine subtests passed on disposable PostgreSQL 16.16. The separate engine checks passed 42 tests with one skip, and the S026 metamorphic CLI replay passed with graded bank questions. |

- GATE R-368, `f9079f0b`. All three 65-question, 100-mark original-only forms ran through the opt-in API. The test exercises a 180-minute server deadline, exact negative marking, persisted responses, concurrent submit, and invalidation if a form changes. The generator excludes four TCP variants whose keys assume a segment count their prompts omit. The drafts stay outside the release bank and require `GATE_DRAFT_FORMS_DIR` for local replay.
- Retrieval, `f4bbc604`. Exact aliases outrank incidental word matches, and past-paper retrieval filters eligible sources before ranking. The seeded regression checks resolve `A star algorithm` to `a_star_search` and retain the document citation for the 2025 MSE recurrence question. In a combined test run, point `DATABASE_URL` and `P1_TEST_DB` at the same disposable database from startup so direct queries use the same records as the API fixture.
- Product and release. The current Compose web service still builds `prototype/web`. `docker compose config --quiet` passed for the recovered runtime. An image build, digest and size accounting, and a judged `/mvp` startup remain open because the Docker daemon is unavailable and the frontend tree has yet to be integrated. Neither backend comparison declared an OpenAPI security scheme. T054 and T062 need a server-bound learner identity and an approved student/admin boundary before a live binding is accepted.
- Academic rules. The private archive contains three identical copies of one ordinance PDF. The T033 extractor on `cee91fb6` produced 36 candidates from the deduplicated snapshot. It tagged six as credit-limit, one as prerequisite and 29 as other. The archive filename did not resolve to a programme. The quotes, page numbers and snapshot hash are in the private extraction. The checked-in prototype rule table still lacks verified clause coverage, and the credits lever returns the T033 dependency.
- Learning sources. `1fe65cb` records 20 authored bank notes for estimation, market making, agent experience and GATE aptitude. The three new card mappings reduce documented learning-source gaps from ten to seven. Runtime `dbbbe257` returned all 20 notes with matching text, document hashes and a recorded “Project learning note” citation from both an upgraded database and a fresh seed.
- R-378, World Bank terms. Source intake `7eed9fa8` records the WDI catalog's CC BY 4.0 listing and the World Bank's additional terms. All ten indicator IDs in the six estimation notes resolve to WDI in the official API. The source-map check passes. Upstream provider permissions and the proposed data.gov.in collection remain open. [WDI catalog](https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators) [Publisher terms](https://datacatalog.worldbank.org/public-licenses#cc)
- Adobe cases 5 and 6, focused score correction. Runtime `099f4dc9` replayed the same persisted, machine-checked assessment at scores of 10 and 95. Each correction was replayed twice. Both plans passed the programme-scoped verifier. The low score kept the current plan. The higher score changed the week and added one passed item, below the proof threshold. The joined PostgreSQL replay passed 140 tests and nine subtests. Evidence for guided prerequisite support, proof from several trusted items and the resulting dependent-card move remains open.
- Adobe cases 5 and 6, prerequisite check. Before `9f9d64fe`, S026's `memory_hierarchy` check repeated a passed quiz while a third trusted, gradable quiz was available. The new API replay records that third distinct pass and verifies the persisted plan against the learner's programme. The replay stays below the proof threshold. The existing metamorphic checker feeds assumed passes directly to the simulator and still needs a trusted, graded API fixture for case 6.
- R-025 and R-026, live proof. Candidate `479802db` enables the D019 option specified in PRD §4e. It uses fast-K Elo at the 0.85 bar and requires two distinct, strong trusted questions with unseen evidence. The server persists the question identity, recorded trust and exposure result with the evidence. Same-week repeats, revealed answers and proposed items do not update proof. Legacy events without proof metadata are replayed as practice and retain their stored scores. The candidate reports its preset and proof rule in the admin status API. A correction test confirms that later promoting a proposed item and changing its score does not make it retroactively eligible. The multi-cohort false-Proven gate, release-level bank switch and selected build approval remain open.
- Historical proof experiment. The e12 fast-K experiment on `wbs/5.2-t020-tier12` passed four harness tests. Its one-week S026 replay on graph `1d32a5d` and harness `af107e41` processed 42 events with zero invalid plans and zero proofs in either Elo arm. The eight-week rerun was stopped before it returned results.
- Adobe cases 5 and 6, matched threshold replay. `479802db` uses nine graded checks across three simulated weeks. The 10 correction schedules guided `memory_hierarchy`. The 95 correction proves it and schedules dependent `cache_basics`. Both start from an identical persisted score of 50 and pass the independent verifier. The metamorphic checker now grades quizzes in the issued week, and its S026 replay passes. T064 still owns the judged presentation.
- Adobe case 4, offering data. The CSE, AI and Data Science, and Mechanical programme files each cover eight curriculum semesters. The 95 direct course descriptors inspected contain curriculum semester numbers and lack explicit offering or source fields. The loaded `kg_courses` row exposes the curriculum semester and the prototype derives odd/even availability from it. Case 4 still needs independently cited offerings and a replay of an offering change on the selected backend.
- Adobe case 7, goal change. On `6dae39d3`, AI engineer → Software engineer → AI engineer saved two valid plan versions and named both edits in the change cards. The round trip preserved the transcript, evidence, skill states and clock, and restored the original plan. The same replay gave the same result twice. Seventeen focused API and metamorphic checks passed on disposable PostgreSQL. Higher-studies dates and runway remain open.
- Adobe case 8, first plan and infeasible requests. `3b14a825` builds a valid plan after an empty-plan goal selection. A conflicting synthetic credit cap returns a typed `409`, while a forced solver timeout returns a `503`. A blocked course-move request names its current valid placement as the nearest option. These fixtures exercise planner behavior and leave the sourced credits and CGPA rules to T033.
- Planner and API fixture isolation. All 49 file-backed planner tests passed in a separate run. Adding their optional `experiments/kg/base` snapshot to the API checkout brings external targets into the fit-band denominator. The S028 test then reported 0.112 against its 1.000 expectation. The snapshot can enter the API image through the `experiments/kg` copy. Verify and pin the release graph inputs under T054 and T062.

- T059 Adobe backend runner, runtime `105f16cb`. `python -m evals.adobe --json` twice against disposable PostgreSQL 16.16 returned byte-identical [results](2026-12-01-adobe-backend-results.json). Cases 5–8 pass for the covered backend paths. Cases 1–4 report blocked with the exact missing coverage or source. The credits lever emits `503 missing_source` with the same structured response fields as planner conflicts and timeouts. The held-out cohort, higher-studies dates and runway, and T064 presentation remain open.

- Adobe regression follow-up. The runtime passed 35 study-hours, assessment, goal, lever, egress and metamorphic tests on disposable PostgreSQL 16.16. The first run omitted the civil-services fixture expected by the existing goal-coverage test. The rerun included S003 and disabled shadow processing, which the Adobe runner also disables.
- R-027 and D019 bank readiness. Runtime `2904cc38` adds the read-only `python -m evals.bank_readiness` report for the loaded bank. Two reports matched byte for byte. Temporarily demoting a question inside a rolled-back transaction reduced the readiness count and rollback restored it. All five sampled programme and goal routes fall below 60% for three trusted, gradable quick quizzes per unit. [T047 records the counts](../tasks/T047-build-item-families.md#loaded-bank-readiness-2026-12-01).
- T055 development cohort. `python -B evals/students/check_cohort150.py` passed for 132 development profiles, 69 from cohort150 and 63 from the frozen set. The R-025 outcome still needs the current runtime’s e12-equivalent replay and false-Proven rate at the time of proof over the required seeds and cohorts.

- Adobe case 1 follow-up, runtime `2dd50704`. The hours change card records nine deferred topics and the 94 minutes they previously occupied. The two study-hours checks, all seven executable Adobe checks and 67 legacy planner tests passed in their respective test processes. The weekly plan still needs a sourced mandatory and exam-work fixture and independent shortfall verification. [T059](../tasks/T059-adobe-cases-eight-case-suite-and-split-screen.md#deferred-study-cost-2026-12-02)
- Integration and academic source decisions are recorded for the tech lead, tech-3 and tech-1. T054 records the candidate entry point, observed route surface, state stores, known identity gap and the evidence needed for Adobe cases 2–4. Runtime endorsement and the active academic source assignment await the leads. [T054](../tasks/T054-contracts-freeze-and-daily-integration.md#candidate-decision-for-the-tech-lead-and-runtime-owner)

- R-025 and R-170 proof accuracy. The 792 development replays against `2904cc38` returned **fail**. Live D019 recorded 126/233 (54.1%) false proofs on sim-1 and 17/53 (32.1%) on sim1b. The same answers yielded 137/222 (61.7%) and 63/84 (75.0%) in the Engine 2 shadow. The held-out set remains sealed. [Per-seed results and provenance](2026-12-02-false-proven-development.json)

## Reconciled bank v37, 2026-12-02

Candidate `e3ba1c69` on Entire branch `codex/prd-v2-data-reconcile` combines verified runtime `1fb97d76`, archive audit `787b61a4` and priority bank `6d6de0a8`. The backend candidate has no frontend file changes relative to the verified runtime. The bank manifest and packaged hash agree at `7ae3ae3c77df5801c5b94e829decc159bd2a5188584a04eab33482439b249425`. The verified runtime remains the separate baseline pending shared-build selection.

- **T034 and T047, bank and notes.** `python -m evals data_quality --out-dir <scratch>` reports 6,733 of 11,129 questions machine-checked, including 278 of 3,268 past-paper questions. All 4,978 notes have text and a source document. Notes reach 30/129 CSE courses and 30/126 AI & DS courses. Six Economics shared stems still have empty text. Past-paper queues contain 43 items with unverified stored keys, 418 with key-only structural failures and 688 missing context. The data quality gate remains incomplete.
- **Seed and upgrades.** PostgreSQL 16.16 loaded v37 on an empty database. The bank seed tests exercised v34 → priority v35 → v36 → v37, the separate PYQ-only v35 receipt, an unknown v35 SHA and repeat startup. A database freshly built from the actual `787b61a4` checkout also upgraded to all 11,129 questions stamped v37. It retained the historical v35 SHA and an edited answer and solution, normalized an unchanged historical key and added 299 checked priority questions plus 20 project notes. The merge retains the KG export guard against blank data or loss of existing content.
- **T069, Mechanical → Software.** `pytest prototype/api/tests/test_outside_check.py` verified 61/61 Admin Coverage priority skills with at least three eligible questions, including 47 with an outside path. An offered outside check graded and persisted its result. The learner's mastery evidence log stayed unchanged. This coverage includes supported formats and outside steps.
- **R-027, programme planner quick quizzes.** Two `python -m evals.bank_readiness` reports matched byte for byte. The 60% bar remains open for all five high-weight cohorts. This query counts only trusted, gradable MCQ, MSQ and short quizzes available in each programme's planner graph.

| Programme and goal | All planner targets with three quick quizzes | Targets with weight ≥0.7 |
| --- | ---: | ---: |
| CSE → Software | 13/21 (61.9%) | 7/14 (50.0%) |
| AI & DS → Software | 12/20 (60.0%) | 6/13 (46.2%) |
| Mechanical → Software | 16/28 (57.1%) | 16/28 (57.1%) |
| CSE → AI | 21/44 (47.7%) | 11/22 (50.0%) |
| AI & DS → AI | 23/50 (46.0%) | 12/26 (46.2%) |

- **T059, Adobe backend.** `python -m evals.adobe --json` ran seven executable checks and reported cases 5–8 passing. The weak correction put guided `memory_hierarchy` at position 1 and `cache_basics` at position 5. The strong correction proved the prerequisite and moved `cache_basics` to position 1 from the same starting snapshot. Cases 1–4 remain blocked on mandatory or exam load and shortfall, sourced credit and elective-slot rules, an applicable threshold rule, and cited offerings plus a persisted edit replay.
- **Focused regression.** 88 PostgreSQL tests passed across outside checks, bank and notes, retrieval and source APIs, assessment replay, Engine 2 routes, goals, hours and levers, and metamorphic checks. The provider was off or stubbed. 35 offline checks passed across data quality, source coverage, release identity, key gates, human review tooling and priority generators.
- **T035 and T057, human evidence.** `python -m kg.audit.bank_sample` drew 1,113 questions, including 663 trusted, and the scorer returned incomplete with no human verdicts. The 150-edge review also has zero labels. The two independently solved archive questions await source-use confirmation. The original 1,471 transcript chunks still require their text and a release-use record. The archived payloads and reviewer packet stay outside the integration branch.

### Targeted development first-proof replay

Ran `python -m evals.proof_quality --students C008 N01 S026 T18 --seeds 0 --weeks 8` as four isolated database jobs. This is a matched recheck of four development profiles with false proofs on the previous bank. It covers eight replays across both simulators. The held-out split remains sealed.

| First proofs | Previous bank, false / total | Reconciled bank v37, false / total |
| --- | ---: | ---: |
| Live D019, sim-1 | 9/16 | 8/13 |
| Live D019, sim1b | 3/6 | 2/4 |
| Engine 2 shadow, sim-1 | 8/14 | 9/15 |
| Engine 2 shadow, sim1b | 3/7 | 4/7 |

The comparison leaves the development accuracy gate open. The prior 792-replay result failed. All eight new replays recorded zero rejected replans. A repeat of S026 sim1b passed verification immediately before the final clock advance. Seven days of decay lowered `binary_tree_representation` from 0.873 to 0.821, closing its routine gate. The evaluator then compared the stored plan against that later state and reported four holds missing the new prerequisite. Clock-only advance leaves the stored plan in place.

## Practice across other routes, 2026-12-02

Entire candidate `da17aaff` on `codex/prd-v2-cross-programme-practice` adds the Mechanical → AI return-check path described by SCO-12. The learner kept their Mechanical programme and registration, received an offered check from the CS bank, and saw the graded result in Today. The mastery evidence log stayed unchanged. Offered steps with no usable question no longer advertise a return check. Founder and Designer still grade their own offered checks. GATE and Quant use their timed mock routes.

`python -m evals.bank_readiness` now includes the Mechanical programme-only AI graph and a separate count of active-bank return-check supply for outside targets that have learning resources. The Mechanical-only AI graph has zero mapped AI planner targets. The learner's AI route uses the CS goal graph for outside checks. At `da17aaff`, the live planner loaded the CSE and Mechanical curricula and used the CSE fallback for AI & DS. The programme matrix candidate below changes the live curriculum selection.

| Outside goal | With three eligible questions at weight ≥0.7 | With any eligible question, all weights |
| --- | ---: | ---: |
| Software | 47/47 | 60/194 |
| AI | 31/31 | 55/212 |
| Designer | 42/66 | 50/75 |
| Founder | 26/47 | 34/57 |

An individual learner's offered steps depend on their plan and prior attempts. The v37 programme quiz counts above remain separate from return checks. Eligible outside checks do not satisfy Studio proof or a goal mock by themselves. The two readiness runs matched byte for byte. Retiring all items on one priority AI skill removed that skill's supply and rollback restored it. The focused 38-test coverage and retrieval suite and the separate 32-test learner, mock, and assessment suite passed on disposable PostgreSQL.

## Programme and goal matrix

The Entire branch `codex/prd-v2-programme-goal-matrix` carries backend candidate `d8a92a00`. The final commit passed 52 focused PostgreSQL and offline checks. Its predecessor `2170422f` passed 102 regression checks. Six programme profiles each ran all nine selectable goals through onboarding, goal switching, semester and Today views, and the independent planner verifier. The matrix covers CSE, AI & DS, Mechanical, Economics, Chemical under the shared B.Tech scope, and goal-only M.Tech.

- The planner uses AI & DS and Economics course membership. Economics includes its core and general elective slots. Its specialisation groups span terms, and one course belongs to two groups. The current solver leaves those group requirements pending verified rules. The Chemical route uses the shared first year and open-elective catalogue. The M.Tech route uses goal resources.
- Onboarding can start directly on Designer, Founder, GATE CS, or Quant. Designer and Founder use outside steps. GATE and Quant have goal maps. Quant exposes its three timed forms. The GATE draft is reported as available only when the existing loader accepts the opt-in artifacts. Higher studies, civil services, and finance provide attributed guidance links and a stated weekly-plan gap.
- Open onboarding drafts re-evaluate saved goal availability when resumed. Programme changes invalidate claims outside the new curriculum. Legacy out-of-programme claims are excluded from new profiles and their reveal. The Economics fit estimate carries the specialisation caveat from the semester plan.
- A restart crossing from `da17aaff` retained an existing Economics learner's current registration and profile plus another learner's complete recorded assessment history. A fresh PostgreSQL bootstrap of the default cohort verified all 63 profiles and confirmed a plan or a stated coverage gap for each learner.
- Two `python -m evals.bank_readiness` reports matched byte for byte. The report has 32 rows for four programme catalogues and four goal maps, including high-weight cuts. Four of 16 routes reach the 60% quick-quiz target across all skills, and two of 16 reach it across high-weight skills. The report also has 12 outside-bank supply rows. The resource-backed priority skills with at least three eligible return checks are Software 47/47, AI 31/31, Designer 42/66, Founder 26/47, GATE CS 33/49, and Quant 14/15.
- The development replay now verifies a plan against the belief state used when it was issued. It retains the issued snapshot through unchanged and rejected replans and clock advances. It still counts rejected replans. On the final candidate, a targeted eight-week replay for S026 at seed 0 had zero rejected replans and no final verifier findings on either simulator. Live D019 recorded one false proof out of one on sim-1. Sim1b recorded zero live proofs. Both shadow runs recorded zero proofs. The full matrix-candidate accuracy replay, held-out evaluation, and human accuracy review remain open.

A dry-run merge against Entire main at `82b8062b` found conflicts in ten `ops/tasks/` documents. Main’s changes since the merge base were confined to `ops/`.

## Requirement map

| Closing ticket | Primary PRD v2 IDs |
| --- | --- |
| [T003](../tasks/T003-anonymity-history.md) | R-377 |
| [T008](../tasks/T008-one-llm-gateway.md) | R-046, R-176, R-177, R-269, R-270, R-271, R-375 |
| [T012](../tasks/T012-gold-sets-to-evals.md) | R-238 |
| [T018](../tasks/T018-gold-sets-as-langfuse-runs.md) | R-174 |
| [T033](../tasks/T033-minors-rules-online-credit.md) | R-349, R-350 |
| [T034](../tasks/T034-kg-kb-endterm.md) | R-201, R-230, R-234, R-354, R-363, R-365, R-366, R-367, R-368, R-369 |
| [T035](../tasks/T035-data-quality-human-audit.md) | R-348 |
| [T036](../tasks/T036-quantitative-survey.md) | R-353 |
| [T037](../tasks/T037-profiles-multi-semester.md) | R-344, R-345, R-347 |
| [T038](../tasks/T038-interest-vs-evidence-engine.md) | R-340, R-341, R-342, R-343 |
| [T039](../tasks/T039-studio.md) | R-355, R-357, R-358, R-359, R-360, R-361, R-362, R-364 |
| [T040](../tasks/T040-deep-goal-content.md) | R-370 |
| [T041](../tasks/T041-deep-goal-source-map-collection.md) | R-378 |
| [T042](../tasks/T042-plan-by-semester-and-changes.md) | R-346 |
| [T043](../tasks/T043-plan-follows-transcript-grades-cgpa.md) | R-142 |
| [T045](../tasks/T045-levels-are-tested-not-guessed.md) | R-024 |
| [T046](../tasks/T046-review-timing-fsrs-vs-irt-vs-fastk-vs-ladder.md) | R-170, R-213, R-251 |
| [T047](../tasks/T047-build-item-families.md) | R-132, R-240, R-264, R-265 |
| [T048](../tasks/T048-premade-hints-for-premade-questions.md) | R-034 |
| [T050](../tasks/T050-plux-v2-agent-skeleton-and-guardrails.md) | R-010, R-012, R-040, R-041, R-042, R-121, R-126, R-193, R-236, R-237, R-256, R-257, R-258, R-259 |
| [T051](../tasks/T051-ground-and-retrieval-api-for-the-agent.md) | R-135, R-235, R-260, R-261, R-262, R-277, R-351 |
| [T052](../tasks/T052-wire-the-engine-in-shadow.md) | R-023, R-025, R-030, R-031, R-130, R-136, R-233, R-246, R-247, R-248, R-249, R-250, R-252, R-254 |
| [T053](../tasks/T053-speech-in-and-out.md) | R-100, R-101, R-102, R-103, R-104, R-105 |
| [T055](../tasks/T055-eval-lab-admin-and-blocking-evals.md) | R-002, R-006, R-008, R-036, R-050, R-051, R-052, R-272, R-275, R-373 |
| [T056](../tasks/T056-adobe-cases-planner-and-engine-behaviour.md) | R-007, R-013 |
| [T057](../tasks/T057-adobe-cases-data-behind-the-plan.md) | R-026, R-027, R-039, R-047, R-131, R-133, R-134, R-242, R-266, R-267, R-278 |
| [T058](../tasks/T058-adobe-cases-explanations-and-infeasible-reply.md) | R-011 |
| [T062](../tasks/T062-boot-reset-and-measure-the-actual-image-set.md) | R-001, R-003, R-004, R-005, R-352, R-374, R-376 |
| [T064](../tasks/T064-product-owned-presets-weak-strong-split-and-eval-lab.md) | R-053 |
| [T065](../tasks/T065-student-surfaces-read-the-same-decisions.md) | R-014, R-187, R-188, R-189, R-190, R-198, R-205, R-227, R-229 |
| [T066](../tasks/T066-short-diagnostic-and-restart-that-preserve-real-mastery.md) | R-020, R-021, R-022, R-028, R-029, R-048, R-127, R-137, R-197, R-221, R-222 |
| [T067](../tasks/T067-daily-review-calibration-and-weak-to-checked-capture.md) | R-032, R-033, R-152, R-153, R-161, R-163 |
| [T068](../tasks/T068-calendar-exam-windows-and-offline-bookings.md) | R-143, R-160, R-162, R-192, R-220, R-228 |
| [T069](../tasks/T069-seeded-actions-outside-study-and-a-check-on-return.md) | R-038, R-125, R-226, R-244 |
| [T070](../tasks/T070-checked-graph-routes-walk-back-and-exam-ordering.md) | R-231, R-232, R-243 |
| [T071](../tasks/T071-historical-paper-signals-and-sourced-practice.md) | R-165, R-191, R-199 |
| [T072](../tasks/T072-useful-partial-plans-and-diverse-goal-specific-guidance.md) | R-009, R-141, R-166, R-167, R-200, R-211, R-212 |
| [T073](../tasks/T073-code-drawn-lessons-grading-and-stock-fallback.md) | R-043, R-044, R-045, R-139, R-140, R-158 |
| [T074](../tasks/T074-make-board-interaction-adaptive-without-changing-proof-authority.md) | R-202, R-223, R-224 |
| [T075](../tasks/T075-persist-notes-without-leaking-content-into-proof.md) | R-178, R-179, R-180, R-181, R-182, R-183, R-184, R-185, R-186, R-218 |
| [T076](../tasks/T076-safely-review-student-contributed-items.md) | R-210, R-241 |
| [T077](../tasks/T077-consent-gated-photo-to-notebook-experiment.md) | R-219 |
| [T078](../tasks/T078-evidence-backed-points-streaks-shop-and-comeback.md) | R-035, R-138, R-150, R-154, R-155, R-194, R-195, R-196, R-216 |
| [T079](../tasks/T079-optional-daily-challenge-stop-line-ghost-run-and-confidence-bet.md) | R-151, R-156, R-159, R-203 |
| [T080](../tasks/T080-ordered-goals-neighbourhood-and-next-horizon.md) | R-037, R-157, R-204, R-206, R-207, R-225, R-245 |
| [T081](../tasks/T081-optional-private-by-default-sharing-and-synthetic-paths.md) | R-208, R-209, R-217 |
| [T082](../tasks/T082-talk-role-play-modality-routes-and-switch-rehearsal.md) | R-106, R-107, R-110, R-120, R-122, R-255 |
| [T083](../tasks/T083-grade-open-work-and-verify-an-external-artifact.md) | R-108, R-109, R-215, R-253, R-356, R-371 |
| [T084](../tasks/T084-consent-isolation-deletion-and-off-record-behavior.md) | R-300, R-301, R-302, R-303, R-304, R-306, R-308, R-310 |
| [T085](../tasks/T085-grounded-continuity-consented-follow-ups-and-weekly-arc.md) | R-239, R-263, R-307, R-309, R-311, R-312, R-313, R-314, R-315, R-316 |
| [T086](../tasks/T086-view-change-and-forget-what-plux-knows.md) | R-305 |
| [T087](../tasks/T087-degraded-paths-and-budget-telemetry.md) | R-273, R-274 |
| [T088](../tasks/T088-dev-only-inspection-with-no-release-egress.md) | R-175 |
| [T089](../tasks/T089-independent-agent-continuity-and-studio-suite-outcomes.md) | R-123, R-276, R-317, R-372 |
| [T090](../tasks/T090-calibrate-evaluators-and-compare-models-with-an-approved-budget.md) | R-171, R-172, R-173 |
| [T091](../tasks/T091-stretch-item-calibration-and-g7-budget-decision.md) | R-214, R-268 |
| [T093](../tasks/T093-assemble-a-reproducible-honest-submission.md) | R-054 |
