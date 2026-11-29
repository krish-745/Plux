---
part: 05d
title: "Requirements register: endterm guidelines"
owner: product-lead
read_when: "You need the rows added from the organisers' endterm submission guidelines: interest vs evidence, multi-semester, data quality, minors and rules, sources, 768 embeddings, arm64, survey, skill anchors"
---

# 5d. Requirements register: endterm guidelines (P1)

From the organisers' endterm guidelines, as decided by the product lead on 2026-11-29 (`10` §10.1c). Sizes are [untested]. Rows for streams 2 to 7 need their owner and the tech lead to confirm.

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-340 | **Two signals** (IVE-01): interest with a code-inferred phase, and reliability-weighted evidence, shown side by side and never merged | The plan view and What Plux knows show both for every goal; no single fit score exists for the pair | `02` §2.4b | Hidi and Renninger 2006 | 5, 1 | S3 |
| R-341 | **Four cases and the probe sprint** (IVE-02, IVE-03): bands set before the sprint; the outcome is pass, staged goal or alternative | The 8 one-lever twins move in the gold direction, 3 of 3 runs | `02` §2.4b | R-166 | 5 | S3 |
| R-342 | **Predict, then check** before each probe-sprint check; the prediction is shown beside the result | A predicted and an actual value are logged for every check in a sprint; no "you overrate" copy | `02` §2.4b | arXiv 2301.11333 (lead) | 1, 5 | S3 |
| R-343 | **Override with its cost** (IVE-04, IVE-05) on the change card and in YOU-12 | The override case keeps the student's goal and states hours and what is pushed out | `02` §2.4b | negotiated learner models | 1, 6 | S3 |
| R-344 | **Hidden truth gains** `interest_true`, `interest_phase` and `goal_events` | The generator writes them; at least 10 drifters, 2 of them returning; `evals/students/check.py` passes | `02` §2.6 | PS edge cases | 2 | S3 |
| R-345 | **3-semester simulator**: outcomes from truth, decay, hours by term, goal events; replan at each boundary and event | 20 dev students run 3 semesters: plan valid at every boundary; mastered skills kept on a goal switch | `02` §2.6 | rubric, Adaptation | 2, 5 | S3 |
| R-346 | **Semester timeline** in admin: plan versions, reasons, promises held | JDG-17 passes live | `07` §7.2 | rubric, Adaptation | 7, 1 | S3 |
| R-347 | **Data quality suite** DQ-01 to DQ-16 and the report (scorecard, checks, known issues, changelog, Croissant manifest) | `python -m evals data_quality` writes the report; the release fails on any DQ bar | `06` §6.10 | Data Cards; Croissant | 2 | S3 |
| R-348 | **Human-verified sample** for DQ-06 and DQ-07 (owner: product lead) | Samples drawn by script, labels saved, Wilson intervals in the report | `06` §6.10 | Gao et al. 2019 | 1, 2 | S3 |
| R-349 | **Minors, open electives, rules and online credit as tables**, each with a clause or page, `as_of` and `verified_by` | DQ-12 is 4 of 4; the minor-eligibility twin and PER-01 read the cut-off from a row (or "not published") | `04` KG-08 | guidelines, Appendix A persona 1 | 3, 4 | S3 |
| R-350 | **`sources.csv`** under the agreed citation rule: title, section or page, retrieval date, SHA-256, masked locator | Every fact in the seed resolves to a row; `scripts/anonymity-check.sh` passes on the CSV | `10` §10.1c | `constraints.data.institute` | 3 | S3 |
| R-351 | **Embeddings at 768**: re-embed the seed, re-run the bake-off and the I-405 set | Recall@5 and MRR reported at 768 against the 256 numbers; vectors file under 2 GB with the rest | `04d` §1 | guidelines | 4 | S3 |
| R-352 | **linux/arm64 images** for every service, amd64 also built | CI builds both; R-001 passes on arm64 | `04g` §5 | guidelines | 7 | S3 |
| R-353 | **Quantitative survey** and `survey_summary.pdf` | N ≥ 60, anonymous, consent line, CGPA as a band; summary with counts and the 30 interviews | `06` §6.8 | guidelines | 1 | S3 |
| R-354 | **The 35 skills anchored**: definition, level scale, CS2023 or ESCO anchor | ≥ 90% of skills anchored*; the anchor list in the schema | `04` KG-07 | CS2023; ESCO | 4 | S3 |
| R-355 | **Studio** in Arena with Canvas, Pad, Sheet, Talk and Game, and the report card (STU-05) | Each workspace opens a seeded task offline; the report card lists code checks with their places on the artefact | `03g` §2 | product lead | 1, 7 | S3 |
| R-356 | **The grading rule** STU-01 to STU-04: known answer first, code for numbers, rubric scores Practised until κ ≥ 0.6 and ≥ 65% exact | No rubric-only task moves a card past Practised before its gate passes | `03g` §1 | arXiv 2506.16345, 2604.00259 | 5, 6 | S3 |
| R-357 | **M12 Fix this screen** with 30 planted-flaw screens and measured checks | `03g` §6 planted-flaw evals pass | `03g` §3 | WCAG 2.2 | 1, 4 | S3 |
| R-358 | **M13 Heuristic critique**, matched to the planted list | Matching accuracy ≥ 0.9 on 100 labelled answers | `03g` §3 | UICrit 2024 | 6, 4 | S3 |
| R-359 | **M15 Design for an agent (AX)**, scripted runs on our harness | 10 of 10 good-vs-bad designs separated | `03g` §3 | AX sources (lead) | 6, 1 | S3 |
| R-360 | **M16 Numbers case** in Sheet | Every cell recomputed; missing assumptions flagged | `03g` §3 | | 1, 5 | S3 |
| R-361 | **M17 Customer interview**: script rewrite and a hidden-fact customer | The scripted good and pitching interviewers score as `03g` §6 says, pass^3 | `03g` §3 | Mom Test principles | 6, 1 | S3 |
| R-362 | **M18 Decision cases** (20) and **M19 pitch panel** | M18 compares with the expert; M19 shows Practised only | `03g` §3 | | 6, 1 | S3 |
| R-363 | **Quant goal**: goal node, item families with exact answers, M21, M22, a quant online-test mock | Families agree 100% with enumeration; the mock runs in format | `03g` §4 | candidate reports (lead) | 4, 5 | S3 |
| R-364 | **M20 Market-making game** | Deterministic per seed; skill ordering holds | `03g` §6 | | 5, 1 | S3 |
| R-365 | **Designer goal deep**: UX research and AX branches, the design exercise mock | KG-02 readiness passes the Deep rule (`02` §2.3) | `03g` §4 | | 4, 1 | S3 |
| R-366 | **Founder goal deep**: numbers branch, 10 customers, 20 cases, Founder day mock | KG-02 readiness passes the Deep rule | `03g` §4 | | 4, 1 | S3 |
| R-367 | **UPSC strong**: prelims and CSAT mocks with negative marking, M23 with its κ gate, the interview board | Mock scoring matches the official format; the format figures checked against the notification | `03g` §4 | UPSC notification (to verify) | 4, 1, 6 | S3 |
| R-368 | **GATE route deep and MS strong**: GATE-format mock, GRE quant, SOP, faculty match | The GATE mock runs from the CSE bank; faculty match uses neutral labels | `03g` §4 | | 4, 1 | S3 |
| R-369 | **Campus data anonymised** (KG-09): faculty, incubation cell, clubs, events | `scripts/anonymity-check.sh` passes on the uncompressed seed; no names, photos, paper titles or links | `03g` §5 | `constraints.data.institute` | 3, 4 | S3 |
| R-370 | **Human labels for the κ gates**: 50 per rubric task type | Labels saved; κ and exact agreement in the eval report | `03g` §6 | | 1, 2 | S3 |
| R-371 | **Outside evidence with a viva** (STU-04) | An outside artefact moves a card only after an M8 viva | `03g` §1 | | 5, 6 | S3 |
| R-372 | **Studio evals** in `06` §6.9 (`03g` §6) | All rows run in `python -m evals mechanisms` | `03g` §6 | | 2 | S3 |
| R-373 | **The PS's own examples as seed profiles and eval cases** (S1024 as printed, the Mechanical data-analytics student, the weak linear algebra student) | Typing S1024 in admin loads it; each is a named eval case | `docs/ps-checklist.md` | PS §4, §6 | 2 | S3 |
| R-374 | **Boots and browses with no key or a wrong key**; no model or embedding call at start-up | CI starts with an empty key: plans, profiles and admin render; chat says the model is unreachable | `docs/ps-checklist.md` | PS §7 | 7, 6 | S3 |
| R-375 | [untested tool claims] **LiteLLM `drop_params=True`**, empty `LLM_API_BASE` as unset, optional `AZURE_API_VERSION`, cost lookups that never crash a turn | A test on a GPT-5.x id with temperature set passes; a missing price never raises | `docs/ps-checklist.md` | | 6 | S3 |
| R-376 | **Only the UI and Adminer ports published**; `service_healthy` waits; idempotent seed; no `platform:` pin | Compose lint; a second `up` changes nothing | `docs/ps-checklist.md` | | 7 | S3 |
| R-377 | **The submission excludes the agent layer** (`.claude/`, `.entire/`, `CLAUDE.md`, `AGENTS.md`, `ops/`, `docs/anonymity.md`) and ships one branch; images build inside Docker; no username in labels | `scripts/submission-snapshot.sh` lists none of them; anonymity check passes on image layers | `docs/ps-checklist.md` | `docs/anonymity.md` | 7 | S3 |
| R-378 | **Every deep-goal card maps to sources**: learn, prove and mock rows with licence, status and method, or a generation spec with a code-checked key (STU-01). No `verify` row is downloaded | `docs/sources/deep-goals/check_map.py` passes; T041's coverage.md shows each card with a learn source and a collected prove source or a named spec | `03g` §4 | `docs/sources/deep-goals/source-map.yaml` | 3, 4 | S3 |
