# Feature contract feed

Base: `7622ecb5`

## 1. Counts

### By status

| Status | Rows |
| --- | ---: |
| built | 10 |
| shadow | 3 |
| later | 26 |
| not built | 225 |

### By priority

| Priority | Rows |
| --- | ---: |
| P0 | 49 |
| P1 | 163 |
| P2 | 21 |
| S1 | 5 |
| S2 | 21 |
| S3 | 5 |

## 2. Features

| R-ID | Title | Priority | Area | Status | Routes | Schema | Screens | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R-001 | fresh clone | P0 | packaging | not built | — | — | — | tech-3 |
| R-002 | No outbound call except the configured model provider | P0 | egress | not built | — | — | — | tech-3 |
| R-003 | GPT-5.6 Luna, effort low | P0 | model config | not built | — | — | — | tech-3 |
| R-004 | LiteLLM pinned to one exact version, installed by hash, not a known-compromised version | P0 | packaging | not built | — | — | — | tech-3 |
| R-005 | Seed data as plain files loaded at start, plus a reset that restores the original state | P0 | seed and reset | built | POST /api/admin/reset | — | — | tech-3 |
| R-006 | 150 synthetic students | P0 | synthetic students | not built | — | — | — | tech-pm |
| R-007 | Every profile lever is editable | P0 | admin edits | built | GET /api/students/{sid}/changes/{version}; PATCH /api/admin/edit/course/{code}; PATCH /api/admin/edit/student/{sid}; POST /api/admin/edit/score; POST /api/students/{sid}/goal | PATCH /api/admin/edit/course/{code}: request: CourseEdit; PATCH /api/admin/edit/student/{sid}: request: ProfileEdit; POST /api/admin/edit/score: request: ScoreIn; POST /api/students/{sid}/goal: request: GoalReq | studio; todo | tech-3 |
| R-008 | Style never changes the plan | P0 | style invariance | not built | — | — | — | tech-pm |
| R-009 | Declared scope | P0 | declared scope | not built | — | — | — | product-lead |
| R-010 | Side questions | P0 | side questions | not built | — | — | — | tech-lead |
| R-011 | "Not possible" | P0 | not-possible replies | not built | — | — | dock; studio; todo | tech-lead |
| R-012 | Model timeout or rate limit never shows an error; a reply arrives within the turn deadline | P0 | timeout fallback | not built | — | — | dock; studio; todo | tech-lead |
| R-013 | Plans valid against every rule; nothing proven reassigned; same state, same plan | P0 | verifier and determinism | not built | — | — | — | tech-2 |
| R-014 | Change cards speak plain words, never raw trigger codes | P0 | change card wording | not built | GET /api/students/{sid}/changes/{version}/explanation | — | studio; today-changes; todo | tech-lead |
| R-020 | Rapid fire | P0 | rapid fire | built | POST /api/engine2/{sid}/rapid-fire/answer; POST /api/engine2/{sid}/rapid-fire/next; POST /api/onboarding/{draft_id}/check/answer; POST /api/onboarding/{draft_id}/check/next; POST /api/onboarding/{draft_id}/check/skip | POST /api/engine2/{sid}/rapid-fire/answer: request: prototype__api__engine2__loop_router__Answer; POST /api/onboarding/{draft_id}/check/answer: request: prototype__api__onboarding__CheckAnswer | studio; todo; welcome | tech-2 |
| R-021 | Teach-a-junior opener | P0 | teach-a-junior opener | not built | — | — | studio; todo; unsure | product-lead |
| R-022 | Fit band | P0 | fit band | built | GET /api/engine2/{sid}/fit-band | — | map; studio; todo | tech-2 |
| R-023 | Proof only where the bank supports it | P0 | proof gate | not built | GET /api/engine2/{sid}/levels | — | check-sheet; studio; todo | tech-2 |
| R-024 | Levels | P0 | levels | built | GET /api/engine2/{sid}/levels | — | proven-reveal; studio; todo | tech-2 |
| R-025 | Proof rule | P0 | proof rule | shadow | GET /api/admin/engine2/shadow | — | admin; studio; todo | tech-2 |
| R-026 | Question trust status | P0 | question trust status | not built | — | — | admin | tech-1 |
| R-027 | Coverage for the deep goals | P0 | deep-goal coverage | not built | GET /api/admin/coverage; GET /api/admin/coverage.csv | — | admin; studio; todo | tech-1 |
| R-028 | Timed mock test | P0 | timed mock | built | GET /api/students/{sid}/mock; POST /api/students/{sid}/mock/answers | POST /api/students/{sid}/mock/answers: request: MockAnswers | studio; todo | tech-2 |
| R-029 | Re-diagnosis on triggers | P0 | re-diagnosis triggers | not built | — | — | — | tech-2 |
| R-030 | Event schema v2 | P0 | event schema v2 | not built | — | — | — | tech-2 |
| R-031 | Confidence tap | P0 | confidence tap | not built | — | — | check-sheet; studio; todo | tech-2 |
| R-032 | Daily Deck | P0 | daily deck | not built | — | — | studio; today; today-deck; todo | tech-2 |
| R-033 | Calibration stat | P0 | calibration stat | not built | — | — | studio; todo; you | tech-2 |
| R-034 | Hints stay free on every card the goal needs | P0 | hints | built | POST /api/items/{item_id}/hint | POST /api/items/{item_id}/hint: request: HintReq | arena; studio; todo | product-lead |
| R-035 | Streak with freezes | P0 | streak | not built | — | — | studio; todo | tech-2 |
| R-036 | Admin clock | P0 | admin clock | built | POST /api/admin/journey/{sid}/fast-forward; POST /api/students/{sid}/clock/advance | POST /api/admin/journey/{sid}/fast-forward: request: FastForward; POST /api/students/{sid}/clock/advance: request: Advance | admin; studio; todo | tech-3 |
| R-037 | Trail | P0 | trail | not built | — | — | plan-trail; studio; todo | product-lead |
| R-038 | Proactive to-dos, minimum | P0 | proactive to-dos | not built | — | — | studio; today-todos; todo | tech-lead |
| R-039 | needs_figure flag | P0 | needs_figure flag | not built | — | — | admin; studio; todo | tech-1 |
| R-040 | Plux's persona block | P0 | Plux persona block | not built | — | — | dock | tech-lead |
| R-041 | Disclosure and abuse handling | P0 | disclosure and abuse | not built | — | — | dock; studio; todo | tech-lead |
| R-042 | Streaming turns with tools | P0 | streaming turns | built | POST /api/professor/turn/stream | POST /api/professor/turn/stream: request: TurnReq | dock; studio; todo | tech-lead |
| R-043 | Board command runtime | P0 | board command runtime | not built | — | — | board; studio; todo | product-lead |
| R-044 | Focus tags drive the pointer | P0 | focus tags | not built | — | — | board; studio; todo | product-lead |
| R-045 | Generated lessons validate or fall back | P0 | generated lessons | not built | — | — | dev; studio; todo | tech-lead |
| R-046 | Model and effort picker | P0 | model and effort picker | built | GET /api/models | — | studio; todo; voice-pick; you | tech-lead |
| R-047 | Bank quality reported per release | P0 | bank quality report | not built | — | — | — | tech-1 |
| R-048 | Cheap restart | P0 | cheap restart | not built | — | — | studio; todo | tech-2 |
| R-050 | Metamorphic lever suite | P0 | metamorphic levers | not built | — | — | admin | tech-pm |
| R-051 | Held-out set | P0 | held-out set | not built | — | — | admin | tech-pm |
| R-052 | Baselines and the oracle share | P0 | baselines and oracle | not built | — | — | admin | tech-pm |
| R-053 | Judge presets | P0 | judge presets | not built | GET /api/admin/lab/plan-diff; GET /api/admin/time/presets | — | admin; studio; todo | tech-pm |
| R-054 | Deliverables | P0 | deliverables | not built | — | — | — | product-lead |
| R-100 | Speech-to-text spike | P1 | voice modalities | not built | — | — | — | tech-lead |
| R-101 | Voice cascade with a reflex lane | P1 | voice modalities | not built | — | — | studio; todo; voice-pick | tech-lead |
| R-102 | Barge-in | P1 | voice modalities | not built | POST /api/students/{sid}/speech/spoken-upto | POST /api/students/{sid}/speech/spoken-upto: request: SpokenUpto | — | tech-lead |
| R-103 | A spoken yes never approves a plan change | P1 | voice modalities | not built | POST /api/students/{sid}/voice/pending/{pid}/confirm | — | — | tech-lead |
| R-104 | Language mirrors the student | P1 | voice modalities | not built | — | — | studio; todo | tech-lead |
| R-105 | Voice mock interview | P1 | voice modalities | not built | GET /api/students/{sid}/mock; POST /api/students/{sid}/mock/answers | POST /api/students/{sid}/mock/answers: request: MockAnswers | studio; todo | tech-lead |
| R-106 | Modalities routed per goal | P1 | voice modalities | not built | — | — | studio; todo | tech-2 |
| R-107 | Role play | P1 | voice modalities | not built | POST /api/professor/turn | POST /api/professor/turn: request: TurnReq | studio; todo | tech-lead |
| R-108 | Project viva | P1 | voice modalities | not built | — | — | — | tech-lead |
| R-109 | Answer writing | P1 | voice modalities | not built | — | — | — | tech-lead |
| R-110 | Teach-back | P1 | voice modalities | not built | — | — | studio; todo | tech-lead |
| R-120 | Just talk | P1 | plux to-dos | not built | — | — | studio; todo | tech-lead |
| R-121 | "Why is this here?" | P1 | plux to-dos | not built | — | — | — | tech-lead |
| R-122 | Switch rehearsal | P1 | plux to-dos | not built | — | — | studio; todo | tech-2 |
| R-123 | Persona evals | P1 | plux to-dos | not built | — | — | — | tech-pm |
| R-124 | Avatar variants tested | P1 | plux to-dos | not built | — | — | — | product-lead |
| R-125 | Proactive to-dos, full | P1 | plux to-dos | not built | GET /api/students/{sid}/nudges | — | studio; todo | tech-3 |
| R-126 | Honest radar | P1 | plux to-dos | not built | — | — | map | tech-lead |
| R-127 | Solo rate | P1 | plux to-dos | not built | — | — | arena; studio; todo; you | product-lead |
| R-130 | Practice units | P1 | content engine | not built | — | — | arena; studio; todo | tech-1 |
| R-131 | Bank releases | P1 | content engine | not built | POST /api/admin/checks/run | — | — | tech-1 |
| R-132 | Item families | P1 | content engine | not built | — | — | — | tech-1 |
| R-133 | Difficulty bands frozen per bank version | P1 | content engine | not built | — | — | — | tech-1 |
| R-134 | Report a wrong question | P1 | content engine | not built | GET /api/admin/flags; POST /api/items/{item_id}/flag | POST /api/items/{item_id}/flag: request: Flag | — | tech-1 |
| R-135 | Timestamped citations | P1 | content engine | not built | — | — | — | tech-1 |
| R-136 | Next question by target chance per intent | P1 | content engine | shadow | GET /api/engine2/{sid}/next | — | — | tech-2 |
| R-137 | Bite length adapts | P1 | content engine | not built | — | — | — | tech-2 |
| R-138 | Harder proof pays more | P1 | content engine | not built | — | — | — | tech-2 |
| R-139 | Board generation for every card | P1 | content engine | not built | — | — | board; lessons; studio; todo | tech-lead |
| R-140 | New checked kinds | P1 | content engine | not built | — | — | studio; todo | product-lead |
| R-141 | Higher studies, supported-light | P1 | content engine | not built | — | — | — | tech-2 |
| R-142 | CPI runway | P1 | content engine | not built | — | — | map; studio; todo | tech-2 |
| R-143 | Campus weather | P1 | content engine | not built | — | — | studio; todo | tech-2 |
| R-150 | Packs | P1 | game copy | not built | — | — | studio; todo | tech-2 |
| R-151 | Chocolate problem | P1 | game copy | not built | — | — | arena-studio-room; studio; todo | product-lead |
| R-152 | Outside check-in | P1 | game copy | not built | POST /api/students/{sid}/outside/{skill}; POST /api/students/{sid}/outside/{skill}/check | POST /api/students/{sid}/outside/{skill}: request: OutsideTick; POST /api/students/{sid}/outside/{skill}/check: 200: CompletedCheck, IssuedCheck, UnavailableCheck | — | tech-2 |
| R-153 | Say-back fallback | P1 | game copy | not built | — | — | — | tech-2 |
| R-154 | Hints cost points only on optional cards | P1 | game copy | not built | POST /api/items/{item_id}/hint | POST /api/items/{item_id}/hint: request: HintReq | — | product-lead |
| R-155 | Streak repair | P1 | game copy | not built | — | — | — | tech-2 |
| R-156 | Stop rule | P1 | game copy | not built | — | — | studio; todo | product-lead |
| R-157 | Trail extras | P1 | game copy | not built | — | — | studio; todo | product-lead |
| R-158 | Copy deck and lint | P1 | game copy | not built | — | — | — | product-lead |
| R-159 | Ghost run | P1 | game copy | not built | — | — | arena-studio-room; studio; todo | product-lead |
| R-160 | When-then plan | P1 | game copy | not built | — | — | studio; todo | product-lead |
| R-161 | Class recap | P1 | game copy | not built | — | — | studio; todo | tech-2 |
| R-162 | Reminders without the network | P1 | game copy | not built | — | — | studio; todo | product-lead |
| R-163 | Quick capture | P1 | game copy | not built | — | — | — | tech-lead |
| R-165 | Course-pattern practice | P1 | game copy | not built | GET /api/topics/{skill_id}/past-papers | — | studio; todo | tech-1 |
| R-166 | Try before you pay | P1 | game copy | not built | — | — | — | tech-2 |
| R-167 | UPSC, supported-light | P1 | game copy | not built | — | — | — | tech-1 |
| R-170 | Two simulated cohorts | P1 | platform lab | not built | — | — | — | tech-pm |
| R-171 | Red team, system, referee loop | P1 | platform lab | not built | — | — | — | tech-pm |
| R-172 | LLM judges | P1 | platform lab | not built | — | — | — | tech-pm |
| R-173 | 12-cell benchmark | P1 | platform lab | not built | — | — | admin | tech-pm |
| R-174 | Langfuse experiments | P1 | platform lab | not built | — | — | — | tech-pm |
| R-175 | Dev-only MCP server | P1 | platform lab | not built | — | — | — | tech-lead |
| R-176 | Rate-limit fallback | P1 | platform lab | not built | — | — | — | tech-lead |
| R-177 | Graceful degradation | P1 | platform lab | not built | — | — | — | tech-lead |
| R-178 | Save to Notebook | P1 | notebook | not built | — | — | studio; todo | product-lead |
| R-179 | Blocks with source ids | P1 | notebook | not built | — | — | notebook | product-lead |
| R-180 | Sorted by code | P1 | notebook | not built | — | — | — | product-lead |
| R-181 | Mocks | P1 | notebook | not built | — | — | studio; todo | product-lead |
| R-182 | Plux's edits as proposals | P1 | notebook | not built | GET /api/students/{sid}/proposals; POST /api/students/{sid}/proposals/{pid}/approve; POST /api/students/{sid}/proposals/{pid}/decline | POST /api/students/{sid}/proposals/{pid}/decline: request: DeclineIn | studio; todo | tech-lead |
| R-183 | Saved mistakes come back | P1 | notebook | not built | — | — | — | tech-2 |
| R-184 | Cheat sheet as a Notebook view | P1 | notebook | not built | — | — | studio; todo | product-lead |
| R-185 | Never proof, both ways | P1 | notebook | not built | — | — | notebook; studio; todo | tech-2 |
| R-186 | Make me notes | P1 | notebook | not built | — | — | notebook; studio; todo | tech-lead |
| R-187 | Left rail with six places | P1 | navigation exams | not built | — | — | — | product-lead |
| R-188 | The dock reads the page | P1 | navigation exams | not built | POST /api/professor/turn; POST /api/threads/{tid}/asides/{turn_id}/save | POST /api/professor/turn: request: TurnReq | dock; studio; todo | product-lead |
| R-189 | Changes tray | P1 | navigation exams | not built | GET /api/students/{sid}/changes/{version}; GET /api/students/{sid}/history | — | changes-tray; studio; todo | product-lead |
| R-190 | Four proof words | P1 | navigation exams | not built | — | — | studio; todo | product-lead |
| R-191 | Past-paper count on cards | P1 | navigation exams | not built | GET /api/topics/{skill_id}/past-papers | — | — | tech-1 |
| R-192 | Exam countdown and exam mode | P1 | navigation exams | not built | — | — | studio; todo | tech-2 |
| R-193 | Twelve main-lane tools | P1 | navigation exams | not built | — | — | — | tech-lead |
| R-194 | Points maths | P1 | rewards comebacks | not built | — | — | cards-review; open-card-pack; rewards; studio; today-cards; today-packs; todo | tech-2 |
| R-195 | Comebacks | P1 | rewards comebacks | not built | — | — | studio; today-week; todo | tech-2 |
| R-196 | Weekly streak by default | P1 | rewards comebacks | not built | — | — | fork; studio; todo | product-lead |
| R-197 | The first minute | P1 | rewards comebacks | not built | POST /api/onboarding | — | landing; studio; todo | product-lead |
| R-198 | Tone and moods | P1 | rewards comebacks | not built | — | — | — | tech-lead |
| R-199 | What this paper usually asks | P1 | rewards comebacks | not built | GET /api/topics/{skill_id}/past-papers | — | map; studio; todo | tech-1 |
| R-200 | (Moved to R-167, P1, after round two) | P1 | P2 backlog | later | — | — | — | tech-pm |
| R-201 | Superseded by R-363 (P1, 2026-11-29). | P1 | P2 backlog | later | — | — | — | tech-1 |
| R-202 | Point to ask on the Board | P2 | P2 backlog | later | — | — | — | product-lead |
| R-203 | Bet your confidence | P2 | P2 backlog | later | — | — | — | tech-2 |
| R-204 | After the win: an offer opens the next horizon | P2 | P2 backlog | later | — | — | — | tech-2 |
| R-205 | Folded into the "How much today?" control | P1 | P2 backlog | later | — | — | — | tech-2 |
| R-206 | Semester recap (Wrapped style), downloaded as an image with no network call | P2 | P2 backlog | later | — | — | — | product-lead |
| R-207 | Letter to future you, shown when the cup fills | P2 | P2 backlog | later | — | — | map; studio; todo | product-lead |
| R-208 | Paths like yours, labelled synthetic or anonymised | P2 | P2 backlog | later | — | — | — | product-lead |
| R-209 | Batch goal: a shared weekly meter per goal and programme | P2 | P2 backlog | later | — | — | — | product-lead |
| R-210 | Student-written questions enter the bank after review | P2 | P2 backlog | later | — | — | — | tech-1 |
| R-211 | AI-proof map card per journey, with sources | P2 | P2 backlog | later | — | — | — | tech-1 |
| R-212 | Resource format preference per subject area | P2 | P2 backlog | later | — | — | — | tech-2 |
| R-213 | Units drop one level when a review is missed | P2 | P2 backlog | later | — | — | — | tech-2 |
| R-214 | Model-examinee calibration of new items before launch | P2 | P2 backlog | later | — | — | — | tech-1 |
| R-215 | Founder and Designer rubric tasks scored by a judge checked on a gold set | P2 | P2 backlog | later | — | — | — | tech-1 |
| R-216 | Now the default: R-196 | P1 | P2 backlog | later | — | — | — | product-lead |
| R-217 | Study buddy (BUD-01): opt-in link by code; see each other's streak and proof-days, neve... | P2 | P2 backlog | later | — | — | — | product-lead |
| R-218 | Folded into R-184 | P1 | P2 backlog | later | — | — | — | product-lead |
| R-219 | Board and slide photos to notes | P2 | P2 backlog | later | — | — | — | tech-1 |
| R-220 | Book the next one | P1 | rewards comebacks | not built | — | — | studio; today-coming; todo | product-lead |
| R-221 | What Plux thinks you know | P1 | rewards comebacks | not built | — | — | studio; todo | product-lead |
| R-222 | Plux calls your bluff | P1 | rewards comebacks | not built | — | — | — | product-lead |
| R-223 | Plux is wrong on purpose | P2 | P2 backlog | later | — | — | studio; todo | product-lead |
| R-224 | Plux gets quieter as you improve | P2 | P2 backlog | later | — | — | studio; todo | product-lead |
| R-225 | Skip list | P2 | P2 backlog | later | — | — | map; studio; todo | tech-2 |
| R-226 | One question marks it done | P2 | P2 backlog | later | — | — | — | product-lead |
| R-227 | Today shows one thing at a time and one number | P1 | rewards comebacks | not built | GET /api/students/{sid}/today | — | studio; todo | product-lead |
| R-228 | Quiet in exam weeks | P1 | rewards comebacks | not built | — | — | — | product-lead |
| R-229 | Honest cards where we can't test | P1 | data first | not built | — | — | studio; todo | product-lead |
| R-230 | G-EDGE spot check | P1 | data first | not built | — | — | — | tech-1 |
| R-231 | A miss walks back | P1 | data first | not built | — | — | — | tech-2 |
| R-232 | Opens n cards | P1 | data first | not built | — | — | — | tech-2 |
| R-233 | One answer, several skills | P1 | data first | not built | GET /api/engine2/{sid}/evidence | — | — | tech-2 |
| R-234 | Courses and electives priced in data | P1 | data first | not built | — | — | — | tech-2 |
| R-235 | Graph-first retrieval | P1 | retrieval | not built | GET /api/ground/events; POST /api/ground | map: Grounding; POST /api/ground: request: GroundIn | — | tech-1 |
| R-236 | The frontier in the student block | P1 | retrieval | not built | — | — | — | tech-lead |
| R-237 | No graph, no claim | P1 | retrieval | not built | — | — | — | tech-lead |
| R-238 | Evals from the graph | P1 | evals | not built | — | — | — | tech-pm |
| R-239 | Memories carry skill ids | P1 | data first | not built | — | — | — | tech-lead |
| R-240 | Generate where the graph hurts | P1 | data first | not built | — | — | — | tech-1 |
| R-241 | Students grow the bank | P1 | data first | not built | — | — | — | product-lead |
| R-242 | Use audits the graph | P1 | data first | not built | — | — | — | tech-pm |
| R-243 | Past-paper marks order an exam sprint | P1 | data first | not built | — | — | — | tech-2 |
| R-244 | Outside practice as a plan step | P1 | data first | not built | POST /api/students/{sid}/outside/{skill} | POST /api/students/{sid}/outside/{skill}: request: OutsideTick | — | tech-2 |
| R-245 | Show its neighbours | P2 | P2 backlog | later | — | — | — | product-lead |
| R-246 | Engine branch A with a shadow | S2 | engine branch A shadow | shadow | GET /api/admin/engine2/shadow | — | admin; studio; todo | tech-2 |
| R-247 | Practice units as states | S1 | practice units as states | not built | GET /api/engine2/{sid}/state | — | — | tech-1 |
| R-248 | Evidence weight in named factors | S1 | evidence weight factors | not built | GET /api/engine2/{sid}/evidence | — | — | tech-2 |
| R-249 | One picker for every intent | S2 | one picker with hard filters | not built | GET /api/engine2/{sid}/next | — | — | tech-2 |
| R-250 | Calibration and percentile | S2 | calibration and percentile | not built | GET /api/engine2/{sid}/state | — | — | tech-2 |
| R-251 | FSRS-6 in shadow | S2 | FSRS-6 in shadow | not built | — | — | — | tech-2 |
| R-252 | Triggers with their inputs logged | S2 | triggers with logged inputs | not built | — | — | — | tech-2 |
| R-253 | Open answers graded 3 times | S3 | open answers graded 3 times | not built | — | — | — | tech-3 |
| R-254 | Plan value score with its factors stored | S2 | plan value score with factors | not built | GET /api/students/{sid}/changes/{version} | — | studio; today-changes; todo | tech-2 |
| R-255 | talk and roleplay lanes | S3 | talk and roleplay lanes | not built | — | — | dock | tech-3 |
| R-256 | Strict schemas for all twelve tools | S1 | strict schemas for twelve tools | not built | — | — | — | tech-3 |
| R-257 | explain_path built by code | S2 | explain_path built by code | not built | — | — | — | tech-3 |
| R-258 | Persona in block 1b | S2 | persona in block 1b | not built | — | — | — | tech-3 |
| R-259 | Claim validator by lexicon and patterns | S2 | claim validator by lexicon | not built | — | — | — | tech-3 |
| R-260 | ground() with logged fallbacks | S2 | ground with logged fallbacks | not built | GET /api/ground/events; POST /api/ground | POST /api/ground: request: GroundIn | studio; todo | tech-3 |
| R-261 | Frontier fuse | S2 | frontier fuse as third RRF list | not built | — | — | — | tech-3 |
| R-262 | Embedding failure is invisible | S1 | embedding failure is invisible | not built | POST /api/ground | POST /api/ground: request: GroundIn | — | tech-1 |
| R-263 | Skill ids on memories filled by code | S2 | skill ids on memories by code | not built | POST /api/students/{sid}/memory | POST /api/students/{sid}/memory: request: MemoryIn | — | tech-3 |
| R-264 | Item family interface | S2 | item family interface | not built | — | — | — | tech-1 |
| R-265 | Distractors carry a diagnosis | S3 | distractors carry a diagnosis | not built | — | — | — | tech-1 |
| R-266 | Gate bars on a planted-fault fixture | S2 | gate bars on planted-fault fixture | not built | — | — | — | tech-pm |
| R-267 | Releases are reproducible | S2 | reproducible releases | not built | — | — | — | tech-1 |
| R-268 | G7 on 6 cells until 29 Nov | S2 | G7 on 6 cells until 29 Nov | not built | — | — | — | tech-1 |
| R-269 | Every model call declares its type | S1 | every model call declares its type | not built | — | — | — | tech-3 |
| R-270 | Circuit breaker and response cache | S2 | circuit breaker and response cache | not built | — | — | — | tech-3 |
| R-271 | Daily token cap per student | S2 | daily token cap per student | not built | — | — | dock; studio; todo | tech-3 |
| R-272 | The egress test covers every call type | P0 | egress test covers every call type | not built | — | — | — | needs phase L ticket |
| R-273 | Degraded-mode suite | S2 | degraded-mode suite | not built | — | — | — | needs phase L ticket |
| R-274 | Cost and latency per call type from traces | S3 | cost and latency per call type | not built | — | — | admin | tech-pm |
| R-275 | One command runs the mechanism map | S3 | one command runs mechanism map | not built | — | — | — | tech-pm |
| R-276 | pass^3 for agent suites | S2 | pass^3 for agent suites | not built | — | — | — | tech-pm |
| R-277 | PPR spike | P2 | PPR spike against fuse | later | — | — | — | tech-1 |
| R-278 | The bank's fast lane | S2 | bank fast lane by 25 Nov | not built | — | — | — | tech-1 |
| R-300 | Memory schema | P1 | plux memory | not built | GET /api/students/{sid}/memory | — | — | tech-lead |
| R-301 | Write policy | P1 | plux memory | not built | POST /api/students/{sid}/memory | POST /api/students/{sid}/memory: request: MemoryIn | — | tech-lead |
| R-302 | Shared, never inferred | P1 | plux memory | not built | — | — | — | tech-lead |
| R-303 | Sensitive needs a tap | P1 | plux memory | not built | POST /api/students/{sid}/memory/{memory_id}/confirm | — | studio; todo | tech-lead |
| R-304 | Forget reaches every copy | P1 | plux memory | not built | DELETE /api/students/{sid}/memory/{memory_id}; POST /api/students/{sid}/memory/forget-all | — | — | tech-lead |
| R-305 | What Plux knows about you | P1 | plux memory | not built | GET /api/students/{sid}/memory/export; PATCH /api/students/{sid}/memory/{memory_id}; POST /api/students/{sid}/memory/forget-all; POST /api/students/{sid}/memory/pause | PATCH /api/students/{sid}/memory/{memory_id}: request: MemoryEdit; POST /api/students/{sid}/memory/pause: request: OnOff | studio; todo | product-lead |
| R-306 | Off the record | P1 | plux memory | not built | — | — | studio; todo | tech-lead |
| R-307 | Due follow-ups | P1 | plux memory | not built | GET /api/students/{sid}/threads | — | — | tech-lead |
| R-308 | KNW-NEVER | P1 | plux memory | not built | — | — | — | tech-lead |
| R-309 | Recall ranking | P1 | plux memory | not built | — | — | — | tech-lead |
| R-310 | Budget split | P1 | plux memory | not built | — | — | — | tech-lead |
| R-311 | Session-start line enters block 4 | P1 | plux memory | not built | — | — | — | tech-lead |
| R-312 | Promises by consent | P1 | plux memory | not built | — | — | — | tech-lead |
| R-313 | Exam pick-up | P1 | plux memory | not built | — | — | studio; todo | tech-lead |
| R-314 | Life events once | P1 | plux memory | not built | — | — | studio; todo | tech-lead |
| R-315 | Semester arc | P1 | plux memory | not built | — | — | — | tech-lead |
| R-316 | Weekly pattern | P1 | plux memory | not built | — | — | — | tech-2 |
| R-317 | Continuity evals E1 to E6 | P1 | plux memory | not built | — | — | — | tech-pm |
| R-340 | Two signals | P1 | interest vs evidence | not built | — | — | map; studio; todo | needs phase L ticket |
| R-341 | Four cases and the probe sprint | P1 | probe sprint and four cases | not built | — | — | — | needs phase L ticket |
| R-342 | Predict, then check | P1 | predict then check | not built | — | — | map; studio; todo | needs phase L ticket |
| R-343 | Override with its cost | P1 | override with cost | not built | — | — | map; studio; todo | needs phase L ticket |
| R-344 | Hidden truth gains | P1 | hidden truth gains | not built | — | — | — | tech-pm |
| R-345 | 3-semester simulator | P1 | 3-semester simulator | not built | — | — | — | tech-pm |
| R-346 | Semester timeline | P1 | semester timeline | not built | — | — | — | needs phase L ticket |
| R-347 | Data quality suite | P1 | data quality suite | not built | — | — | — | tech-pm |
| R-348 | Human-verified sample | P1 | human-verified sample | not built | — | — | — | product-lead |
| R-349 | Minors, open electives, rules and online credit as tables | P1 | minors and rules tables | not built | — | — | — | tech-3 |
| R-350 | sources.csv | P1 | sources.csv | not built | — | — | — | tech-3 |
| R-351 | Embeddings at 768 | P1 | 768 embeddings | not built | — | — | — | tech-1 |
| R-352 | linux/arm64 images | P1 | arm64 images | not built | — | — | — | tech-3 |
| R-353 | Quantitative survey | P1 | quantitative survey | not built | — | — | — | product-lead |
| R-354 | The 35 skills anchored | P1 | 35 skills anchored | not built | — | — | — | tech-1 |
| R-355 | Studio | P1 | Studio in Arena | not built | — | — | arena-studio-room; studio; todo | product-lead |
| R-356 | The grading rule | P1 | grading rule STU-01 to STU-04 | not built | — | — | — | tech-2 |
| R-357 | M12 Fix this screen | P1 | M12 Fix this screen | not built | — | — | — | needs phase L ticket |
| R-358 | M13 Heuristic critique | P1 | M13 heuristic critique | not built | — | — | — | needs phase L ticket |
| R-359 | M15 Design for an agent (AX) | P1 | M15 design for an agent | not built | — | — | — | tech-lead |
| R-360 | M16 Numbers case | P1 | M16 numbers case | not built | — | — | — | needs phase L ticket |
| R-361 | M17 Customer interview | P1 | M17 customer interview | not built | — | — | — | needs phase L ticket |
| R-362 | M18 Decision cases | P1 | M18 decision cases and M19 panel | not built | — | — | — | needs phase L ticket |
| R-363 | Quant goal | P1 | quant goal | not built | GET /api/students/{sid}/mock/quant; GET /api/students/{sid}/mock/quant/{form_id}; POST /api/students/{sid}/mock/quant/{form_id}; POST /api/students/{sid}/mock/quant/{form_id}/action | POST /api/students/{sid}/mock/quant/{form_id}/action: request: Quote, prototype__api__quant_mock__Answer | — | tech-1 |
| R-364 | M20 Market-making game | P1 | M20 market-making game | not built | — | — | — | needs phase L ticket |
| R-365 | Designer goal deep | P1 | designer goal deep | not built | — | — | — | tech-1 |
| R-366 | Founder goal deep | P1 | founder goal deep | not built | — | — | — | tech-1 |
| R-367 | UPSC strong | P1 | UPSC strong | not built | — | — | — | tech-1 |
| R-368 | GATE route deep and MS strong | P1 | GATE route deep and MS strong | not built | GET /api/students/{sid}/mock/gate; GET /api/students/{sid}/mock/gate/{form_id}; POST /api/students/{sid}/mock/gate/{form_id}; POST /api/students/{sid}/mock/gate/{form_id}/submit; PUT /api/students/{sid}/mock/gate/{form_id}/answers/{position} | POST /api/students/{sid}/mock/gate/{form_id}/submit: request: AttemptRef; PUT /api/students/{sid}/mock/gate/{form_id}/answers/{position}: request: prototype__api__gate_mock__Answer | studio; todo | tech-1 |
| R-369 | Campus data anonymised | P1 | campus data anonymised | not built | — | — | — | tech-3 |
| R-370 | Human labels for the κ gates | P1 | human labels for kappa gates | not built | — | — | — | product-lead |
| R-371 | Outside evidence with a viva | P1 | outside evidence with viva | not built | POST /api/students/{sid}/outside/{skill}; POST /api/students/{sid}/outside/{skill}/check; POST /api/students/{sid}/outside/{skill}/check/answer | POST /api/students/{sid}/outside/{skill}: request: OutsideTick; POST /api/students/{sid}/outside/{skill}/check: 200: CompletedCheck, IssuedCheck, UnavailableCheck; POST /api/students/{sid}/outside/{skill}/check/answer: request: prototype__api__outside__CheckAnswer; 200: CheckResult | studio; todo | tech-2 |
| R-372 | Studio evals | P1 | Studio evals | not built | — | — | — | tech-pm |
| R-373 | The PS's own examples as seed profiles and eval cases | P1 | PS examples as seed profiles | not built | — | — | — | tech-pm |
| R-374 | Boots and browses with no key or a wrong key | P1 | boots with no key | not built | — | — | studio; todo | tech-3 |
| R-375 | LiteLLM drop_params=True | P1 | LiteLLM drop_params and cost lookups | not built | — | — | — | tech-lead |
| R-376 | Only the UI and Adminer ports published | P1 | ports and compose rules | not built | — | — | — | tech-3 |
| R-377 | The submission excludes the agent layer | P1 | submission excludes agent layer | not built | — | — | — | tech-3 |
| R-378 | Every deep-goal card maps to sources | P1 | deep-goal source map | not built | — | — | — | tech-3 |

