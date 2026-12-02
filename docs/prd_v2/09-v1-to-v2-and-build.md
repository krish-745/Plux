---
part: 09
title: From v1 to v2, and the build order
owner: tech-lead (build), product-lead (scope)
read_when: "You need what exists, what we reuse, what changes, and what to build in which slice"
---

# 9. From v1 to v2, and the build order

Today is 19 Nov; submission is **6 Dec**. 17 days, four slices. v2 is not anchored to v1, but it starts from everything v1 built.

## 9.1 What exists, by branch

| Area | Where | State | v2 verdict |
| --- | --- | --- | --- |
| Running product (MVP 1.1) | `origin/wbs/2.5-prototype-1-1`: `prototype/api` (FastAPI), `prototype/web` (Next.js), Postgres with pgvector, Adminer, engine state in SQLite | Onboarding, Today, Plan, practise, You, a **timed mock with a server lock**, admin console (attention feed, timelines, onboarding funnel, time machine, twins, 10 situations, checks, cost and speed, coverage, data edits that re-plan, system); 2.36 GB of images; code routes p50 65 ms | **Keep as the backbone.** Fix the fresh-clone start (R-001) first |
| Engine | `experiments/prototype_1` (live in MVP 1.1); prototype 2 on `origin/wbs/5.1-research` | Beta buckets + HMM mastery + Elo; preset `d017`; wheel-spin struggle; review ladder; CP-SAT planner with `verify.py`; triggers T1 to T7 | **Move to prototype 2's engine** (calibration, exact replay, one ability per skill) if the tech lead agrees (Q-ENGINE); add ENG-01 to ENG-08 |
| Knowledge graph | `origin/wbs/4.1-knowledge-graphs` (`kg/cs`, `me`, `econ`, `design`, `founder`, `common`) | 4,444 distinct skills; CSE 1,583 micro-skills in 402 topics; recursive SQL in plain Postgres (D013); three levels (D018) | Keep; add practice units (Q-UNIT), trust status, readiness per goal |
| Question bank | `kg/*/questions/` | About 4,900 items, all `proposed`; 917 of 1,583 CSE skills without a question; stratified key check: about 1% wrong keys, about 9% not usable as is (15% of past papers) | **The gating dependency** of v2 (R-026, R-027, R-131, R-132) |
| Plux's backend | `origin/wbs/6.1-integration`: `professor/` (door, 7-tool loop, memory, compaction) | Real code, runs only against Postgres; the frontend's dock is a stand-in | Wire per LLM_v2 (W0 to W10); add lanes, persona, tools from `04` §4.5 |
| Design prototype | `origin/wbs/1.3-holo-card` and `6.1-integration` (not supersets of each other) | Screens; the Board with 8 components and 10 stock scenes; holo card and pack (drag-to-tear, reduced motion); ink-sphere avatar; points and streak maths | The look and the Board's components carry over; the runtime becomes commands (`04b`) |
| Voice | `origin/wbs/6.2-voice-tts-demo` | A spike: 4 TTS engines × 4 language modes; calls the model directly, not through LiteLLM; downloads weights at build | Spike results feed R-100; nothing ships from it as is |
| Evals and profiles | `origin/wbs/2.1-synthetic-profiles`, `2.2-harness` | 63 students with hidden keys; suites for onboarding, Plux gold, injection, cost and latency, side questions, sim-1; Langfuse tracing off by default | Grow to 150; add the lever suite, held-out, baselines, red team |
| Retrieval | `origin/wbs/3.1-kb-ingest` `kb/src/kb/retrieval.py` | Full-text plus pgvector fused by RRF | Reuse for to-dos and citations (`04b` B.4) |

**The integration question (Q-FRONT).** MVP 1.1's `prototype/web` runs end to end; the design prototype's frontend has the Board, the holo pack and the avatar. Recommendation: one Next.js app, MVP 1.1's routes and API as the base, the design prototype's components (Board, holo, avatar, trail) ported in. The tech lead and product lead decide by 21 Nov, because every S2 row depends on it.

## 9.2 What changes from v1 to v2

