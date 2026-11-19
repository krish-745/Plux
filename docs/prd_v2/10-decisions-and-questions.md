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
| Default model GPT-5.6 Luna at low effort; Luna, Terra and Sol at every effort for benchmarks | `03` §3.12; `06` §6.4 |
| Interview pain points and analysis may be written into prompts and the repo | `01` §1.2 (counts and paraphrase; no names) |
| Every number in the brief is a starting guess to challenge | §10.2 |

## 10.2 Numbers we challenged

| Number in the brief or v0.2 | What we found | What the PRD now says |
| --- | --- | --- |
| "About 2,000 skills" | 4,444 distinct skills across the graphs; CSE alone 1,583 micro-skills (`research/02` §1) | Merge for practice, not storage: practice units (Q-UNIT) |
| 100 to 150 synthetic profiles | 63 exist; v1 gave 42 of 63 empty plans | 150: 120 dev, 30 held out, at least 80% plannable (`02` §2.6) |
| Packs every 3, 7 and 30 days | No evidence that waiting alone helps; chance rewards look like loot boxes | Keep the rhythms, but packs **charge on proof-days**; contents seeded and shown; no shelf cap (`03` §3.7) |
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
| Q-ENGINE | Build v2 on prototype 2's engine (research branch)? (tech lead) | Yes | Calibration, exact replay, one ability per skill (`research/03`) |
| Q-GOAL | Which goals, at what depth? | Deep: Software, AI, and core-branch → AI or data, then software. Supported: Founder, Designer. Supported-light: Higher studies (about 3 days) and UPSC (about 2 days, raised after round two). Proposal: Quant or finance as P2, or ahead of Designer if you prefer | `02` §2.3, §2.7. Of 30: quant or finance 8, higher studies 7, UPSC 2, design 0 |
| Q-UNIT | Prove on practice units (neighbouring micro-skills with 5 or more questions) instead of each micro-skill? (with tech-1 and the tech lead) | Yes, as an interim until the bank grows; micro-skills stay visible | 67% of CSE leaves can't be proven today; changes D018 point 6 |
| Q-HINT | Points for hints, against PRN-06 | Free on every goal card; points only on optional cards | `03` §3.9 |
| Q-MODEL | Exact model ids | Confirm: the brief says GPT-5.6 Luna; the MVP's `.env.example` says `gpt-6-luna`; the voice demo used `openai/gpt-5.6-luna` | Must be right in the README and `.env.example` |
| Q-VOICE | Voice: is a cascade with a reflex lane what you mean by "two streams"? In the judged image or the demo video only? Indus has one voice and weak English: OK for English teaching narration, or a second English voice? | Cascade yes; decide image versus video on 25 Nov after the speech-to-text spike; test Indus English with 20 sentences | True speech-to-speech needs a GPU (`research/04`) |
| Q-DATA | Where are the timed NPTEL and YouTube transcripts, and may we ship NPTEL text? | Share the location; whole-video citations until then | None are in git |
| Q-ROBOT | Our one Chemical interviewee wants robotics, which no graph covers. Make robotics a goal, or keep it "goal outside the graph" with AI as the side goal? | Outside the graph for v2, with AI and data as the side goal; robotics as a Later goal | No graph; one interview |
| Q-RIYA | Riya (a v0.2 fixture) leads with software, but her fit band says AI and data fits her timetable better. Keep software as her lead (and show the tension at her checkpoint), or switch her lead to AI? | Keep software as the lead; the checkpoint tension is a good demo beat | `02` §2.3, `03c` |
| Q-ECON | Keep the Economics programme in v2? | Only if it serves a UPSC economics optional or the finance goal; otherwise out | No goal node; material for semesters 3 and 4 only |
| Q-CHEM | Say in the README that Mechanical stands in for "any non-CS branch", with other branches as "branch outside the graph, goal inside"? | Yes (SCO-04) | No Chemical graph |
| Q-PICK | Is the model picker for students or the admin page only? | Students see Quick, Balanced, Deep; admin sees the full grid; floors for grading | `03` §3.12 |
| Q-PACK | Packs that charge on proof-days, contents seeded and shown, no shelf cap: does that match your idea? | Yes; thresholds tuned in the lab | `03` §3.7 |
| Q-COUNT | 150 synthetic students (120 dev including 30 interview anchors, 30 held out)? | Yes; 98 of 120 plannable (82%) today | Research 03 proposed 120 |
| Q-PROOF | Proof rule in the demo while the bank is thin | Fast-K bar + Elo (D019 option 3) | False Proven near zero, about half the checks of plain bar + Elo |
| Q-LVL | Level names: Advanced or Hard? Intermediate = today's Proven? | Advanced; yes | "Hard" reads as a difficulty |
| Q-PERSONA | Plux's avatar: approve the direction in `03b` §5 (stylised ink sphere, hair silhouette with her pencil, no stereotyped props), tested with five students? | Yes | The current avatar doesn't read as a woman |
| Q-CHOC | What exactly is a "chocolate problem"? | One optional hard problem a day on a topic already proven, with a shareable result line | No public definition found |
| Q-PRN | Amend PRN-08 to "Playful, never guilty" and add PRN-09 to PRN-12? | Yes | README principles |
| Q-COPY | One exclamation mark per screen, only when celebrating? | Yes | Duolingo-grade copy needs it |
| Q-TRADEMARK | Run a trademark and app-store check on "Plux" before it ships? | Yes; a near match ("Class Plx+") exists | `research/05` §10 |
| Q-MCP | MCP | Dev-only server in compose, off in the judged build | Runtime MCP adds nothing and risks egress |
| Q-KEYS | Who checks a sample of answer keys each release? | One person, a few hours a week | Every key is model-written today |
| Q-5GB | Has the 5 GB limit (including the database image) been confirmed in writing? | Ask the organisers | D003 and I-401 disagree |
| Q-INT | Run a third round of about 10 on the gaps (first-years, a current backlog, design, 2 or 3 more UPSC), with four new questions? | Yes | Round two filled UPSC and Chemical a little (2 and 1); psychology still rests on papers |
| Q-PCT | Show cohort percentiles ("ahead of 70%")? | No | No ranking (NOT-04) |
| Q-SOL | May the red team use Sol at high effort? | Yes, capped per run | The costliest cell |
| Q-FABLE | The other teams' plans you mentioned | Please share them | Not received |
| Q-TRAIL | Does the trail replace Plan's main view, or sit as a tab? | Your design call | |