## 3. Routes served and feature use

| Method | Path | Request / 200 schemas | Features |
| --- | --- | --- | --- |
| DELETE | /api/admin/time/scenarios/{sid} | — | — |
| DELETE | /api/students/{sid}/memory/{memory_id} | — | R-304 |
| GET | /api/admin/attention | — | — |
| GET | /api/admin/checks | — | — |
| GET | /api/admin/cost | — | — |
| GET | /api/admin/course-changes | — | — |
| GET | /api/admin/course-changes/examples | — | — |
| GET | /api/admin/course-changes/export | — | — |
| GET | /api/admin/course-changes/lab | — | — |
| GET | /api/admin/coverage | — | R-027 |
| GET | /api/admin/coverage.csv | — | R-027 |
| GET | /api/admin/digest/cohort | — | — |
| GET | /api/admin/digest/scenario/{scenario_id} | — | — |
| GET | /api/admin/digest/student/{sid} | — | — |
| GET | /api/admin/edits | — | — |
| GET | /api/admin/feed | — | — |
| GET | /api/admin/feedback | — | — |
| GET | /api/admin/flags | — | R-134 |
| GET | /api/admin/journey/{sid} | — | — |
| GET | /api/admin/lab/calls | — | — |
| GET | /api/admin/lab/course-topics | — | — |
| GET | /api/admin/lab/goals | — | — |
| GET | /api/admin/lab/last-call | — | — |
| GET | /api/admin/lab/passages | — | — |
| GET | /api/admin/lab/plan | — | — |
| GET | /api/admin/lab/plan-diff | — | R-053 |
| GET | /api/admin/lab/students | — | — |
| GET | /api/admin/lab/tools | — | — |
| GET | /api/admin/live/{sid} | — | — |
| GET | /api/admin/lookup/courses | — | — |
| GET | /api/admin/lookup/question/{qid} | — | — |
| GET | /api/admin/lookup/questions | — | — |
| GET | /api/admin/onboarding | — | — |
| GET | /api/admin/overview | — | — |
| GET | /api/admin/patterns | — | — |
| GET | /api/admin/patterns/{sid} | — | — |
| GET | /api/admin/plan-log-stats | — | — |
| GET | /api/admin/situations | — | — |
| GET | /api/admin/status | — | — |
| GET | /api/admin/students | — | — |
| GET | /api/admin/students/{sid}/conversation | — | — |
| GET | /api/admin/students/{sid}/turns | — | — |
| GET | /api/admin/students/{sid}/turns/{turn_id}/calls/{call_id} | — | — |
| GET | /api/admin/time/personas | — | — |
| GET | /api/admin/time/presets | — | R-053 |
| GET | /api/admin/time/scenarios | — | — |
| GET | /api/admin/time/scenarios/{sid} | — | — |
| GET | /api/engine2/{sid}/fit-band | — | R-022 |
| GET | /api/engine2/{sid}/plan-or-blocked | — | — |
| GET | /api/goals | — | — |
| GET | /api/ground/events | — | R-235; R-260 |
| GET | /api/health | — | — |
| GET | /api/howtos | — | — |
| GET | /api/howtos/{guide_id} | — | — |
| GET | /api/models | — | R-046 |
| GET | /api/onboarding/options | — | — |
| GET | /api/onboarding/{draft_id} | — | — |
| GET | /api/onboarding/{draft_id}/say | — | — |
| GET | /api/speech/config | — | — |
| GET | /api/speech/say | — | — |
| GET | /api/speech/tts | — | — |
| GET | /api/students | — | — |
| GET | /api/students/{sid}/blocks/{topic} | — | — |
| GET | /api/students/{sid}/changes/{version} | — | R-007; R-189; R-254 |
| GET | /api/students/{sid}/changes/{version}/explanation | — | R-014 |
| GET | /api/students/{sid}/conversation | — | — |
| GET | /api/students/{sid}/gaps | — | — |
| GET | /api/students/{sid}/habits | — | — |
| GET | /api/students/{sid}/history | — | R-189 |
| GET | /api/students/{sid}/memory | — | R-300 |
| GET | /api/students/{sid}/memory/export | — | R-305 |
| GET | /api/students/{sid}/mock | — | R-028; R-105 |
| GET | /api/students/{sid}/mock/gate | — | R-368 |
| GET | /api/students/{sid}/mock/gate/{form_id} | — | R-368 |
| GET | /api/students/{sid}/mock/quant | — | R-363 |
| GET | /api/students/{sid}/mock/quant/{form_id} | — | R-363 |
| GET | /api/students/{sid}/model | — | — |
| GET | /api/students/{sid}/nudges | — | R-125 |
| GET | /api/students/{sid}/options | — | — |
| GET | /api/students/{sid}/plan-log | — | — |
| GET | /api/students/{sid}/plan/past | — | — |
| GET | /api/students/{sid}/plan/semester | — | — |
| GET | /api/students/{sid}/plan/week | — | — |
| GET | /api/students/{sid}/progress | — | — |
| GET | /api/students/{sid}/proposals | — | R-182 |
| GET | /api/students/{sid}/ready-next | — | — |
| GET | /api/students/{sid}/speech | — | — |
| GET | /api/students/{sid}/speech/say | — | — |
| GET | /api/students/{sid}/speech/tts | — | — |
| GET | /api/students/{sid}/threads | — | R-307 |
| GET | /api/students/{sid}/today | — | R-227 |
| GET | /api/threads/{tid} | — | — |
| GET | /api/topics/{skill_id}/past-papers | — | R-165; R-191; R-199 |
| GET | /engine2/shadow | — | — |
| GET | /engine2/{sid}/evidence | — | — |
| GET | /engine2/{sid}/levels | — | — |
| GET | /engine2/{sid}/next | — | — |
| GET | /engine2/{sid}/state | — | — |
| PATCH | /api/admin/edit/course/{code} | request: CourseEdit | R-007 |
| PATCH | /api/admin/edit/question/{qid} | request: QuestionEdit | — |
| PATCH | /api/admin/edit/record/{sid} | request: RecordEdit | — |
| PATCH | /api/admin/edit/student/{sid} | request: ProfileEdit | R-007 |
| PATCH | /api/admin/students/{sid}/memory/{memory_id} | request: MemoryEdit | — |
| PATCH | /api/onboarding/{draft_id} | request: Step | — |
| PATCH | /api/students/{sid}/memory/{memory_id} | request: MemoryEdit | R-305 |
| POST | /api/admin/checks/run | — | R-131 |
| POST | /api/admin/course-changes/apply | request: ChangeSet | — |
| POST | /api/admin/course-changes/draft | request: DraftIn | — |
| POST | /api/admin/course-changes/preview | request: ChangeSet | — |
| POST | /api/admin/course-changes/replay | — | — |
| POST | /api/admin/course-changes/unmapped/{topic_id}/review | — | — |
| POST | /api/admin/course-changes/{change_id}/revert | — | — |
| POST | /api/admin/edit/score | request: ScoreIn | R-007 |
| POST | /api/admin/flags/{question_id}/clear | — | — |
| POST | /api/admin/journey/{sid}/fast-forward | request: FastForward | R-036 |
| POST | /api/admin/lab/assess | request: AssessIn | — |
| POST | /api/admin/live/{sid} | request: LiveIn | — |
| POST | /api/admin/live/{sid}/undo | — | — |
| POST | /api/admin/reset | — | R-005 |
| POST | /api/admin/score | request: ScoreEdit | — |
| POST | /api/admin/situations/{key}/run | — | — |
| POST | /api/admin/time/compare | request: CompareIn | — |
| POST | /api/admin/time/scenarios | request: ScenarioIn | — |
| POST | /api/admin/twins | — | — |
| POST | /api/engine2/{sid}/levers/{kind} | request: LeverBody | — |
| POST | /api/engine2/{sid}/rapid-fire/answer | request: prototype__api__engine2__loop_router__Answer | R-020 |
| POST | /api/engine2/{sid}/rapid-fire/next | — | R-020 |
| POST | /api/ground | request: GroundIn | R-235; R-260; R-262 |
| POST | /api/items/{item_id}/flag | request: Flag | R-134 |
| POST | /api/items/{item_id}/hint | request: HintReq | R-034; R-154 |
| POST | /api/onboarding | — | R-197 |
| POST | /api/onboarding/{draft_id}/ask | request: GuideAsk | — |
| POST | /api/onboarding/{draft_id}/check/answer | request: prototype__api__onboarding__CheckAnswer | R-020 |
| POST | /api/onboarding/{draft_id}/check/next | — | R-020 |
| POST | /api/onboarding/{draft_id}/check/skip | — | R-020 |
| POST | /api/onboarding/{draft_id}/finish | — | — |
| POST | /api/onboarding/{draft_id}/guide | request: GuideIn | — |
| POST | /api/plux/turn | request: TurnBody | — |
| POST | /api/professor/turn | request: TurnReq | R-107; R-188 |
| POST | /api/professor/turn/stream | request: TurnReq | R-042 |
| POST | /api/sim/{sid}/week | request: Sim | — |
| POST | /api/students/{sid}/blocks/{topic}/answers | request: BlockAnswers | — |
| POST | /api/students/{sid}/board-tap | request: BoardTap | — |
| POST | /api/students/{sid}/changes/{version}/feedback | request: Verdict | — |
| POST | /api/students/{sid}/clock/advance | request: Advance | R-036 |
| POST | /api/students/{sid}/goal | request: GoalReq | R-007 |
| POST | /api/students/{sid}/habits/opt-in | request: OptIn | — |
| POST | /api/students/{sid}/memory | request: MemoryIn | R-263; R-301 |
| POST | /api/students/{sid}/memory/forget-all | — | R-304; R-305 |
| POST | /api/students/{sid}/memory/pause | request: OnOff | R-305 |
| POST | /api/students/{sid}/memory/{memory_id}/confirm | — | R-303 |
| POST | /api/students/{sid}/memory/{memory_id}/pin | request: OnOff | — |
| POST | /api/students/{sid}/memory/{memory_id}/reject | — | — |
| POST | /api/students/{sid}/mock/answers | request: MockAnswers | R-028; R-105 |
| POST | /api/students/{sid}/mock/gate/{form_id} | — | R-368 |
| POST | /api/students/{sid}/mock/gate/{form_id}/submit | request: AttemptRef | R-368 |
| POST | /api/students/{sid}/mock/quant/{form_id} | — | R-363 |
| POST | /api/students/{sid}/mock/quant/{form_id}/action | request: Quote, prototype__api__quant_mock__Answer | R-363 |
| POST | /api/students/{sid}/nudges/{nid}/{status} | — | — |
| POST | /api/students/{sid}/options/choose | request: Choice | — |
| POST | /api/students/{sid}/outside/{skill} | request: OutsideTick | R-152; R-244; R-371 |
| POST | /api/students/{sid}/outside/{skill}/check | 200: CompletedCheck, IssuedCheck, UnavailableCheck | R-152; R-371 |
| POST | /api/students/{sid}/outside/{skill}/check/answer | request: prototype__api__outside__CheckAnswer; 200: CheckResult | R-371 |
| POST | /api/students/{sid}/plan-log/{version}/object | request: ObjectIn | — |
| POST | /api/students/{sid}/plan-log/{version}/put-back | — | — |
| POST | /api/students/{sid}/profile | request: ProfileUpdate | — |
| POST | /api/students/{sid}/proposals/{pid}/approve | — | R-182 |
| POST | /api/students/{sid}/proposals/{pid}/decline | request: DeclineIn | R-182 |
| POST | /api/students/{sid}/reject-course | request: Code | — |
| POST | /api/students/{sid}/sessions | request: SessionIn | — |
| POST | /api/students/{sid}/speech | request: SpeechPrefs | — |
| POST | /api/students/{sid}/speech/spoken-upto | request: SpokenUpto | R-102 |
| POST | /api/students/{sid}/threads | request: ThreadOpen | — |
| POST | /api/students/{sid}/voice/pending/{pid}/cancel | — | — |
| POST | /api/students/{sid}/voice/pending/{pid}/confirm | — | R-103 |
| POST | /api/threads/{tid}/asides/{turn_id}/save | — | R-188 |
| POST | /api/threads/{tid}/close | request: ThreadClose | — |
| POST | /api/threads/{tid}/compact | request: Compact | — |
| PUT | /api/students/{sid}/mock/gate/{form_id}/answers/{position} | request: prototype__api__gate_mock__Answer | R-368 |