| v1 (MVP 1.1 and PRD v0.2) | v2 |
| --- | --- |
| "The Professor", a round buddy in a cap | **Plux**, a woman mentor with a written character, moods and limits (`03b`) |
| One diagnostic at onboarding | Rapid fire, placement per card, weekly probes, surprise re-checks, landmark re-checks (LOOP-20) |
| Proven or not | Levels (Beginner, Intermediate, Advanced) by evidence type, the goal's required level, "not checkable yet" (`03` §3.2) |
| Quick checks and one timed mock | Modalities per goal: timed sets, mocks, voice interviews, role plays, answer writing, vivas, teach-back (`03` §3.3) |
| 10 stock Board scenes | A command runtime with focus tags and a pointer; generated lessons for any card, validated or stock (`04b` A) |
| Outside steps from the plan | Proactive, grounded to-dos Plux finds in the graph and seed data (`04b` B) |
| Points and streak | The Daily Deck, packs on proof-days, the trail with a cup, peek and 404, when-then plans, day-66 milestone (`03d` §1 to §3.9) |
| Admin with a time machine | An eval lab: lever suite, held-out, baselines, oracle share, red team, admin clock, judge presets (`04` §4.8, `06`) |
| 3 named students, 63 profiles | 150 profiles (120 dev, 30 held out), interview-anchored, with an ICP and segments (`02`) |
| Text only | Voice cascade with a reflex lane, Hinglish conversation (`03` §3.4), if the spike passes |
| One model setting | A probed model and effort picker with floors (`03` §3.12) |

## 9.3 The build order

**Rules.** Each slice ends in something a judge could try. A stream starts P1 work only when its P0 rows for the slice are green. Each row's check is written first (the eval ratchet). Branches are `wbs/<stream>.<package>-<slug>` (D007); `scripts/overlap-check.sh` before each one.

### S1 Floor: 20 to 23 Nov

| Stream | Work | Rows |
| --- | --- | --- |
| 7 | Clean-clone CI; seed files in git; egress test with voice on; LiteLLM pinned by hash; tested model in `.env.example` and no model names in code; Adminer edits trigger re-plans | R-001 to R-005, R-007 |
| 6 | LLM_v2 W0 (pin, facts, egress) and W1 (student route, streaming, guard, validators, ledger); side questions; "not possible"; fallbacks; persona block from `persona/plux.md`; abuse and disclosure guards | R-010 to R-012, R-040 to R-042 |
| 5 | Proof rule fast-K; "not checkable yet" where the bank is thin; levels data model; event schema v2; confidence tap; existing validity and determinism evals kept green on all 150 students | R-013, R-023 to R-025, R-030, R-031 |
| 4 | Trust status on every item; `needs_figure` flag; practice units (if Q-UNIT); readiness table; start keying deep-goal units | R-026, R-039, R-130 |
| 2 | 150 profiles with hidden keys; style twins; lever suite skeleton; held-out hash | R-006, R-008, R-050, R-051 |
| 1 | README scope section; plain-word change cards; Plux character into `persona/plux.md`; three avatar variants | R-009, R-014, R-124 |
| Both leads | Answer Q-FRONT, Q-ENGINE, Q-GOAL, Q-UNIT, Q-HINT, Q-MODEL | `10` |

### S2 The ICP loop: 24 to 28 Nov

| Stream | Work | Rows |
| --- | --- | --- |
| 5 | Rapid fire; teach-a-junior; fit band (courses and real hours); mock places itself and opens sprints; re-diagnosis triggers; cheap restart; deck and calibration; streak freezes; modality router; CPI runway; next item by target chance | R-020 to R-022, R-028, R-029, R-032, R-033, R-035, R-048, R-106, R-136, R-142 |
| 4 | Coverage to R3 on deep goals; course-pattern practice labelled by source; bank releases with gates and a quality report; item families; frozen bands; "why is this here?" paths | R-027, R-047, R-121, R-131 to R-133, R-165 |
| 6 | Speech-to-text spike (decision by 25 Nov); proactive to-dos, minimum; picker with probe and floors; dev MCP server; rate-limit and no-tools fallbacks | R-038, R-046, R-100, R-175 to R-177 |
| 1 | Board command runtime; stock scenes compiled; focus tags and pointer; trail with cup; hints free on goal cards | R-034, R-037, R-043, R-044 |
| 7, 2 | Admin clock; judge presets; two cohorts; Langfuse experiments | R-036, R-053, R-170, R-174 |