## 10.4 Decisions that could flip with more interviews

30 interviews are coded (`research/01` §1.2 and §1.3: pain points P1 to P19, anonymised records). Every count in this PRD traces to those tables; after a new round, re-run them there, then grep this folder for "of 30" and the P-numbers. Round two (10 interviews, 19 Nov) already flipped two rows below.

| Decision | Rests on | After round two | Flips if a third round shows |
| --- | --- | --- | --- |
| The ICP is the gate-facing student who starts and stops (`02` §2.7) | P1, P6, P11, P13 | **Strengthened**: start-stop is now the strongest pattern (9 of 10) | Most students have no dated gate, or practise steadily |
| UPSC depth | 0 of 20, then 2 of 30 | **Flipped**: raised from plan only to supported-light; their need is free structure that survives exam season | No more UPSC aspirants; then back to plan only |
| Course-pattern practice | 2 of round two said AI quizzes don't match their course | **New** P1 (R-165) | Students don't care where questions come from |
| Quant or finance as the top unserved goal (R-201) | 8 of 30 | Held | The share falls well below a quarter |
| Designer as Supported (D012) | 0 of 30 (3 tried design on the side) | Held, flagged | Still none; then propose Quant ahead of it (your call) |
| Mocks as P0 | 1 of 8 takes mocks | Held | Many take mocks |
| Rapid fire as the diagnostic | 2 of 4 failed a basic | Held | Claims match tested level |
| Hinglish conversation | Most of round two was in Hinglish or Hindi | **Strengthened** | Students prefer English with Plux |
| Fit band from courses only | Chemical student with light load and more free hours | **Flipped**: fit uses real hours too | |
| AI anxiety features | Papers; round two shows market pressure, not panic | Softened: honest radar stays P1, framed as keeping up | A worry check finds low concern; then P2 |

## 10.5 Drift found (not settled silently)

| Where | What disagrees | Proposed fix |
| --- | --- | --- |
| Brief vs PRN-06, PTS-08 | Points buying hints | Q-HINT |
| Brief vs PRN-08, NOT-04 | Duolingo-style pressure, timed packs | PRN-08 amended; no leaderboards; packs never expire |
| Brief vs D012, D016 | UPSC and higher studies emphasis vs Design as the third family | Q-GOAL |
| Brief vs LLM_v2 §12, §15 | Two-stream voice, MCP | Q-VOICE, Q-MCP |
| Brief vs D015 | "Evals pour through Langfuse" | Langfuse on for dev and evals; off with no keys in the submission |
| Brief vs D018 point 6 | Proof on micro-skills vs practice units | Q-UNIT |
| `research/02` vs `research/01` | Higher studies and UPSC out vs declared | Resolved in `02` §2.3 as lighter tiers; Q-GOAL |
| `research/03` vs `research/05` | Pack rhythm 1/3/7 vs 3/7/30 | The brief's 3/7/30, charging on proof-days |
| Local `main` vs `origin/main` | Local checkout lacked D013 to D019 and T012 to T029 | This PRD was read against `origin/main` |
| Compressed seed files | A course code sits inside them (anonymity flag from the knowledge-graph track) | Redact before submission; `scripts/anonymity-check.sh` should learn to read inside archives |
