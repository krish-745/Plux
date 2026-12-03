---
part: 10
title: Decisions and questions
owner: product-lead
read_when: "You need the answer we picked for each open question, the numbers we challenged, the drift we found, and what we still need from the product lead"
---

# 10. Decisions and questions

## 10.1 Decided by the product lead (2026-11-19)

| Decision | Where it lands |
| --- | --- |
| The product and its agent are named **Plux**; Plux has a woman's persona with a full character | `03b-plux.md`; "the Professor" is replaced everywhere in v2 |
| Plux proactively suggests to-dos outside the product, grounded in the graphs, with a strong retrieval design | `04b` Part B; R-038, R-125 |
| The Board's pointer comes from GenUI tool calls with focus tags (`board_clear`, `board_write`, `board_zoom` and more) | `04b` Part A; R-043 to R-045 |
| Appendix A is the floor; add the personas where the alpha is, and name the ICP | `02` §2.7 |
| Backend default: `openrouter/openai/gpt-5.6-terra` (E10). Luna, Terra and Sol remain benchmark cells | `03` §3.12; `06` §6.4 |
| Interview pain points and analysis may be written into prompts and the repo | `01` §1.2 (counts and paraphrase; no names) |
| Every number in the brief is a starting guess to challenge | §10.2 |
| **Notebook** (2026-11-21): save from the Board, questions, mock reviews and side answers into living notebooks per course, goal or mix, kept tidy by Plux and edited by asking her; all three slices (A save and sort, B Plux edits and notes on request, C mistakes and cheat sheet). **P1**, confirmed by the product lead the same day | `03` §3.15; R-178 to R-186 |

| **Proof words** (2026-11-21): the Plan node's four words everywhere (Not started, In progress, Shaky, Proven), each with a code-filled evidence line; "You said so" retired | `03` §3.2 MOD-08; R-190 |
| **Navigation** (2026-11-21): a left rail with Today, Plan, Board, Arena, Notebook and You; the dock everywhere, with Talk as a mode; a changes tray with undo | `03` §3.14 NAV-01 to NAV-06; R-187 to R-189 |
| **Tool ceiling raised to twelve** (2026-11-21): add `start_modality` and `explain_path` | `04` AGT-02; LLM_v2 §2; R-193; design confirmed by the tech lead (Q-TOOLS) |
| **Past papers and the countdown** (2026-11-21): "asked in n of m papers" on cards, and a countdown to real exam dates | `03` §3.16 EXM-01, EXM-02; R-191, R-192 |
| **Board photos parked** (2026-11-21): later, not now | R-219 (P2) |
| **Data first** (2026-11-21): every place has a moment only our graph could produce, for CSE, AI&DS, ME, Econ, Founder and Designer; in the system the graph answers first and the model words it (retrieval, context, tools, validators, memory, engine, question bank, evals); no new tool. The lead delegated the detail ("whatever you feel, put it") and hasn't read it yet; the system rows need the tech lead (Q-DATA-SYS) | `03e` DAT-00 to DAT-10, DSY-01 to DSY-10; `03` MOD-08; R-229 to R-245 |
| **Rewards, comebacks and the first minute** (2026-11-21): one points formula with momentum instead of a streak multiplier, chalk tiers, stamps, a priced shop; weekly streak by default; comebacks with a lapse line per student; the first screen is a question and proof comes before the goal; Plux's tone and moods; "what this paper usually asks"; booking the next session; "what Plux thinks you know" | `03` §3.1, §3.14, §3.16; `03d` §2; `03b` §3.1; `03c` §3; `06`; R-194 to R-199, R-220 to R-228 |
### 10.1b Tech decisions taken under the product lead's delegation (2026-11-21)

The product lead asked for the tech side planned end to end and delegated the detail ("whatever you feel, put it"). Each row below is a working decision so the specs in `04c` to `04g` are buildable; **each still needs the tech lead** (or the named owner), and changing one is cheap until its slice starts.

| Decision | Why | Where | Needs |
| --- | --- | --- | --- |
| The current deterministic engine ships (N5). Prototype 2 is off by default and runs only for the admin shadow lab (F5) | Proof-3 settles D019 (R-025) | `04e` §1; R-246 | Tech lead |
| Unit state beside skill state; with Q-UNIT no, units are single skills | The decision can land late without a rewrite | `04e` §3; R-247 | Tech lead, tech-1 (Q-UNIT) |
| Evidence weight as six named factors, with values for every modality | Makes "why did this move" answerable and every number sweepable | `04e` §4; R-248 | Tech-2 |
| The ladder schedules; FSRS-6 only logs, until 1,000 real reviews favour it | D017 is agreed; a moving average beats FSRS-6 on the open benchmark's log loss | `04e` §8; R-251 | Tech-pm (D017's owner) |
| Twelve strict tool schemas, lanes in code, write tools removed on untrusted turns | Strict mode and non-overlapping descriptions; the real gate is code | `04c` §3, §7; R-256 | Tech lead (Q-TOOLS) |
| `talk` and `roleplay` lanes with code-picked briefs and caps | AGT-01 named them with no tools, budget or ending | `04c` §2; R-255 | Tech lead; product lead for the caps (Q-ROLECAP) |
| Claim validator by lexicon and patterns, no model call | It runs on every sentence in the stream | `04c` §6; R-259 | Tech lead (Q-CLAIM) |
| Frontier fuse as a third RRF list in the app, not a change to `kb/` | No new constant, no stream 4 edit, easy to switch off | `04d` §2; R-261 | Tech-1 (Q-DATA-SYS) |
| Item families as a new path owned by stream 4, run in a sandbox | Keys by code is the only way the bank grows without losing the deterministic loop | `04f` §2; R-264 | Tech-1 (Q-FAMILY) |
| A call registry: every model call declares type, caps, timeout, schema and fallback | One place to audit cost, egress and fallbacks | `04g` §1; R-269 | Tech lead, tech-3 |