### Served routes with no mapped feature

| Method | Path |
| --- | --- |
| DELETE | /api/admin/time/scenarios/{sid} |
| GET | /api/admin/attention |
| GET | /api/admin/checks |
| GET | /api/admin/cost |
| GET | /api/admin/course-changes |
| GET | /api/admin/course-changes/examples |
| GET | /api/admin/course-changes/export |
| GET | /api/admin/course-changes/lab |
| GET | /api/admin/digest/cohort |
| GET | /api/admin/digest/scenario/{scenario_id} |
| GET | /api/admin/digest/student/{sid} |
| GET | /api/admin/edits |
| GET | /api/admin/feed |
| GET | /api/admin/feedback |
| GET | /api/admin/journey/{sid} |
| GET | /api/admin/lab/calls |
| GET | /api/admin/lab/course-topics |
| GET | /api/admin/lab/goals |
| GET | /api/admin/lab/last-call |
| GET | /api/admin/lab/passages |
| GET | /api/admin/lab/plan |
| GET | /api/admin/lab/students |
| GET | /api/admin/lab/tools |
| GET | /api/admin/live/{sid} |
| GET | /api/admin/lookup/courses |
| GET | /api/admin/lookup/question/{qid} |
| GET | /api/admin/lookup/questions |
| GET | /api/admin/onboarding |
| GET | /api/admin/overview |
| GET | /api/admin/patterns |
| GET | /api/admin/patterns/{sid} |
| GET | /api/admin/plan-log-stats |
| GET | /api/admin/situations |
| GET | /api/admin/status |
| GET | /api/admin/students |
| GET | /api/admin/students/{sid}/conversation |
| GET | /api/admin/students/{sid}/turns |
| GET | /api/admin/students/{sid}/turns/{turn_id}/calls/{call_id} |
| GET | /api/admin/time/personas |
| GET | /api/admin/time/scenarios |
| GET | /api/admin/time/scenarios/{sid} |
| GET | /api/engine2/{sid}/plan-or-blocked |
| GET | /api/goals |
| GET | /api/health |
| GET | /api/howtos |
| GET | /api/howtos/{guide_id} |
| GET | /api/onboarding/options |
| GET | /api/onboarding/{draft_id} |
| GET | /api/onboarding/{draft_id}/say |
| GET | /api/speech/config |
| GET | /api/speech/say |
| GET | /api/speech/tts |
| GET | /api/students |
| GET | /api/students/{sid}/blocks/{topic} |
| GET | /api/students/{sid}/conversation |
| GET | /api/students/{sid}/gaps |
| GET | /api/students/{sid}/habits |
| GET | /api/students/{sid}/model |
| GET | /api/students/{sid}/options |
| GET | /api/students/{sid}/plan-log |
| GET | /api/students/{sid}/plan/past |
| GET | /api/students/{sid}/plan/semester |
| GET | /api/students/{sid}/plan/week |
| GET | /api/students/{sid}/progress |
| GET | /api/students/{sid}/ready-next |
| GET | /api/students/{sid}/speech |
| GET | /api/students/{sid}/speech/say |
| GET | /api/students/{sid}/speech/tts |
| GET | /api/threads/{tid} |
| GET | /engine2/shadow |
| GET | /engine2/{sid}/evidence |
| GET | /engine2/{sid}/levels |
| GET | /engine2/{sid}/next |
| GET | /engine2/{sid}/state |
| PATCH | /api/admin/edit/question/{qid} |
| PATCH | /api/admin/edit/record/{sid} |
| PATCH | /api/admin/students/{sid}/memory/{memory_id} |
| PATCH | /api/onboarding/{draft_id} |
| POST | /api/admin/course-changes/apply |
| POST | /api/admin/course-changes/draft |
| POST | /api/admin/course-changes/preview |
| POST | /api/admin/course-changes/replay |
| POST | /api/admin/course-changes/unmapped/{topic_id}/review |
| POST | /api/admin/course-changes/{change_id}/revert |
| POST | /api/admin/flags/{question_id}/clear |
| POST | /api/admin/lab/assess |
| POST | /api/admin/live/{sid} |
| POST | /api/admin/live/{sid}/undo |
| POST | /api/admin/score |
| POST | /api/admin/situations/{key}/run |
| POST | /api/admin/time/compare |
| POST | /api/admin/time/scenarios |
| POST | /api/admin/twins |
| POST | /api/engine2/{sid}/levers/{kind} |
| POST | /api/onboarding/{draft_id}/ask |
| POST | /api/onboarding/{draft_id}/finish |
| POST | /api/onboarding/{draft_id}/guide |
| POST | /api/plux/turn |
| POST | /api/sim/{sid}/week |
| POST | /api/students/{sid}/blocks/{topic}/answers |
| POST | /api/students/{sid}/board-tap |
| POST | /api/students/{sid}/changes/{version}/feedback |
| POST | /api/students/{sid}/habits/opt-in |
| POST | /api/students/{sid}/memory/{memory_id}/pin |
| POST | /api/students/{sid}/memory/{memory_id}/reject |
| POST | /api/students/{sid}/nudges/{nid}/{status} |
| POST | /api/students/{sid}/options/choose |
| POST | /api/students/{sid}/plan-log/{version}/object |
| POST | /api/students/{sid}/plan-log/{version}/put-back |
| POST | /api/students/{sid}/profile |
| POST | /api/students/{sid}/reject-course |
| POST | /api/students/{sid}/sessions |
| POST | /api/students/{sid}/speech |
| POST | /api/students/{sid}/threads |
| POST | /api/students/{sid}/voice/pending/{pid}/cancel |
| POST | /api/threads/{tid}/close |
| POST | /api/threads/{tid}/compact |