### S3 Character and game: 29 Nov to 2 Dec

| Stream | Work | Rows |
| --- | --- | --- |
| 6, 1 | Generated lessons with validation, cache and pre-generation; new checked kinds | R-045, R-139, R-140 |
| 6 | Voice cascade, barge-in, language mirroring (if the spike passed); voice mock interview; role plays; viva; answer writing; Just talk; switch rehearsal; honest radar | R-101 to R-105, R-107 to R-110, R-120, R-122, R-126 |
| 5, 1 | Packs; chocolate problem; when-then plan; comeback; stop rule; harder-proof points; campus weather; bite length | R-137, R-138, R-143, R-150 to R-156, R-160 |
| 3, 4, 6 | Seed tables for places, people, opportunities and exams; full to-dos; higher studies and UPSC supported-light; try-before-you-pay sprint; report-a-wrong-question; timestamp citations if the data arrives (Q-DATA) | R-125, R-134, R-135, R-141, R-166, R-167 |
| 5, 6, 1, 7 | Class recap from the timetable; reminders with `.ics` export; quick capture | R-161 to R-163 |
| 1 | Copy deck and lint; trail extras; ghost run; solo rate | R-127, R-157 to R-159 |
| 2 | Persona evals; red team loop; calibrated judges; 12-cell benchmark with baselines and oracle share | R-052, R-123, R-171 to R-173 |

**Tech-mechanism rows by slice** (`05c`, specs in `04c` to `04g`):

| Slice | Rows | Streams |
| --- | --- | --- |
| S1 | R-247, R-248 (units, evidence factors), R-256 (strict tools), R-262 (word-only retrieval), R-269 (call registry), R-272 (egress for every call) | 4, 5, 6, 7 |
| S2 | R-278 first (the bank's fast lane, by 25 Nov), R-246 (engine shadow), R-249 to R-252, R-254 (picker, calibration, FSRS shadow, triggers, plan value), R-257 to R-259 (paths, persona block, claim validator), R-260, R-261, R-263 (grounding, frontier fuse, memory ids), R-264, R-266 to R-268 (families, gates, releases, G7 cells), R-270, R-271, R-273, R-276 | 2, 4, 5, 6, 7 |
| S3 | R-253 (open-answer grading), R-255 (talk and role play), R-265 (distractor diagnosis), R-274, R-275 (cost and the mechanism map) | 2, 4, 5, 6 |

Sizes, dependencies and the critical paths are in `05c` §5c.7; the bank's go/no-go is 27 Nov (`04f` §5b). The tech lead answers Q-UNIT, Q-TOOLS and Q-DATA-SYS by 23 Nov, and Q-ENGINE by 28 Nov from the shadow run (`04e` §1 runs either way).

**2 Dec: P0 freeze.** Any P0 still red is escalated to both leads the same day, ranked by priority; nothing is cut (`10b`).

### S4 Freeze: 3 to 6 Dec

No new features. Held-out run and benchmark table; README (R-054) with the latest numbers; demo video (`07` §7.3); `/humanizer` on every judge-facing word; `scripts/anonymity-check.sh`; `scripts/submission-snapshot.sh` (T003); a final clean-clone run on a second machine; the release check runs on the exact ZIP, unpacked and cold-booted on arm64 (R-387).

## 9.4 How to run this in auto mode

1. Pick the highest-priority row in your stream for the current slice from `05` or `05b`.
2. Read only the part it names. If the part and the row disagree, the row wins; flag the drift.
3. Write the acceptance check as a test or eval first.
4. Build in small steps until it passes; keep every existing test green.
5. Record the result on the stream's trail; update `ops/status.md` if a number or stage changed.
6. When a bar passes two runs in a row, raise it one notch (the eval ratchet).