### 10.1c Endterm guidelines (2026-11-29)

The organisers' endterm submission guidelines (due 6 Dec) were read against this PRD. The product lead decided the rows below, or delegated them ("do the conflict settlement"). The tech rows still need the tech lead, as in §10.1b.

| Decision | Why | Where | Needs |
| --- | --- | --- | --- |
| **Embeddings at 768 dimensions** (`text-embedding-3-large` through LiteLLM, E10). I-405's numbers were measured at 256 and are re-measured before anyone quotes them | The guidelines name 768 | `04d` §1, §3; `04f` G6; R-351 | Tech lead, tech-1 |
| **linux/arm64** on 8 cores and 32 GB RAM; amd64 also built. Images under 5 GB; **seed data and volumes around 2 GB** (soft limit). Q-5GB is closed | The guidelines name arm64 and the 2 GB soft limit; our docs said amd64 | `04g` §5; R-001; R-352 | Tech-3 |
| **GPT 5.x models with at least 200K context** for every default and benchmark cell; `gpt-6-luna` is replaced; a start-up probe hides models under 200K | The guidelines say evaluation uses GPT 5.x with a 200K minimum | `03` §3.12; `04` LLM-02; R-003 | E10 sets Terra as the backend default (Q-MODEL) |
| **`sources.csv` follows the agreed citation rule** (`constraints.data.institute`). Each row has the document title, section or page, retrieval date, the snapshot's SHA-256, and a locator with the host masked (`<institute-host>/…`). Real URLs stay in the private manifest outside the submission. We ask the organisers whether the masked host is acceptable (Q-HOST) | "Traceable to source" against the rule never to name the institute; the rule already exists, so we don't invent a new one | R-350; `06` DQ-14 | Tech-3 |
| **Skills shown as three tiers**: the ~35 journey cards are "skills" (**frozen**; the product lead may audit them), L2 topics are "modules", L3 are "micro-skills" | The guidelines' words, with no change to storage | `04` KG-07; R-354 | Tech-1 (D018's owners for any level change) |
| **Data quality report with a human-verified sample**, owned by the product lead | Best practice is sampled accuracy with intervals | `06` §6.10; R-347, R-348; T035 | Product lead; tech-pm |
| **Interest vs evidence**: two signals, four cases, a probe sprint, overrides with their cost. No weighted score | No published weight exists, and a weight hides the trade-off | `02` §2.4b; R-340 to R-343 | Tech-2 (engine), tech-lead (copy and agent) |
| **Multi-semester simulation** now: hidden interest, goal events, 3 semesters, a timeline | The rubric's "over multiple semesters"; the guidelines' changing goals | `02` §2.6; `05d` R-344 to R-346; JDG-17 | Tech-pm, tech-2 |
| **Minors, open electives, rules and online credit** are top priority, as data | Appendix A persona 1 and the demo depend on them; there are 0 rows today | `04` KG-08; R-349; T033 | Tech-3, tech-1 |
| **A quantitative survey** beside the 30 interviews | The guidelines want a survey summary; we have 0 responses | `06` §6.8; R-353; T036 | Product lead |
| **Deep goals raised** (later the same day): Quant, Designer (UX, UI, AX), Founder and the GATE route are **targeted** Deep (declared only once KG-02 passes); UPSC and MS abroad go Strong; MBA and consulting get guidance only. Depth now has a written rule | "Go full on"; quant is the most provable goal (answers are numbers; up to ~300 related skills in the seed, 43 with 2 or more answered questions) | `02` §2.3; `03g`; R-355 to R-372 | Each stream owner |
| **ICP changed** (confirmed by the product lead): the mismatched student; the CS placement student becomes the control case | Every team builds for the CS placement student; the mismatch case is where only we can help | `02` §2.7 | Product lead |
| **Studio** for open work, inside Arena. Start with planted flaws and hidden facts | Code marks open answers. The model gives feedback after the score is set. Feedback-only rubric work stays Practised (`10b` P2; E8, M1) | `03g` §1, §2 | Tech lead, design |
| **Campus data collected and anonymised**: faculty, incubation cell, clubs, events | Appendix A personas 2 and 4 need them; neutral labels keep anonymity | `04` KG-09; `03g` §5; R-369 | Tech-3, tech-1 |
| **Brain-session review folded in**: endterm gotchas in `docs/ps-checklist.md` | Cheap, judge-visible fixes | R-373 to R-377 | Tech-3, tech-lead |
| **Deep-goal source map**: every card mapped to sources and generation specs; collect, don't scrape (T041 for tech-3, T034 for tech-1). finding: Founder counts 8 of 12 cards code-graded, under the Deep bar; the route to 10 of 12 is in `03g` §4 | "Map it all, make sure it's available" | `03g` §4; R-378 | Tech-3; product lead for the 4 permission asks |
| **Deep-goal cards frozen** (product lead, 2026-11-29): 16 cards join the 37. Quant: `q_mental_arithmetic`, `q_combinatorics_ev`, `q_estimation`, `q_market_making`, `q_options_and_betting`. Designer: `d_ux_research`, `d_accessibility`, `d_agent_experience`. Founder: `f_market_sizing`. UPSC: `u_gs_prelims`, `u_csat`, `u_mains_writing`, `u_interview`. Higher studies: `h_gate_cs`, `h_gre_quant`, `h_research_and_sop` | Ids follow the source map, so every card has a source or a spec; the synthetic cohort is keyed to them and is 85% plannable | `04` KG-07; `evals/students/cards_deep_goals.yaml` on `wbs/2.2-cohort-150` | The 2 cuts from the 37 are still open |
| **Licence pass, no permission asks** (product lead, 2026-11-29): UPSC and GATE papers and keys, OpenStax books and the PAIR guidebook are link-only. Students take real UPSC and GATE papers on the official sites and may report their own score; our mocks copy the format, never the text. OCW and Grinstead and Snell replace OpenStax as learn sources; we write our own AX notes. 2026-11-30: open books with exercises added for GATE and stats (Hefferon linear algebra, Levin discrete maths, OCW 6.042J, Erickson algorithms, Open Data Structures, Lane's public-domain statistics), and NPTEL raised to collectable (CC BY-NC-SA) for GS | PS §2.1 allows only public institute information, open licences or consented data. UPSC requires permission, GATE states no terms, OpenStax bars ingestion into generative AI without written permission, PAIR states no licence | `docs/sources/deep-goals/source-map.yaml`; T041 | None |
| **On hold**: the persona additions (Q-PERSONA-ADD). New-course processing was reopened on 2026-12-02 and is now P0 (`10b`, R-379) | The product lead's call | §10.3 | Product lead |

### 10.1d Decided on 2 Dec

The product lead's 2 Dec calls (P1 to P15 from the PS audit, D1 to D7 on open product questions) are in `10b-decisions-2026-12-02.md`.

## 10.2 Numbers we challenged

| Number in the brief or v0.2 | What we found | What the PRD now says |
| --- | --- | --- |
| "About 2,000 skills" | 4,444 distinct skills across the graphs; CSE alone 1,583 micro-skills (`research/02` §1) | Merge for practice, not storage: practice units (Q-UNIT) |
| 100 to 150 synthetic profiles | 63 exist; v1 gave 42 of 63 empty plans | 150: 120 dev, 30 held out, at least 80% plannable (`02` §2.6) |
| Packs every 3, 7 and 30 days | No evidence that waiting alone helps; chance rewards look like loot boxes | Keep the rhythms, but packs **charge on proof-days**; contents seeded and shown; no shelf cap (`03d` §1) |
| Points buy hints | Charging for help pushes students to guess or quit (Bastani et al. 2025) | Free on goal cards, priced on optional cards (Q-HINT) |
| Diagnostic of 12 questions (v0.2 M-07) | Twelve can't make a goal precise; "calibrated" should mean the plan stopped changing | Rapid fire of 3 to 8, then repeated short checks (`03` §3.1); budget swept 3 to 15 (`06` §6.7) |
| Session 5, 10 or 30 minutes | No study supports one length; drop-off varies by student | Student picks; steps sized per student from drop-off history (LOOP-22) |
| Calibration shown after 5 swipes | Measures need far more trials to be reliable | Shown after 20, fed to the engine after 50 |
| "21 days to a habit" | Median about 66 days (Lally et al. 2010) | The habit milestone is day 66 |
| Mechanical → software as the switcher demo | For a Mechanical student, AI or data is 36% taught for credit against 23% for software | Lead the switcher with AI or data (`02` §2.3) |
| North star "readiness gained per week" (v0.2) | Rewards proofs later forgotten | Proofs that survive their first review, per active student-week; oracle share 0.9 as the engineering bar (`01` §1.7) |
| 85% success target | Strong in simple models, weak evidence of transfer | Start at 0.75, sweep 0.60 to 0.90 (`06` §6.7) |
| Answer keys "pre-generated, are they right?" | About 1% wrong, about 9% not usable as is (15% of past papers) | Trust status, `needs_figure`, release gates, sampled quality per release (R-026, R-039, R-047) |

## 10.3 Questions for the product lead

Each has our recommendation. Ranked by how much later work depends on it.

| ID | Question | Recommendation | Why |
| --- | --- | --- | --- |
| Q-FRONT | Which frontend is the judged app: MVP 1.1's `prototype/web` or the design prototype's? (with the tech lead) | One Next.js app: MVP 1.1's routes and API as the base, the design prototype's Board, holo pack, avatar and trail ported in. Decide by 21 Nov | Every S2 row depends on it; the two frontends aren't supersets of each other (`09` §9.1) |
| Q-ENGINE | Which deterministic engine ships? | **Closed (N5, F5):** `experiments/prototype_1_3` ships. Prototype 2 is admin-only shadow work, off by default | `04e` §1 |
| Q-GOAL | **Settled 2026-11-29** (§10.1c): see `02` §2.3. Old question: which goals, at what depth? | (Old recommendation, superseded: Deep for Software, AI and the switcher; Supported for Founder and Designer; Supported-light for higher studies and UPSC; Quant as P2) | `02` §2.3, §2.7. Of 30: quant or finance 8, higher studies 7, UPSC 2, design 0 |
| Q-UNIT | Prove on practice units (neighbouring micro-skills with 5 or more questions) instead of each micro-skill? (with tech-1 and the tech lead) | Yes, as an interim until the bank grows; micro-skills stay visible | 67% of CSE leaves can't be proven today; changes D018 point 6 |
| Q-HINT | Points for hints, against PRN-06 | Free on every goal card; points only on optional cards | `03d` §2 |
| Q-MODEL | Exact backend model id | **Settled for the default (E10):** `openrouter/openai/gpt-5.6-terra` through LiteLLM 1.109.1. Embeddings use `text-embedding-3-large` at 768, stored as `halfvec` and keyed by the plain model name | Verify other aliases and the 200K context minimum before release |
| Q-VOICE | Is voice in scope, and which speech models ship? | **Back in scope (Voice-1, 2 Dec, supersedes E14).** Speech models and image contents are open while size and token cost are measured | `03` §3.4; `04g` §5 |
| Q-DATA | Where are the timed NPTEL and YouTube transcripts, and may we ship NPTEL text? | Share the location; whole-video citations until then | None are in git |
| Q-ROBOT | Our one Chemical interviewee wants robotics, which no graph covers. Make robotics a goal, or keep it "goal outside the graph" with AI as the side goal? | Outside the graph for v2, with AI and data as the side goal; robotics as a Later goal | No graph; one interview |
| Q-RIYA | Riya (a v0.2 fixture) leads with software, but her fit band says AI and data fits her timetable better. Keep software as her lead (and show the tension at her checkpoint), or switch her lead to AI? | Keep software as the lead; the checkpoint tension is a good demo beat | `02` §2.3, `03c` |
| Q-ECON | Keep the Economics programme in v2? | Only if it serves a UPSC economics optional or the finance goal; otherwise out | No goal node; material for semesters 3 and 4 only |
| Q-CHEM | Say in the README that Mechanical stands in for "any non-CS branch", with other branches as "branch outside the graph, goal inside"? | Yes (SCO-04) | No Chemical graph |
| Q-PICK | Is the model picker for students or the admin page only? | Students see Quick, Balanced, Deep; admin sees the full grid; floors for grading | `03` §3.12 |
| Q-PACK | Packs that charge on proof-days, contents seeded and shown, no shelf cap: does that match your idea? | Yes; thresholds tuned in the lab | `03d` §1 |
| Q-COUNT | 150 synthetic students (120 dev including 30 interview anchors, 30 held out)? | Yes; 98 of 120 plannable (82%) today | Research 03 proposed 120 |
| Q-PROOF | Which proof rule ships? | **Closed 3 Dec (Proof-3):** `confident_elo` at the middle setting | Revert to `d017` if an eval reports false Proven above 1% (`04e` §1) |
| Q-LVL | Level names: Advanced or Hard? Intermediate = today's Proven? | Advanced; yes | "Hard" reads as a difficulty |
| Q-PERSONA | Plux's avatar: approve the direction in `03b` §5 (stylised ink sphere, hair silhouette with her pencil, no stereotyped props), tested with five students? | Yes | The current avatar doesn't read as a woman |
| Q-CHOC | What exactly is a "chocolate problem"? | One optional hard problem a day on a topic already proven, with a shareable result line | No public definition found |
| Q-PRN | Amend PRN-08 to "Playful, never guilty" and add PRN-09 to PRN-12? | Yes | README principles |
| Q-COPY | One exclamation mark per screen, only when celebrating? | Yes | Tiny, literal celebrations need it (copy-voice) |
| Q-TRADEMARK | Run a trademark and app-store check on "Plux" before it ships? | Yes; a near match ("Class Plx+") exists | `research/05` §10 |
| Q-MCP | MCP | Dev-only server in compose, off in the judged build | Runtime MCP adds nothing and risks egress |
| Q-KEYS | Who checks a sample of answer keys each release? | One person, a few hours a week | Every key is model-written today |
| Q-5GB | **Closed 2026-11-29** by the guidelines: images under 5 GB, seed data and volumes around 2 GB (soft) | | `04g` §5 |
| Q-INT | Run a third round of about 10 on the gaps (first-years, a current backlog, design, 2 or 3 more UPSC), with four new questions? | Yes | Round two filled UPSC and Chemical a little (2 and 1); psychology still rests on papers |
| Q-PCT | Show cohort percentiles ("ahead of 70%")? | No | No ranking (NOT-04) |
| Q-SOL | May the red team use Sol at high effort? | Yes, capped per run | The costliest cell |
| Q-FABLE | The other teams' plans you mentioned | Please share them | Not received |
| Q-TRAIL | Does the trail replace Plan's main view, or sit as a tab? | Your design call | |
| Q-NB-NAME | The PRD now says **Notebook** (not "notes", which already means the institute's class notes) and **blocks drawn by code** (not model-written HTML). Keep both? | Yes to both | Two meanings of "notes" would confuse prompts and the team; model HTML breaks BT-12 and the egress rule |
| Q-NB-TOOL | Run notebook edits through `propose_change` with kind `notebook`, instead of a tool of their own? (tech lead) | Yes | Reuses the propose-then-apply path (PRN-03); the ceiling is no longer the reason (AGT-02) |
| Q-TOOLS | The product lead raised the main-lane ceiling from ten to twelve. Do `start_modality` and `explain_path` fit the turn loop and its evals as specified? (tech lead) | Yes | A tool more is cheap; a vague one isn't, so each needs an eval case |
| Q-EDGES | Who runs G-EDGE (50 direct `requires` edges per programme, 45 sensible) and by when? It gates DAT-01, DAT-03 and DAT-05 (tech-1) | Stream 4, before S2 ends | Three on-screen ideas and the plan evals wait on it; the rest of `03e` doesn't |
| Q-DATA-SYS | Do DSY-01 to DSY-10 fit the architecture: the frontier block, the `skills` field on memories, `explain_path(card, direction)`, the claim validator, and graph-made evals? DSY-01 builds on T030 rather than replacing it (tech lead, with tech-1 for retrieval) | Yes, with T030 as the base | The product lead set the direction; the build shape is the tech lead's call |
| Q-NB-PROOF | A question saved with its answer showing is never used as that student's proof question for the skill; a sibling item is used instead. Workable with the engine's item selection? (tech-2) | Yes | Otherwise a student could prove a skill by reading their own notebook |
| Q-NB-SCREEN | **Settled 2026-11-21**: both a place in the rail and a side pane (NAV-05) | | |
| Q-CHALK | The lifetime tiers are called **chalk tiers**, each unlocking a chalk colour and Board style (ECO-12). Keep the name? | Yes | It ties progress to the Board the student learns on, and doesn't clash with card levels (Beginner to Advanced) or proof words |
| Q-ECO | Every number in `03d` §2 is a first guess. Tune them in the economy sim (ECO-14) before showing students? | Yes; tech-2 runs the sim, the product lead signs off the prices | A shop priced wrong either floods students with points or makes them feel poor |
| Q-LAPSE | The lapse line is the student's long gap + 2, held between 3 and 10 days (CMB-01): 3 for a daily student, 8 for a weekends-only one. Right shape? | Yes; read the real gaps from the pilot and tune the +2 | A fixed 5 days would call a weekend student's every Saturday a comeback, and miss a daily student's 4-day slip |
| Q-STOPHALF | Points halve past the day's stop line (ECO-10), except in mocks, timed sets, sprints and exam mode. Keep it? | Yes, as the only cap | It rewards spacing, which learns better; but it's a new penalty, so it's your call |
| Q-COMPANION | `03f` reads "companion" as continuity (remembers, follows up, on your side across semesters), never feeling (PLX-03 unchanged). Use "mentor" in judge-facing words and keep "companion" internal? | Yes | `03b` §1 says "not a companion" because of dependence harms; continuity is what the ask needs, and it carries none of those risks |
| Q-LIFE | A sensitive life fact said in chat (family, health, money) may be kept only after a "Keep this" tap, expiring 7 days after its date. Today LLM_v2 §8 allows those only if typed on You. Agree to the tap? | Yes | Students say these things in chat, not in a form; a tap keeps it declared and consented (KNW-32) |
| Q-RETAIN | Retention: `life` 7 days past its date, episodes ranked down at a 14-day half-life, arcs kept for the account's life, forgotten rows keep only id and type. Right? (with the tech lead) | Yes, then tune with E1 | All [untested]; "forget everything" is cheap to build and the DPDP Rules appear to require erasure on request [unverified; check the Gazette text] |
| Q-MINOR | Some first-years may be under 18. DPDP's child-consent rule and California's SB 243 break reminders apply to known minors. Do we ask age at onboarding, or declare an 18-plus scope? (both leads) | Declare 18-plus for the demo; ask the organisers | Legal detail is [unverified] in our research; it's a scope call, not a design one |
| Q-PICKUP | One continuity line per visit, at most one life acknowledgement a week, Pick-ups On · Fewer · Off on You. Right dose? | Yes; read E4 and 5 students | Too few feels like a system, too many feels watched; we have no data yet |
| Q-SHADOW | Where does Prototype 2 run? | Optional admin shadow only (`ENGINE2_SHADOW=0` by default, F5) | Proof-3 sets the live proof rule (R-025) |
| Q-CLAIM | Build the claim validator's lexicon from `kg_search_rows` with a stop list for short or common names? (tech lead) | Yes | No model call per sentence; the stop list keeps false blocks under 2% (`04c` §6) |
| Q-ROLECAP | Role plays end at 12 student turns or 15 minutes? (product lead) | Yes, tune after five students | Long role plays drift and cost more (`04c` §2) |
| Q-GRADEFLOOR | ~~Grade open answers on Terra low at minimum~~ **Closed 2 Dec (E8, M1):** no model grades; a code recipe marks open answers and the model gives feedback after | Closed | `04e` §9 |
| Q-CAP | Which daily cap is built? | F2: `LLM_DAILY_CAP=500` calls and `LLM_STUDENT_DAILY_CAP=0`. The proposed 300,000-token student cap was never built | Measure cost per student-day (`04g` §3) |
| Q-BANK-COST | Run G7 on Luna and Terra only until 29 Nov, Sol's cells after? (tech-pm, tech-1) | Yes | Most of G7's cost is Sol; coverage by 29 Nov matters more (`04f` §7) |
| Q-FAMILY | Where do item families live, and who owns them: a new `bank/families/` path in stream 4? (tech-1) | Yes | `kg/*` is stream 4's; a family is content with code (`04f` §2) |
| Q-RECALL-AGE | `03f` §6.4's weights miss R-239 for a memory about 60 days old (no shared word, so relevance 0). Raise the frontier weight, or exempt graph matches from the 0.35 floor? (`03f`'s owner) | **Resolved 2026-11-21 by `03f`'s owner:** one of the 3 recall slots is kept for the best graph match (depth 1), exempt from the floor (`03f` §6.4, LLM_v2 §8) | The point of DSY-05 is recall with no shared word (`04d` §5) |
| Q-HOST | Ask the organisers: may `sources.csv` mask the institute's host (`<institute-host>/path`) and rely on SHA-256 hashes for traceability? | Yes, ask now | Traceability against anonymity (§10.1c) |
| Q-DEMO2 | **Decided 2026-12-02 (product lead): three full loops, software switcher, quant and founder, all in the storyboard and the release check (R-383, `07` §7.3).** The guidelines want the **full journey for two or three dissimilar goals**. Today only Riya runs every step; Arjun (higher studies) gets 20 seconds without Practise or Demonstrate Mastery. **Updated 2026-11-29 after the deep-goal decision:** make **Kiran (quant)** the second full loop. A rapid-fire probability check, a plan inside the degree, item-family practice, the 80-in-8 sprint, a weak online-test mock that opens a sprint, and a market-making round as proof. Every step is code-graded. Then Kabir (founder, Appendix A's own) as the third loop: a numbers case, a hidden-fact customer and a Founder day mock. Risk: quant shares maths skills with AI, so a judge may not read it as dissimilar; the founder loop is the safer second if the Studio graders land in time | Yes, quant second and founder third; swap them if R-366 lands first. Arjun moves to a judge preset | Software from Mechanical and AI are close goals; Founder and Designer have 0% gradable questions, so their proof is by rubric only |
| Q-PERSONA-ADD | **Parked by the product lead (2026-11-29).** A proposal that grew past Appendix A's goal-based personas. Only one item is a goal persona the survey surfaced: **quant or finance** (8 of 30, PER-07, R-201). The rest are profile types already covered as edge cases (§2.6): core branch → AI or data (SCO-12), interest ahead of evidence and the reverse, low CGPA with strong outside evidence (1 of 30), a campus-role holder whose meetings break plans (2 of 30), a goal drifter, and an out-of-programme student | Revisit after the survey | Personas stay goal-based |
| Q-NEWCOURSE | **Reopened and decided (product lead, 2026-12-02): P0.** New-course processing (guidelines): process only that course, tag it to skills, update its embeddings, edges and plans, or mark it unmapped and say so. The organisers will test it live (`10b`, R-379, JDG-18) | Done | Was on hold since 2026-11-29 |
| Q-PPR | Spike personalised PageRank against the frontier fuse? (tech-1) | Yes, 30 minutes, P2 | No head-to-head at our graph size was found (`04d` §2; R-277) |

## 10.4 Decisions that could flip with more interviews

30 interviews are coded (`research/01` §1.2 and §1.3: pain points P1 to P19, anonymised records). Every count in this PRD traces to those tables; after a new round, re-run them there, then grep this folder for "of 30" and the P-numbers. Round two (10 interviews, 19 Nov) already flipped two rows below.

| Decision | Rests on | After round two | Flips if a third round shows |
| --- | --- | --- | --- |
| The ICP is the mismatched student (`02` §2.7; changed 2026-11-29 from the gate-facing student) | P5, P10, P11; 9 of 30 switchers; 10 of 30 changed goals | Start-stop held (9 of 10) | The survey (T036) shows few mismatched students |
| UPSC depth | 0 of 20, then 2 of 30 | **Flipped**: raised from plan only to supported-light; their need is free structure that survives exam season | No more UPSC aspirants; then back to plan only |
| Course-pattern practice | 2 of round two said AI quizzes don't match their course | **New** P1 (R-165) | Students don't care where questions come from |
| Quant targeted Deep (R-363; was R-201) | 8 of 30 | Held | The survey's quant share falls well below a quarter |
| Designer targeted Deep (2026-11-29; D012 kept it in scope) | 0 of 30 (3 tried design on the side) | Raised by the product lead, flagged | The survey shows almost no design demand |
| Mocks as P0 | 1 of 8 takes mocks | Held | Many take mocks |
| Rapid fire as the diagnostic | 2 of 4 failed a basic | Held | Claims match tested level |
| Hinglish conversation | Most of round two was in Hinglish or Hindi | **Strengthened** | Students prefer English with Plux |
| Fit band from courses only | Chemical student with light load and more free hours | **Flipped**: fit uses real hours too | |
| AI anxiety features | Papers; round two shows market pressure, not panic | Softened: honest radar stays P1, framed as keeping up | A worry check finds low concern; then P2 |

## 10.5 Drift found (not settled silently)

| Where | What disagrees | Proposed fix |
| --- | --- | --- |
| `02` SCO-13 vs the source map | SCO-13 targets Founder Deep; the map gives 8 of 12 cards code-graded (67%), under the 80% bar | The product lead settled STU-04. Outside-work vivas can raise the displayed level. Deep coverage needs code-checked proof (`03g` §4) |
| `02` SCO-16 vs the source map | SCO-16 says prelims mocks come from official answer keys; the keys weren't found on the UPSC site, and its policy needs permission before reuse | Items written by us in the official format until the ask is answered (`03g` §4) |
| Brief vs the source map's URL rule | The brief said all URLs go in the private manifest; public third-party URLs stay in the committed map (attribution needs them, and a gitignored file never reaches tech-3). Only institute-named hosts are masked | Keep; product lead to confirm |
| Brief vs PRN-06, PTS-08 | Points buying hints | Q-HINT |
| Brief vs PRN-08, NOT-04 | Duolingo-style pressure, timed packs | PRN-08 amended; no leaderboards; packs never expire |
| Brief vs D012, D016 | UPSC and higher studies emphasis vs Design as the third family | Q-GOAL |
| Brief vs LLM_v2 §12, §15 | Two-stream voice, MCP | Q-VOICE, Q-MCP |
| R-103 vs speech v3 decision S4 | "A spoken yes never approves a plan change" vs a spoken "confirm" approving tier 2 after a read-back | S4 stands for tier 2: a plain yes or allow gets "say confirm", and only "confirm" applies. Tier 3 is tap only. Tested in `prototype/api/tests/test_voice.py` (decided 2026-12-02) |
| Brief vs D015 | "Evals pour through Langfuse" | Langfuse on for dev and evals; off with no keys in the submission |
| Brief vs D018 point 6 | Proof on micro-skills vs practice units | Q-UNIT |
| `research/02` vs `research/01` | Higher studies and UPSC out vs declared | Resolved in `02` §2.3 as lighter tiers; Q-GOAL |
| `research/03` vs `research/05` | Pack rhythm 1/3/7 vs 3/7/30 | The brief's 3/7/30, charging on proof-days |
| Local `main` vs `origin/main` | Local checkout lacked D013 to D019 and T012 to T029 | This PRD was read against `origin/main` |
| `09` build order vs `03` §3.14 to §3.16 | The S2 and S3 slice lists don't yet include Notebook slices A to C, R-187 to R-193 | Add slice A and R-187 to R-191 to S2; slices B and C, R-192 and R-193 to S3 in `09` |
| `09` build order vs `03` §3.1 and `03d` §2 | R-194 to R-199 and R-220 to R-228 are in no slice list yet | Add R-194 to R-197, R-199, R-220 and R-227 to S2; R-198, R-221, R-222 and R-228 to S3; R-223 to R-226 stay P2 in `09` |
| `09` build order vs `03e` | R-229 to R-245 are in no slice list yet | Add R-229 to R-231, R-233 and R-235 to R-238 to S2; R-232, R-234 and R-239 to R-244 to S3; R-245 stays P2 in `09` |
| v0.2 and `research/05d` vs `03` ECO-08 | v0.2's PTS-02 and PTS-10 (streak multipliers ×1.2 to ×1.5) and the `engine/points.py` spec in `research/05d` §3.6 use the old formula | Update `05d` §3.6 to ECO-08 when the engine is built; v0.2 stays as history |
| `research/05b`, `research/05` vs `03b` §3 | The research tracks call Warm, Crisp and Strict "moods"; the PRD now calls them tones | Leave the research as written; new copy decks say tone |
| Prototype and v0.2 vs `03` MOD-08 | The prototype's cards (`journey.ts` `PROOF_WORD`) and v0.2 (`docs/product/systems.md` CARD-07 to CARD-10, `docs/product.md` glossary) use five words; Plan nodes and v2 use four | Design fixes the prototype later (product lead); v0.2 follows when PRD v2 is agreed |
| `04b` §2 vs I-405 and T030 | `04b` fuses retrieval with RRF k = 60; I-405 measured k = 30 and T030 set `RRF_K = 30` | **Fixed 2026-11-21:** `04b` B.4 now says k = 30 through `ground()` (`04d` §2, §6) |
| Research 02 KG-02 vs `03` MOD-06 | Both say a card that can't be tested says so; neither gave the student a next move | Settled by DAT-02 (MOD-08 bullet) |
| `scripts/vocab-check.sh` vs `03b` | The glossary still maps mentor words to "the Professor" | Update to Plux when PRD v2 is agreed |
| Compressed seed files | A course code sits inside them (anonymity flag from the knowledge-graph track) | Redact before submission; `scripts/anonymity-check.sh` should learn to read inside archives |
| LLM_v2 §11 vs `03f` §6.6 | §11 keeps every `system`-lane line out of the model's context and counts lines per process; a pick-up's reply then has no referent, and "once only" is lost on restart | The visit's session-start line enters block 4 (LLM_v2 §7 [new]); `picked_up_at` lives in the table. §11 is the tech-spec owner's to amend |
| LLM_v2 §8 vs `03f` KNW-32 | §8 stores family, health, money or religion only if typed on You | Q-LIFE; §8 carries the amendment marked pending |
| LLM_v2 §8 vs `03f` KNW-34 | Forget cleared only `body`, while `search` is built from name, description and body; turns, segments, `meta` and traces kept copies | Cascade written into §8 [new]; R-304 and E3 enforce it |
| `06` §6.3 vs `03f` §8 | The Plux turns suite has no continuity, no-creep or forget sets | Ask the `06` owner for a pointer row to `03f` §8 (E1 to E3 block) |
| `09` build order vs `03f` | R-300 to R-317 are in no slice list yet | Add R-300 to R-305, R-307, R-308, R-310, R-311, R-313 and R-317 to S2; the rest to S3 |
| LLM_v2 §2 to §3 lanes and §15 call types vs `03f` | A new `offrecord` lane (KNW-35) and new `arc` and `session_note` field changes; lanes and call types are listed in the tech-spec's parts | Tech-spec owner adds `offrecord` to the lane list and `arc` to the call-type budget table |
| LLM_v2 §11 vs `03f` KNW-26 | §11 has six `evidence` reaction kinds; the win callback is a seventh, template only | Add it to §11's kinds (3 more templates, one per tone) |
| LLM_v2 §14 "Why?" view vs `03f` §2 | The admin "Why?" view returns tool arguments, so a `remember` call would show a memory's text to admins | The view shows memory ids and types only; `remember` arguments are redacted in `meta` |
| `03` §3.14 You row vs `03f` KNW-33 | The You row lists YOU-10 but not the new What Plux knows view (YOU-12) | Add YOU-12 to the You row when `03` is next edited (its owner) |
| `03b` §1 vs the 2026-11-21 ask | "A mentor with a job, not a companion" against "a proper mentor and companion" | Q-COMPANION; `03b` §1 gains a bullet, the old line stays |
| `04` §4.2 vs `research/03a` | The live engine and the research engine differ | N5 keeps `experiments/prototype_1_3`. F5 keeps Prototype 2 admin-only and off by default |
| `research/03a` §1 vs D017 | Prototype 2 schedules with FSRS-6; D017 locks the ladder | The ladder schedules, FSRS-6 logs in shadow (`04e` §8) |
| `03` MOD-01 vs `research/02b` §6.3 | Advanced asks for "top quarter of that skill's difficulty"; research bands the frozen raw score into easy, medium, hard | `04e` §5 uses the raw-score bands, then calibrated terciles; MOD-01's wording follows when agreed |
| `research/03a` §2.2 vs `research/02b` §6.3 | Level cuts as b_ref ± 1 on θ against bands on a raw score | `04e` §5 takes the frozen bands (they don't move as the bank grows); the cuts stay a sweep in `06` §6.7 |
| LLM_v2 §2, §3, §7, §8, §14 vs `04c` | v2 adds lanes, tool schemas, the claim validator, block 1b, `skills`, untrusted-turn rules and `Page` fields | Listed as additive changes A1 to A7 in `04c` §8; LLM_v2 stays as supplied |
| `03f` §6.4 vs R-239 | The recall score couldn't reach its 0.35 floor for a graph-only match older than about 55 days | **Resolved:** a kept graph-match slot (Q-RECALL-AGE) |
| `04` AGT-01 vs LLM_v2 §2 | `talk` and `roleplay` had no tools, budget or ending | `04c` §2 |
| `05b` R-193 vs `05c` R-256, R-257 | R-193 places the twelve tools in S3; their strict schemas are S1 and `explain_path` S2 | R-193's slice follows `05c` §5c.7 when its owner next edits `05b` |
| `05b` R-235 vs `05c` R-260 | R-235 says a fallback is logged "with its query"; R-260 logs a hash, never the text | R-260 wins (no student text in logs); R-235's wording follows |
| `04` QB-04 vs `04e` §1 | QB-04's 60% coverage switch back to plain bar + Elo wasn't in the engine spec | Added to `04e` §1; checked at the 27 Nov go/no-go (`04f` §5b) |
| Endterm guidelines vs `04d`, `04g`, R-001, R-003 | 256 dims against 768; amd64 against arm64; `gpt-6-luna` against GPT 5.x; 5 GB against a 2 GB soft limit for seed and volumes | **Settled 2026-11-29** (§10.1c) |
| `04` KG-01 vs KG-07 | KG-01 calls the L2 topic "the student-facing card"; the guidelines' "skills" are the ~35 journey cards | KG-07 sets the judge-facing words; KG-01's wording follows when its owner next edits it |
| `09` build order vs `05d` | R-340 to R-377 are in no slice list yet | Add all of them to S3 in `09`. Owners are still needed for R-346 (admin timeline), R-352 (arm64) and the `.env.example` model id (stream 7, tech-3) |
| `docs/prd_v2` on local main vs `origin/main` | Local main has two PRD v2 commits (22 Nov) that aren't on origin, so teammates can't read parts 03d to 05c | The product lead pushes main |
| LLM_v2 §7 vs `04c` §5 | The earlier prompt budget was 8,000 tokens | E4 replaces it with the 50K ceiling and the fixed block order in `04i` §2 |