## 4. Screens

| Screen | Title | Calls API | Rows it maps to |
| --- | --- | --- | --- |
| admin | Admin | no | R-025; R-026; R-027; R-036; R-039; R-050; R-051; R-052; R-053; R-173; R-246; R-274 |
| arena | Arena | no | R-034; R-127; R-130 |
| arena-studio-room | Arena studio rooms | no | R-151; R-159; R-355 |
| board | Board | no | R-043; R-044; R-139 |
| cards-review | Cards review (studio, dev) | no | R-194 |
| changes-tray | Changes tray (TopBar) | no | R-189 |
| check-sheet | Check sheet | no | R-023; R-031 |
| dev | Card art (dev) | no | R-045 |
| dock | Agent dock reply | no | R-011; R-012; R-040; R-041; R-042; R-188; R-255; R-271 |
| fork | Fork | no | R-196 |
| landing | Landing | no | R-197 |
| lessons | Lessons (alias of board) | no | R-139 |
| map | Plan | no | R-022; R-126; R-142; R-199; R-207; R-225; R-340; R-342; R-343 |
| notebook | Notebook | no | R-179; R-185; R-186 |
| open-card-pack | Card pack and open card | no | R-194 |
| plan-trail | Trail and plan views (Map) | no | R-037 |
| proven-reveal | Proven reveal | no | R-024 |
| rewards | Rewards (You > stamps) | no | R-194 |
| studio | Studio | no | R-007; R-011; R-012; R-014; R-020; R-021; R-022; R-023; R-024; R-025; R-027; R-028; R-031; R-032; R-033; R-034; R-035; R-036; R-037; R-038; R-039; R-041; R-042; R-043; R-044; R-045; R-046; R-048; R-053; R-101; R-104; R-105; R-106; R-107; R-110; R-120; R-122; R-125; R-127; R-130; R-139; R-140; R-142; R-143; R-150; R-151; R-156; R-157; R-159; R-160; R-161; R-162; R-165; R-178; R-181; R-182; R-184; R-185; R-186; R-188; R-189; R-190; R-192; R-194; R-195; R-196; R-197; R-199; R-207; R-220; R-221; R-223; R-224; R-225; R-227; R-229; R-246; R-254; R-260; R-271; R-303; R-305; R-306; R-313; R-314; R-340; R-342; R-343; R-355; R-368; R-371; R-374 |
| today | Home | no | R-032 |
| today-cards | Cards collection (#today/cards) | no | R-194 |
| today-changes | Changes (#today/changes) | no | R-014; R-254 |
| today-coming | Coming up (#today/coming) | no | R-220 |
| today-deck | Daily deck (#today/deck) | no | R-032 |
| today-packs | Packs (#today/packs) | no | R-194 |
| today-todos | To-dos (#today/todos) | no | R-038 |
| today-week | Week reckoning (#today/week) | no | R-195 |
| todo | To design | no | R-007; R-011; R-012; R-014; R-020; R-021; R-022; R-023; R-024; R-025; R-027; R-028; R-031; R-032; R-033; R-034; R-035; R-036; R-037; R-038; R-039; R-041; R-042; R-043; R-044; R-045; R-046; R-048; R-053; R-101; R-104; R-105; R-106; R-107; R-110; R-120; R-122; R-125; R-127; R-130; R-139; R-140; R-142; R-143; R-150; R-151; R-156; R-157; R-159; R-160; R-161; R-162; R-165; R-178; R-181; R-182; R-184; R-185; R-186; R-188; R-189; R-190; R-192; R-194; R-195; R-196; R-197; R-199; R-207; R-220; R-221; R-223; R-224; R-225; R-227; R-229; R-246; R-254; R-260; R-271; R-303; R-305; R-306; R-313; R-314; R-340; R-342; R-343; R-355; R-368; R-371; R-374 |
| unsure | Unsure talk and when-then (onboarding) | no | R-021 |
| voice-pick | Voice picker (You) | no | R-046; R-101 |
| welcome | Onboarding | no | R-020 |
| you | You | no | R-033; R-046; R-127 |

## 5. Gaps

### needs phase L ticket

| R-ID | Status | Routes | Routes not in OpenAPI | Note |
| --- | --- | --- | --- | --- |
| R-272 | not built | — | — | no route by nature; CI test; stream 7 owner not in inputs |
| R-273 | not built | — | — | no route by nature; stream 7 owner not in inputs |
| R-340 | not built | — | — | unverified: no two-signal view on base; engine2 levels exist |
| R-341 | not built | — | — | no route for four cases or probe sprint seen |
| R-342 | not built | — | — | no prediction log route seen on base |
| R-343 | not built | — | — | plan-log object route exists; cost statement unverified |
| R-346 | not built | — | — | student plan/semester route exists; admin timeline not seen |
| R-357 | not built | — | — | no planted-flaw eval route seen on base |
| R-358 | not built | — | — | no critique route seen on base |
| R-360 | not built | — | — | no numbers-case route seen on base |
| R-361 | not built | — | — | interview scoring route not seen on base |
| R-362 | not built | — | — | no decision-case route seen on base |
| R-364 | not built | — | — | no game route seen; determinism unverified |

### product-lead

| R-ID | Status | Routes | Routes not in OpenAPI | Note |
| --- | --- | --- | --- | --- |
| R-009 | not built | — | — | no route; scope check and partial plan unverified |
| R-021 | not built | — | — | unverified; test-out route not seen |
| R-037 | not built | — | — | frontend trail; no route; order and cup unverified |
| R-043 | not built | — | — | frontend scenes; no route; lint unverified |
| R-044 | not built | — | — | no route; pointer timing unverified |
| R-054 | not built | — | — | no route by nature; README and video unverified |
| R-124 | not built | — | — | Study with five students; no route by nature; result unverified |
| R-127 | not built | — | — | No served route implements this; unverified |
| R-140 | not built | — | — | No served route implements this; unverified |
| R-151 | not built | — | — | No served route implements this; unverified |
| R-154 | not built | POST /api/items/{item_id}/hint | — | Hint route served; points cost unverified |
| R-156 | not built | — | — | No served route implements this; unverified |
| R-157 | not built | — | — | No served route implements this; unverified |
| R-158 | not built | — | — | no route by nature; copy lint not served |
| R-159 | not built | — | — | No served route implements this; unverified |
| R-160 | not built | — | — | Onboarding served; when-then step unverified |
| R-162 | not built | — | — | no route by nature; .ics export is in-app |
| R-178 | not built | — | — | Notebook screen only; no notebook route |
| R-179 | not built | — | — | No notebook route; block lint unverified |
| R-180 | not built | — | — | No notebook route; code sorting unverified |
| R-181 | not built | — | — | No served route implements this; unverified |
| R-184 | not built | — | — | no route by nature; local download |
| R-187 | not built | — | — | Frontend rail; no route by nature |
| R-188 | not built | POST /api/professor/turn; POST /api/threads/{tid}/asides/{turn_id}/save | — | Asides saved; dock reads the page unverified |
| R-189 | not built | GET /api/students/{sid}/changes/{version}; GET /api/students/{sid}/history | — | Change routes served; tray and undo unverified |
| R-190 | not built | — | — | No served route implements this; unverified |
| R-196 | not built | — | — | No served route implements this; unverified |
| R-197 | not built | POST /api/onboarding | — | Onboarding served; first-minute order unverified |
| R-202 | later | — | — | P2; not scheduled |
| R-206 | later | — | — | P2; not scheduled |
| R-207 | later | — | — | P2; not scheduled |
| R-208 | later | — | — | P2; not scheduled |
| R-209 | later | — | — | P2; not scheduled |
| R-216 | later | — | — | Superseded by R-196; P2 row, no route |
| R-217 | later | — | — | P2; not scheduled |
| R-218 | later | — | — | Folded into R-184 (P1); no separate route |
| R-220 | not built | — | — | no route by nature; .ics in-app |
| R-221 | not built | — | — | No served route implements this; unverified |
| R-222 | not built | — | — | No served route implements this; unverified |
| R-223 | later | — | — | P2; not scheduled |
| R-224 | later | — | — | P2; not scheduled |
| R-226 | later | — | — | P2; not scheduled |
| R-227 | not built | GET /api/students/{sid}/today | — | Today served; one-number rule unverified |
| R-228 | not built | — | — | No served route implements this; unverified |
| R-229 | not built | — | — | No served route implements this; unverified |
| R-241 | not built | — | — | No served route implements this; unverified |
| R-245 | later | — | — | P2; not scheduled |
| R-305 | not built | GET /api/students/{sid}/memory/export; PATCH /api/students/{sid}/memory/{memory_id}; POST /api/students/{sid}/memory/forget-all; POST /api/students/{sid}/memory/pause | — | Edit, pause and forget served; source lines unverified |
| R-348 | not built | — | — | no route by nature; labels not seen |
| R-353 | not built | — | — | no route by nature; survey summary unverified |
| R-355 | not built | — | — | StudioRooms code exists; offline seeded tasks unverified |
| R-370 | not built | — | — | no route by nature; labels not seen |

### tech-1

| R-ID | Status | Routes | Routes not in OpenAPI | Note |
| --- | --- | --- | --- | --- |
| R-026 | not built | — | — | no route found; status filter unverified |
| R-027 | not built | GET /api/admin/coverage; GET /api/admin/coverage.csv | — | grid served; PRD gives 55% and 42% today |
| R-039 | not built | — | — | admin filter and student exclusion unverified |
| R-047 | not built | — | — | no route; release report unverified |
| R-130 | not built | — | — | Unit view not served; unverified |
| R-131 | not built | POST /api/admin/checks/run | — | Admin checks run served; G1 to G7 release report unverified |
| R-132 | not built | — | — | No served route implements this; unverified |
| R-133 | not built | — | — | No served route implements this; unverified |
| R-134 | not built | GET /api/admin/flags; POST /api/items/{item_id}/flag | — | Flag and review list served; quarantine rule unverified |
| R-135 | not built | — | — | Blocked on Q-DATA; no route |
| R-165 | not built | GET /api/topics/{skill_id}/past-papers | — | Past-paper list served; format labels unverified |
| R-167 | not built | — | — | No served route implements this; unverified |
| R-191 | not built | GET /api/topics/{skill_id}/past-papers | — | Past-paper list served; card count and tag spot check unverified |
| R-199 | not built | GET /api/topics/{skill_id}/past-papers | — | Past-paper list served; top-5 spike unverified |
| R-201 | later | — | — | Superseded by R-363 (P1, 2026-11-29); R-363 not in this register |
| R-210 | later | — | — | P2; not scheduled |
| R-211 | later | — | — | P2; not scheduled |
| R-214 | later | — | — | P2; not scheduled |
| R-215 | later | — | — | P2; not scheduled |
| R-219 | later | — | — | P2; not scheduled |
| R-230 | not built | — | — | no route by nature; data check sheet |
| R-235 | not built | GET /api/ground/events; POST /api/ground | — | Graph-first ranking and fallback log served; recall bar unverified |
| R-240 | not built | — | — | No served route implements this; unverified |
| R-247 | not built | GET /api/engine2/{sid}/state | GET /api/engine2/{sid}/state | state route served; Q-UNIT and unit hashing unverified |
| R-262 | not built | POST /api/ground | — | word-only fallback field exists; retrieval bars unverified |
| R-264 | not built | — | — | no route by nature; bank pipeline unverified |
| R-265 | not built | — | — | no route by nature; unverified |
| R-267 | not built | — | — | no route by nature; unverified |
| R-268 | not built | — | — | no route by nature; cell cut is a proposal |
| R-277 | later | — | — | P2 spike; no route by nature |
| R-278 | not built | — | — | no route by nature; 25 Nov release report unverified |
| R-351 | not built | — | — | no route by nature; re-embed and bake-off unverified |
| R-354 | not built | — | — | no route by nature; anchor list unverified |
| R-363 | not built | GET /api/students/{sid}/mock/quant; GET /api/students/{sid}/mock/quant/{form_id}; POST /api/students/{sid}/mock/quant/{form_id}; POST /api/students/{sid}/mock/quant/{form_id}/action | — | partial: quant mock served; goal node and families unverified |
| R-365 | not built | — | — | no route by nature; KG-02 readiness unverified |
| R-366 | not built | — | — | no route by nature; KG-02 readiness unverified |
| R-367 | not built | — | — | no UPSC mock scoring route seen on base |
| R-368 | not built | GET /api/students/{sid}/mock/gate; GET /api/students/{sid}/mock/gate/{form_id}; POST /api/students/{sid}/mock/gate/{form_id}; POST /api/students/{sid}/mock/gate/{form_id}/submit; PUT /api/students/{sid}/mock/gate/{form_id}/answers/{position} | — | partial: GATE mock served; GRE, SOP, faculty match missing |

### tech-2

| R-ID | Status | Routes | Routes not in OpenAPI | Note |
| --- | --- | --- | --- | --- |
| R-013 | not built | — | — | no route by nature; evals not confirmed |
| R-023 | not built | GET /api/engine2/{sid}/levels | GET /api/engine2/{sid}/levels | levels route served; 2-item gate unverified |
| R-024 | built | GET /api/engine2/{sid}/levels | GET /api/engine2/{sid}/levels | level names and card copy unverified |
| R-025 | shadow | GET /api/admin/engine2/shadow | GET /api/admin/engine2/shadow | fast-K rule in shadow; shipping rule unverified |
| R-029 | not built | — | — | no route found; clock advance exists, trigger unverified |
| R-030 | not built | — | — | no route found; event fields unverified |
| R-031 | not built | — | — | proposed: POST /api/students/{sid}/blocks/{topic}/answers |
| R-032 | not built | — | — | unverified; today route may serve deck |
| R-033 | not built | — | — | no route found; You screen unverified |
| R-035 | not built | — | — | no route found; freeze rules unverified |
| R-048 | not built | — | — | no route found; resume logic unverified |
| R-106 | not built | — | — | Blueprint routing not served; unverified |
| R-122 | not built | — | — | No served route implements this; unverified |
| R-136 | shadow | GET /api/engine2/{sid}/next | GET /api/engine2/{sid}/next | Shadow picker only; intent targets unverified |
| R-137 | not built | — | — | No served route implements this; unverified |
| R-138 | not built | — | — | No served route implements this; unverified |
| R-141 | not built | — | — | No served route implements this; unverified |
| R-142 | not built | — | — | No served route implements this; unverified |
| R-143 | not built | — | — | No served route implements this; unverified |
| R-150 | not built | — | — | No served route implements this; unverified |
| R-152 | not built | POST /api/students/{sid}/outside/{skill}; POST /api/students/{sid}/outside/{skill}/check | — | Outside tick and check served; weak-evidence rule unverified |
| R-153 | not built | — | — | No served route implements this; unverified |
| R-155 | not built | — | — | No served route implements this; unverified |
| R-161 | not built | — | — | No served route implements this; unverified |
| R-166 | not built | — | — | No served route implements this; unverified |
| R-183 | not built | — | — | No served route implements this; unverified |
| R-185 | not built | — | — | Engine tests only; no route; unverified |
| R-192 | not built | — | — | No served route implements this; unverified |
| R-194 | not built | — | — | No served route implements this; unverified |
| R-195 | not built | — | — | No served route implements this; unverified |
| R-203 | later | — | — | P2; not scheduled |
| R-204 | later | — | — | P2; not scheduled |
| R-205 | later | — | — | Folded into the How much today control (LOOP-25) |
| R-212 | later | — | — | P2; not scheduled |
| R-213 | later | — | — | P2; not scheduled |
| R-225 | later | — | — | P2; not scheduled |
| R-231 | not built | — | — | explain_path back not served; unverified |
| R-232 | not built | — | — | No served route implements this; unverified |
| R-233 | not built | GET /api/engine2/{sid}/evidence | GET /api/engine2/{sid}/evidence | Evidence route served; per-skill weights unverified |
| R-234 | not built | — | — | No served route implements this; unverified |
| R-243 | not built | — | — | No served route implements this; unverified |
| R-244 | not built | POST /api/students/{sid}/outside/{skill} | — | Outside tick served; plan step and proof rule unverified |
| R-246 | shadow | GET /api/admin/engine2/shadow | GET /api/admin/engine2/shadow | shadow verdicts served; switch and e12 arm d not built |
| R-248 | not built | GET /api/engine2/{sid}/evidence | GET /api/engine2/{sid}/evidence | evidence route served; weight factors unverified |
| R-249 | not built | GET /api/engine2/{sid}/next | GET /api/engine2/{sid}/next | picker route is shadow-tagged; filters and tie-break unverified |
| R-250 | not built | GET /api/engine2/{sid}/state | GET /api/engine2/{sid}/state | state carries calibration; nightly batch and percentile unverified |
| R-251 | not built | — | — | no FSRS route on the base; unverified |
| R-252 | not built | — | — | no trigger log route on the base; unverified |
| R-254 | not built | GET /api/students/{sid}/changes/{version} | — | change cards served; factor naming unverified |
| R-316 | not built | — | — | No served route implements this; unverified |
| R-356 | not built | — | — | no route by nature; kappa gate unverified |
| R-371 | not built | POST /api/students/{sid}/outside/{skill}; POST /api/students/{sid}/outside/{skill}/check; POST /api/students/{sid}/outside/{skill}/check/answer | — | partial: outside routes served; viva step unverified |

### tech-3

| R-ID | Status | Routes | Routes not in OpenAPI | Note |
| --- | --- | --- | --- | --- |
| R-001 | not built | — | — | no route by nature; fresh-clone CI job not seen |
| R-002 | not built | — | — | no route by nature; egress test unverified |
| R-003 | not built | — | — | no route by nature; README and .env.example unverified |
| R-004 | not built | — | — | no route by nature; lockfile hash unverified |
| R-125 | not built | GET /api/students/{sid}/nudges | — | Nudges served; nine to-do kinds and seed tables unverified |
| R-253 | not built | — | — | no grading route on the base; unverified |
| R-255 | not built | — | — | proposed: POST /api/plux/turn |
| R-256 | not built | — | — | depends on LLM_v2 W1; schemas unverified |
| R-257 | not built | — | — | no explain_path route; unverified |
| R-258 | not built | — | — | prompt block and cache hit unverified |
| R-259 | not built | — | — | no validator route; unverified |
| R-260 | not built | GET /api/ground/events; POST /api/ground | — | grounding routes served; fallback logs and no-text check unverified |
| R-261 | not built | — | — | no fuse on the base; unverified |
| R-263 | not built | POST /api/students/{sid}/memory | — | memory write served; code-filled skill ids unverified |
| R-269 | not built | — | — | no route by nature; registry test unverified |
| R-270 | not built | — | — | no route by nature; unverified |
| R-271 | not built | — | — | no route by nature; cap and reply line unverified |
| R-349 | not built | — | — | no route by nature; tables unverified |
| R-350 | not built | — | — | no route by nature; file unverified |
| R-352 | not built | — | — | no route by nature; CI arm64 build unverified |
| R-369 | not built | — | — | no route by nature; anonymity check unverified |
| R-374 | not built | — | — | no route by nature; empty-key CI check unverified |
| R-376 | not built | — | — | no route by nature; compose lint unverified |
| R-377 | not built | — | — | no route by nature; snapshot script unverified |
| R-378 | not built | — | — | no route by nature; check_map.py unverified |

### tech-lead

| R-ID | Status | Routes | Routes not in OpenAPI | Note |
| --- | --- | --- | --- | --- |
| R-010 | not built | — | — | unverified; side-question eval not seen |
| R-011 | not built | — | — | unverified; reply rules not confirmed |
| R-012 | not built | — | — | proposed: POST /api/plux/turn; fallback not on base |
| R-014 | not built | GET /api/students/{sid}/changes/{version}/explanation | — | unverified; plain-words grep not run |
| R-038 | not built | — | — | no to-do route found; grounding unverified |
| R-040 | not built | — | — | proposed: POST /api/plux/turn; persona hash not seen |
| R-041 | not built | — | — | proposed: POST /api/plux/turn; abuse set not seen |
| R-045 | not built | — | — | no lesson route found; validation unverified |
| R-100 | not built | — | — | no route by nature; go or no-go in ops/insights unverified |
| R-101 | not built | — | — | proposed: POST /api/plux/voice/stt; speech routes served, cascade unverified |
| R-102 | not built | POST /api/students/{sid}/speech/spoken-upto | — | Stores heard part only; 300 ms stop unverified |
| R-103 | not built | POST /api/students/{sid}/voice/pending/{pid}/confirm | — | Tap route served; yes-never-approves rule unverified |
| R-104 | not built | — | — | Language mirroring not served; unverified |
| R-105 | not built | GET /api/students/{sid}/mock; POST /api/students/{sid}/mock/answers | — | Text mock served; rubric report and voice unverified |
| R-107 | not built | POST /api/professor/turn | — | Role play via professor turn; rubric feedback unverified |
| R-108 | not built | — | — | Viva not served; unverified |
| R-109 | not built | — | — | No served route implements this; unverified |
| R-110 | not built | — | — | No served route implements this; unverified |
| R-120 | not built | — | — | proposed: POST /api/plux/turn; not on the base |
| R-121 | not built | — | — | explain_path tool not served; unverified |
| R-126 | not built | — | — | No served route implements this; unverified |
| R-139 | not built | — | — | No served route implements this; unverified |
| R-163 | not built | — | — | No served route implements this; unverified |
| R-175 | not built | — | — | no route by nature; dev MCP not served |
| R-176 | not built | — | — | Fallback on forced 429 unverified |
| R-177 | not built | — | — | No served route implements this; unverified |
| R-182 | not built | GET /api/students/{sid}/proposals; POST /api/students/{sid}/proposals/{pid}/approve; POST /api/students/{sid}/proposals/{pid}/decline | — | Approve and decline served; notebook kind unverified |
| R-186 | not built | — | — | No served route implements this; unverified |
| R-193 | not built | — | — | explain_path not served; registry count unverified |
| R-198 | not built | — | — | No served route implements this; unverified |
| R-236 | not built | — | — | Frontier block not served; unverified |
| R-237 | not built | — | — | Claim validator not served; unverified |
| R-239 | not built | — | — | No served route implements this; unverified |
| R-300 | not built | GET /api/students/{sid}/memory | — | Memory list served; new schema fields unverified |
| R-301 | not built | POST /api/students/{sid}/memory | — | Memory add served; write policy unverified |
| R-302 | not built | — | — | No served route implements this; unverified |
| R-303 | not built | POST /api/students/{sid}/memory/{memory_id}/confirm | — | Confirm served; Keep chip and Not now unverified |
| R-304 | not built | DELETE /api/students/{sid}/memory/{memory_id}; POST /api/students/{sid}/memory/forget-all | — | Forget routes served; canary across all copies unverified |
| R-306 | not built | — | — | No served route implements this; unverified |
| R-307 | not built | GET /api/students/{sid}/threads | — | Thread list served; lazy pick-up unverified |
| R-308 | not built | — | — | no route by nature; scripted tests not built |
| R-309 | not built | — | — | Recall ranking not served; unverified |
| R-310 | not built | — | — | No served route implements this; unverified |
| R-311 | not built | — | — | No served route implements this; unverified |
| R-312 | not built | — | — | No served route implements this; unverified |
| R-313 | not built | — | — | No served route implements this; unverified |
| R-314 | not built | — | — | No served route implements this; unverified |
| R-315 | not built | — | — | No served route implements this; unverified |
| R-359 | not built | — | — | eval harness; no route by nature; unverified |
| R-375 | not built | — | — | no route by nature; untested tool claims |

### tech-pm

| R-ID | Status | Routes | Routes not in OpenAPI | Note |
| --- | --- | --- | --- | --- |
| R-006 | not built | — | — | no route by nature; 150-student set not confirmed |
| R-008 | not built | — | — | no route by nature; twin-profile test unverified |
| R-050 | not built | — | — | CLI suite; lab routes served, no lever check seen |
| R-051 | not built | — | — | no route by nature; sealing unverified |
| R-052 | not built | — | — | lab routes served; baseline columns unverified |
| R-053 | not built | GET /api/admin/lab/plan-diff; GET /api/admin/time/presets | — | six presets unverified; evals routes only proposed |
| R-123 | not built | — | — | Eval; no route by nature; unverified |
| R-170 | not built | — | — | Shadow verdicts are the closest route; cohorts unverified |
| R-171 | not built | — | — | No served route implements this; unverified |
| R-172 | not built | — | — | proposed: POST /api/admin/evals/run; kappa unverified |
| R-173 | not built | — | — | proposed: POST /api/admin/evals/run; benchmark unverified |
| R-174 | not built | — | — | No served route implements this; unverified |
| R-200 | later | — | — | Moved to R-167 (P1); P2 row kept for history |
| R-238 | not built | — | — | no route by nature; eval suite not built |
| R-242 | not built | — | — | No served route implements this; unverified |
| R-266 | not built | — | — | no route by nature; unverified |
| R-274 | not built | — | — | admin cost route served; per-call-type view unverified |
| R-275 | not built | — | — | no route by nature; unverified |
| R-276 | not built | — | — | proposed: GET /api/admin/evals/runs |
| R-317 | not built | — | — | no route by nature; evals in professor/evals |
| R-344 | not built | — | — | no route by nature; generator fields unverified |
| R-345 | not built | — | — | no route by nature; sim week route covers one week only |
| R-347 | not built | — | — | no route by nature; eval command not seen on base |
| R-372 | not built | — | — | no route by nature; mechanisms eval unverified |
| R-373 | not built | — | — | S1024 admin load unverified; no route by nature |

## 6. Routes that do not exist yet

| Surface | R-IDs | Route | Owner | Note |
| --- | --- | --- | --- | --- |
| Notebook: save a block, versions | R-178;R-179;R-184;R-185;R-186 | none yet (POST /api/students/{sid}/notebook/blocks, GET .../notebook/versions) | tech-lead, needs phase L ticket | No notebook route on the base; /mvp notebook is sample data |
| Studio: rooms, plan to design list | R-151;R-159;R-355 | none yet | product-lead, needs phase L ticket | /mvp studio and todo are design surfaces with no API |
| Board commands: focus tags, lines, generated lessons | R-043;R-044;R-045;R-139 | none yet (board command runtime) | tech-lead, needs phase L ticket | Board command runtime is R-043; contract has no route |
| Arena: practice rooms, reports | R-127;R-130 | none yet; mock routes exist for GATE and Quant only | tech-2, needs phase L ticket | Arena rooms and reports have no route |
| Modality and voice: stt, tts, voice pending | R-100;R-101;R-102;R-103;R-104;R-105;R-106;R-107;R-108 | proposed /api/plux/voice/stt, /api/plux/voice/tts (contract 3.1); base serves speech and voice-pending routes only | tech-lead, speech waits for E14 (T176) | Plux voice routes are proposed, not on the base |
