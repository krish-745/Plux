---
part: 03
title: The experience
owner: product-lead
read_when: "You build or review anything a student sees or hears"
depth: "Each section gives the product decision. Deep research and the full specs are in research/ (named per section)."
---

# 3. The experience

The product lead owns the look and the screens. This part fixes **what each piece does and why**, so design and engineering can build it. Desktop first; phone layouts and the landing page wait (product lead, 2026-11-14).

## 3.1 The loop, v2

v0.2's loop stays: **Plan → Do → Prove → Adapt**, turning at three speeds (session, week, semester; `docs/product/loop.md`). v2 changes three things.

**LOOP-20 Calibrate fast, then keep calibrating [new].** The diagnostic is not one test at the start. It runs five times, each short:

| When | What | Length | Who decides |
| --- | --- | --- | --- |
| Onboarding | **Rapid fire**: a 60-second check on the goal's highest-weight skills, voice or text, starting from the student's claims. It copies the interviewers' own quick check, the only thing that exposed overclaiming (2 of 4, `research/01` A1) | 3 to 8 questions, stopping early when one more answer wouldn't change week one | Code |
| First contact with a card | Placement: 2 or 3 questions of rising difficulty, can prove it outright (v0.2 CARD-12) | 3 or fewer | Code |
| Weekly | A recalibration probe: 2 or 3 interleaved questions on the skills whose belief is least certain or oldest | 3 or fewer, inside the daily deck | Code |
| On surprise | When the engine's predicted chance of a right answer misses badly several times in a row, it re-checks that branch | 5 or fewer | Code triggers; Plux explains |
| At a checkpoint | The Fork's evidence check across journeys (v0.2 §5) | 10 or fewer | Student starts it |
| After a lapse or a landmark | Rapid fire again after a long absence, at term start and before a mock: a fresh start, never a punishment (`research/01` §2.2) | 3 | Code |

Plux may *suggest* a re-check in conversation ("Did Recursion stick? One question tells us."), but only code triggers one. This answers the brief's "diagnostic is not one-time".

**LOOP-21 Time to value [new].** Targets, all [untested], measured in the eval lab on the 30 held-out students and in hallway tests:

- First moment the student thinks "it found something I didn't know": **under 5 minutes** from sign-up (v0.2 had 10 for first proof).
- A usable picture of the leading journey (belief certain enough that week one's plan stops changing): **within 3 sessions**.
- First proven card: **within the first session** for a student who claims something true.

**Two clocks, logged by code** [new, product lead 2026-11-21]. Code times both from events (PRN-09), so they're the same number in the eval lab, a hallway test and the pilot:

| Clock | Starts | Stops | Target [untested] |
| --- | --- | --- | --- |
| **Time to first evidence** | Sign-up | The first card at Beginner or higher | Median under 3 minutes, for every student, including one who claims to know nothing |
| **Time to first proof** | Sign-up | The first card at Intermediate (Proven) | Under 10 minutes for 60% of students who claim something true (M-22) |

**How day 0 gets there fast:** proof before the goal, a test-out that can prove the card, a micro-lesson for a student who claims nothing, and everything else after the first lesson (`03c` §3.1).

**LOOP-28 The first screen is a question [new].** Opening Plux shows one question, already loaded: the first recall card of today's deck. Trying before being told helps the answer stick, even when the try is wrong (the pretesting effect, Richland, Kornell and Kao 2009). The student answers it or taps "Not now", and then Today appears. No score shows for this question, so it reads as a warm-up, not a test at the door. On a comeback it's the warm-up question of CMB-03.

**LOOP-29 Check first, then the lesson [new].** Every Board lesson opens with its own short check. A pass proves the card and skips the lesson (v0.2 CARD-12 placement, now everywhere); a miss starts the lesson at the step the miss points to. The student acts in the first beat, not only at the end.

**LOOP-22 Lesson size fits the student [new].** The student still picks 5, 10 or 30 minutes (v0.2 HOME-01). Inside that, code sizes each step from the student's own history: when sessions of a length keep getting abandoned, the next ones get shorter steps and an earlier check; when they keep finishing early, steps grow. Drop-off points (which beat of which lesson students leave at) are logged for every lesson and fed to the eval lab. Method: `research/03_engine_evals.md`.

## 3.2 Mastery levels a student can see and climb

The brief: show mastery as beginner, intermediate or hard, and push the student up a level.

**MOD-01 Three levels on every card [new]:** **Beginner, Intermediate, Advanced.** ("Hard" reads as a difficulty, not an achievement; we use Advanced. `10` Q-LVL.)

| Level | Reached when (default; a card may set its own) | Proof word (MOD-08) |
| --- | --- | --- |
| Beginner | Passed checks on the easier items, help allowed | In progress |
| Intermediate | v0.2's bar: two strong passes on different items, one an unseen variant done alone, at medium difficulty | Proven |
| Advanced | Intermediate, plus one pass on a hard item (top quarter of that skill's difficulty) and one timed or interleaved pass (a timed set, a mock or an interview answer), inside the review window | Proven, with the Advanced badge |

- **MOD-02** Difficulty is a **percentile within the skill**, from the item's calibrated difficulty (Elo, later IRT, `04` §4.2). A brand-new item starts from its author's or generator's estimate and moves with real answers.
- **MOD-03** **The goal sets the level it needs**, from the goal graph's existing `needs` weight (`research/02` §6): weight 1.0 asks for Advanced, 0.7 Intermediate, 0.4 Beginner, 0.2 read only. So a core software skill asks for Advanced and a background one only for Beginner. Readiness counts a card as done at the goal's level. Going beyond is a stretch, paid in points (v0.2 PTS-07).
- **MOD-06** **Levels need questions.** Each level needs two different questions in its band and format (`research/03` §2.2). A card that can't support a level shows "not checkable yet", never a level it can't back (D019); the student-facing line and its next move are in MOD-08 (last bullet).
- **MOD-07** Difficulty bands use a stored raw score frozen per bank version, because the stored 1 to 10 value is a rank that moves whenever an item is added (`research/02` §6).
- **MOD-04** **The push up.** After a card reaches Intermediate, Plux offers the next level once, with what it buys ("Round one asks for Advanced on Graphs. Go for it?"). It never nags.
- **MOD-05** Levels can fall. A failed review drops one level, not to zero (v0.2 CARD-11).

**MOD-08 Proof words [changed, product lead 2026-11-21].** Every surface (cards, Plan nodes, the dock, Plux's lines) uses the Plan node's four words, each with an evidence line under it that code fills. They replace v0.2's five (CARD-06 to CARD-10).

| Word | When (code decides) | Evidence line |
| --- | --- | --- |
| **Not started** | No tested evidence yet. A claim alone stays here | "Not tested yet." After a claim: "You said you know it. Not tested yet." with a test-out button |
| **In progress** | Some tested evidence, below the bar (v0.2 Practising) | "{right} of {total} right, {hinted} with a hint." |
| **Shaky** | Was proven; a review is due or the last one slipped (v0.2 Review due) | "Proven in {month}. {right} of {total} since." |
| **Proven** | v0.2's bar (MOD-01, Intermediate) | "{right} of {total} without hints. {strength} evidence." |

- "You said so" is no longer a word. A claim isn't evidence (PRN-01), so it reads as Not started, and the claim lives in the evidence line.
- The word says where the proof stands; the level (MOD-01) says how far it reaches. A card shows both: "Proven · Intermediate".
- Shaky shows Plux's not-yet pose, never a sad one (PRN-08).
- The prototype's cards still use the old five; design fixes that later (§10.5 drift).
- **A card with nothing to test** (no gradable question in its practice unit, MOD-06) keeps Not started, and its evidence line says why and offers a move: "No test for this yet. Teach it back in two lines?" A read-only card (Founder, Designer, weight 0.2) says "Read only: no test yet". It counts toward the goal as read, never as Proven (`03e` DAT-02).

## 3.3 Ways to prove it (modalities)

The brief: outside the Board, students should demonstrate mastery in different ways, and **not every modality should be offered to everyone**. This is a personalisation layer of its own.

**MOD-10 The modalities [new unless marked]:**

| ID | Modality | What happens | Evidence strength | Graded by |
| --- | --- | --- | --- | --- |
| M1 | Quick check | 1 to 3 objective questions | Strong if first try, alone, unseen | Code [built] |
| M2 | Board check | Exercises inside a lesson | As M1 | Component code [built] |
| M3 | Timed set | 5 to 15 questions on a branch, against the clock | Strong | Code |
| M4 | **Mock test** | A full timed paper in the goal's own format: placement online assessment, UPSC prelims, GRE quant section, GATE | Strong, goal-level | Code; server-side lock [built in MVP 1.1] |
| M5 | **Voice mock interview** | A spoken interview: technical round, HR round, PhD admissions, UPSC interview board. Also works in text, for judges without a microphone | Weak to medium, **capped and never proof alone** until the grader agrees with people (`research/03` §2.9) | Rubric, graded 3 times, counts when gradings agree |
| M6 | **Role play** | Talk to a character: an investor, a customer, a professor you want to work with, a hiring manager | Medium | Rubric, as M5 |
| M7 | Answer writing | Write a 150 or 250 word answer (UPSC mains), or an SOP paragraph | Medium | Rubric, as M5 |
| M8 | Project viva | Describe your own project; Plux asks follow-ups | Medium | Rubric, as M5 (v0.2 CARD-14) |
| M9 | **Teach it back** | Explain a topic as if to a junior (our interviews asked exactly this) | Medium | Checklist (v0.2 BRD-08) |
| M10 | Daily problem | One hard problem a day (`03d` §1) | Strong if right | Code |
| M11 | **Spot the AI's mistake** | Find the bug in an AI-written answer or code (§3.11) | Strong | Code |

**MOD-11 Who gets what (defaults):**

| Goal | Offered first | Also offered | Not offered by default |
| --- | --- | --- | --- |
| Software engineer | M3, M4 (online assessment), M5 (technical), M8 | M9, M11 | M6, M7 |
| AI engineer | M3, M5 (technical, ML), M8, M11 | M4 | M7 |
| Higher studies | M4 (GRE or GATE section), M6 (meet a professor), M7 (SOP), M9 | M5 (PhD interview) | |
| Civil services | M4 (prelims), M7 (mains answers), M5 (interview board) | M9 | M8, M11 |
| Founder | M6 (investor, customer), M8 | M9 | M4 |
| Designer | M2 (measured scenes), M6 (design critique), M8 | M9 | M4 |

For Quant, Designer, Founder and civil services, the defaults in `03g` §4 replace these rows (2026-11-29).

Then the student's own record adjusts it: someone who freezes in voice gets text-first interviews and a gentler ramp; someone who aces quick checks gets pushed to timed and spoken modalities sooner. **MOD-12** A student can always ask for any modality; the defaults only decide what is offered.

**Open work** (design, founder, quant reasoning, UPSC mains) is proven in **Studio**, with modalities M12 to M23 and the grading rule STU-01 to STU-05 (`03g`).

**MOCK-01 Mock tests are scheduled, not random.** The plan places mocks before real dates (an online assessment window, a GRE booking, UPSC prelims), and a weak mock opens a sprint (v0.2 ADP-10). Interviews (F3) show students postpone mocks until the last month; the plan brings the first one forward and makes it short.

## 3.4 Voice

The brief: a voice-native product, "two streams" like OpenAI's realtime voice, code-mixing, inside our Docker image. The team picked Indus after testing four TTS models (the voice demo branch, `origin/wbs/6.2-voice-tts-demo`); teaching stays in English, conversation can be Hinglish. Full design: `research/04_voice_tech_genui.md` §2.

**What "two streams" means for us.** True speech-to-speech needs a GPU and would replace GPT-5.6 as the brain, so it is ruled out (no GPU, 5 GB total, PS §6). We build a **streaming cascade with two lanes and one brain**:

- **Reflex lane** (code, target under 400 ms [untested]): plays a pre-synthesised line that is **true whatever the answer is** ("Achha, let me pull up your plan"). Never a fact, a number or an opinion.
- **Thinker lane**: the normal Plux turn (guard, context, model with tools, validators, ledger), spoken sentence by sentence as it is checked.

Requirements:

- **VOX-01** Voice in the dock, in Just talk, in mock interviews and role plays, and as Board narration.
- **VOX-02** Every spoken turn goes through the same checks as a typed one (PRN-03). **A spoken "yes" never approves a plan change**; that needs a tap.
- **VOX-03** Push to talk by default; hands-free with interruption in interviews and role plays. Interrupting stops audio and stores only what was heard.
- **VOX-04** Language mirrors the student: a Hinglish question gets a Hinglish reply with technical terms in English. Teaching content (Board, cards, citations) stays English.
- **VOX-05** Voice off, or a failed voice service, leaves everything working in text (PRN-12).
- **VOX-06** Nothing leaves the compose network but the model call (PS §5). No browser speech recognition (Chrome sends audio out).
- **VOX-07** A **persona bible** (name, traits, how it jokes, what it never does, fillers by language, how Warm, Crisp and Strict shift it) generates both the system prompt and the reflex phrase bank.

**Known limits to decide on** (`10` Q-VOICE): Indus has one voice, no expressive controls, and weak English, so it may not suit English teaching narration. Speech-to-text for Hindi and Hinglish on CPU is the open risk (Whisper small: 38% word error on Hindi) and needs a one-day spike. Whether voice ships in the judged image or only in the demo video depends on that spike and the 5 GB total.

## 3.5 Just talk

The brief: a talk-only mode for students with no goal yet or thinking of switching, where the agent guides them, and where any student can ask "why is this in my goal?"

- **YAP-01** **A front door for the undecided.** Onboarding offers "I'm not sure yet". That opens a conversation (voice or text) about what the student enjoys, what they've tried and what they're afraid of. It ends with **two or three trial journeys** (v0.2 §5), never a commitment.
- **YAP-02** **Switch rehearsal.** "What if I switch to X?" Code computes what carries over (shared cards, readiness kept, hours needed); Plux explains it. The student sees the cost before deciding (v0.2 TIER-3: only the student changes a goal).
- **YAP-03** **"Why is this here?"** On any card, step or course: Plux answers from the plan's own reasons (v0.2 PROF-02), with the source.
- **YAP-04** **Myth check.** When a student states a career belief, Plux answers from what's in the knowledge base, says when it has no data, and never invents a statistic (interview F14).
- **YAP-05** Just talk writes memories (with the student's yes for goals, LLM_v2 §8) but never changes the plan on its own.

## 3.6 The Board, generated

How it's built (the command set, focus tags and the pointer, generation and lints): `04b-board-tools-and-todos.md` Part A.

The brief: make the Board's generative UI production-ready for any course. Today every lesson is one of 10 hand-made stock scenes; there is no generator (design prototype review, 19 Nov).

- **BRD-10 to BRD-14 stay** (v0.2): lessons are written live as scenes from a fixed component library, **answers come from component code, never from the model**, open answers are graded several times, and a failed generation falls back to a verified stock scene.
- **BRD-20 [new] Any card, not 12.** The generator covers every card in the deep goals. Generated scenes are validated, then cached per card and level, so a judge's second visit is instant.
- **BRD-21 [new] A wider component library** for non-maths content: timeline, source quote, argument map, case card, flowchart, chart, code runner. Each still computes its own answers where a rule exists.
- **BRD-22 [new] Plux points.** While speaking, Plux highlights and points at parts of the Board, the way a teacher points at a whiteboard (the brief's HeyClicky pointer).
- **BRD-23 [new] Board beats sync to voice** when voice is on.
- **BRD-24 [new, P2] Plux is wrong on purpose.** Once in some lessons, Plux makes one planted mistake on the Board and a small "Catch it?" chip appears. Catching it is a strong M11 proof (§3.11). The mistake comes from a checked list per skill in the scene's data, never made up live, and it's always shown and fixed before the scene ends, so nobody leaves with the wrong idea.
- **BRD-25 [new, P2] Plux gets quieter as you improve.** On a card at Intermediate or above, she stops narrating each step, her avatar moves to the corner, and she speaks only on a miss or when asked: "You don't need me for this one." Help that suits a beginner gets in the way of an expert (the expertise-reversal effect).

Scene language, system prompt, repair loop and caching: `research/04_voice_tech_genui.md`.

## 3.7 Daily deck and packs

Moved to `03d-rewards-and-comebacks.md` §1 (2026-11-21, to keep this part under the size limit). IDs are unchanged: DLY-01 to DLY-09, PACK-01 to PACK-09.

## 3.8 The trail

The brief: the goal plan as a game-like trail, in our own design, **top to bottom only**, ending in a cup. Design and evidence: `research/05` §5.

- **TRL-01** One journey drawn as a vertical path: branches as stretches, cards as stops, milestones as big stops, semesters as side markers. "You are here" is the first unproven card. Proven stops are solid; Shaky ones fade. Cards shared with another journey show "Counts for {n} goals".
- **TRL-02** **A head start.** A new trail starts with whatever onboarding already proved (the teach-a-junior topic, test-outs) filled in (goal gradient and endowed progress).
- **TRL-03** **The cup** fills with readiness. Tapping it opens 3 to 5 career fun facts, each with a knowledge-base source or labelled "fun fact, unsourced".
- **TRL-04** **The peek.** Past the cup, scrolling resists like a rubber band; pushing through reveals a faded **season 2** of the career (first on-call shift, then senior; ten paying users, then seed, then Series A), labelled "a peek, not a plan". Reachable by trackpad, wheel and keyboard.
- **TRL-05** **The 404.** The very bottom is a playful "you're on your own from here" page, plus one line offering the next goal so an anxious student doesn't read it as being dropped (`research/01` §7).
- **TRL-06** **When the cup fills**: maintenance mode keeps proven cards alive with reviews, and a look back at the path ("{cards} cards, {weeks} weeks, {mocks} mock rounds"). A one-line **letter to future you**, typed at the start, appears here.
- **TRL-08 [new, P2] What Plux isn't teaching you.** Each plan shows a short skip list: goal-only topics left out, each with the reason and its count ("Red-black trees: in {k} of {n} papers, and your goal doesn't need it"). One tap adds a topic back. Syllabus topics are never cut, only made lighter.
- **TRL-07** The trail is a view of the same plan as Plan's Journey tab (v0.2 PLAN-01), never a second data structure. A paused goal keeps its trail with the cup half-full.

## 3.9 Points, streaks and comebacks

Moved to `03d-rewards-and-comebacks.md` §2 (2026-11-21). IDs are unchanged: ECO-01 to ECO-14, WHEN-01, REM-02, CMB-01 to CMB-04.

## 3.10 Copy and character

- **CPY-01** Copy that would ship in the best consumer learning app, throughout: short, specific, warm, funny where it fits. Studied line by line in `research/05_gamification_copy.md`.
- **CPY-02** **Playful, never guilty** (PRN-08 amended). Cheeky reminders, yes. "You let your streak die", "everyone else is ahead of you", countdowns that aren't real: never.
- **CPY-03** **Plux has a character**: a woman mentor with a name, a sense of humour, habits, and a **tone** the student picks: Warm, Crisp or Strict (v0.2 YOU-05, which called them moods). Her **moods** are something else: how she reacts in the moment, set by code from events (`03b` §3.1). She can make small talk and joke, then return to the plan. Full character, boundaries and evals: `03b-plux.md`.
- **CPY-04** No jokes during a check, after a repeated failure, or when a student says something worrying.
- **CPY-05** **Name: Plux** (product lead, 2026-11-19). The product and its agent share the name. Who she is: `03b-plux.md`. Before the name ships: a trademark and app-store check, because a web search found an Indian learning app with a close name ("Class Plx+", `research/05` §10); a near match is a reason to check, not to change.
- **CPY-06** **Voice of the copy:** "the senior two years ahead who actually helps". Funny at the edges (rewards, empty states, the 404), plain in the middle (teaching, plan changes, rules, grades). String deck in Warm, Crisp and Strict, with Hinglish variants: `research/05` §8.
- **CPY-07** One exclamation mark per screen, only when celebrating; never in an error; no "Oops" (amends the copy rule in `.claude/skills/ui-craft/references/colour-copy.md`, `10` Q-COPY). A lint checks it.

## 3.11 Honest about AI

- **AIR-00** **Honest radar** (`research/01` §2.4). Every card carries one static tag, curated at build time from published exposure research and shipped as seed data: *AI-amplified* (AI makes you faster here; learn to use it), *Human edge* (judgement, people, deep reasoning), or *Foundation* (you need it to check AI's work).
- **AIR-01** **An AI-native branch in every journey.** Using AI tools well, checking their output, knowing when not to use them. Proven like any other card.
- **AIR-02** **Spot the AI's mistake** (modality M11): the student finds the error in AI-written code or reasoning. It builds the skill employers now ask for and turns the fear into a feeling of control.
- **AIR-03** **The honest talk.** When a student raises the fear, Plux names it, gives what the knowledge base actually says about their goal, and turns it into one next step. It never says "you'll be fine" and never says "learn AI or be replaced".
- **AIR-04** **An "AI-native version of your role" card** per goal: what the job looks like with AI in it, which cards prepare you, dated and sourced inside the knowledge base (no live web, PS §5).
- **AIR-05** **Solo rate.** "Solved without help" is a stat the student sees and can be proud of. It counters answer-begging, which a large trial linked to lower exam scores (Bastani et al., PNAS 2025), and it builds the self-efficacy that lowers AI anxiety (`research/01` A9).
- **AIR-06** We measure before we claim: a 3-item AI-worry pulse (adapted from a published scale) in the next interview round and optionally in the product.

## 3.11b Small things that carry a lot of data [new, from `research/01` §6]

| ID | Idea | What it gives the engine |
| --- | --- | --- |
| LOOP-23 | **Teach-a-junior opener.** Onboarding asks what the student could teach a junior right now. Every interviewee answered this easily; it starts on a strength and seeds a teach-back proof | A first medium-strength proof in minute one |
| LOOP-24 | **Bet your confidence** [changed, P2]. Before an optional question (a chocolate problem, a quest, a pack challenge), the student can stake points: Sure, Think so or Guessing. Sure and right pays double; sure and wrong loses the stake and opens the full worked answer, because confident errors are the ones fixed best once seen (the hypercorrection effect, Butterfield and Metcalfe 2001). Never on cards the goal needs (PRN-06). It replaces the predict-your-score tap | Claim bias per student, from an act the student can feel |
| LOOP-25 | **How much today?** [changed]. One control at session start with three sizes (5, 10 or 30 minutes, HOME-01), and a small "This week is mad" link under it that turns on campus weather (OUT-12). It replaces the separate energy tap, so there's one way to say "I'm busy", not three. Never stored as a health measure | A daily covariate for drop-off and lesson size |
| LOOP-26 | **Your shape.** Mastery shown as a shape across skill groups, not one number per goal, so a spiky profile looks right | None; it is how the student sees the engine |
| LOOP-27 | **Paths like yours.** Anonymised trajectories of students with the same branch and goal, from coded interviews and synthetic data, labelled as such (v0.2 NOT-06) | Social proof without a ranking |

## 3.12 Settings that shape the journey

| ID | Setting | Values | Default |
| --- | --- | --- | --- |
| LANG-01 | Conversation language | English, Hinglish, Hindi; other Indian languages the model handles | English |
| LANG-02 | Teaching language | English (Board, cards, checks) | English; this is a product rule, not a setting |
| MDL-01 | **Model** | Only models listed in `LLM_MODELS` (GPT-5.6 Luna, Terra, Sol), probed at start-up; unavailable ones are hidden | Luna |
| MDL-02 | **Effort** | Only efforts that model accepts (none, low, medium, high) | low |
| MDL-03 | Per-task defaults | Admin sets a model and effort per call type (narration, grading, scene writing, planning words) | From the eval lab's winners |
| MDL-04 | **Floors** | Grading, plan proposals and scene writing never run below a floor effort set in env; a student's "Quick" applies to chat only | Set from the eval lab |
| — | Session length, tone, resource style (video first or text first), modality preferences | | From onboarding |

The student sees one control, **Quick, Balanced or Deep**, mapped to efforts through env, with a speed hint from our own traces ("usually about 2 s"), never a price. A model menu appears only when more than one model is listed. Voice caps the thinker at low effort for latency. Admin and the eval lab see every model by every effort (`research/04` §4). Judges and the eval lab see the exact model and effort. Every listed model must be GPT-5.x with at least 200K context (endterm guidelines); the prototype's `gpt-6-luna` is replaced. Exact id strings to confirm (`10` Q-MODEL).

## 3.13 Making outside work visible

Plux also finds outside to-dos herself, grounded in the graph and seed data: `04b-board-tools-and-todos.md` Part B.

The brief: work done outside is invisible, so the system can't tell who is ahead or behind. v0.2's outside steps and return checks stay (OUT-01 to OUT-06). v2 adds:

- **OUT-10** **The proof wallet.** 23 of 30 interviewees described real work no course or app records (P8). The student adds it: a rating, a project, a paper, an internship, a certificate, a competition rank, or simply "I did 20 graph problems" (typed or spoken). It is weak on its own, and becomes strong through a check: a short quiz on the linked cards, or a 90-second **viva** on a project scored on a rubric. We cannot fetch outside profiles (PS §5), so our check is the verification (`research/01` A2).
- **OUT-11** **Marks and grades** entered after each exam, by the student or by a judge in admin, re-plan at once [built: score edits re-plan in MVP 1.1].
- **OUT-12** **Campus weather.** The plan knows the campus calendar: mid-sems, end-sems, fest, competition and online-assessment season. In a storm, or when the student taps "slammed this week", the week shrinks to a 5-minute keep-warm dose, the streak counts that dose, and the plan says what slips (P1; `research/01` A3).
- **OUT-14** **CPI runway.** Code works out the semester GPA needed each remaining term to reach the student's target CPI, with an honest "not reachable" when it isn't (P7; `research/01` A4).
- **OUT-15** **After the win.** An offer, an admit or a selection opens the next horizon (fundamentals upkeep, the next exam) instead of ending the plan (P2; `research/01` A5).
- **OUT-16 [new, P2] One question marks it done.** There's no checkbox on outside steps, to-dos or lessons. "Done" is one question on what the step covered, which is the return check (OUT-04) as the only path. A step with nothing to ask, like "book the GRE", gets a plain "Booked" button, the one exception.
- **OUT-13** The weekly reckoning (v0.2 LOOP-10) asks one question: "Anything you did outside that I should know?"

## 3.14 Screens and navigation

**Decided by the product lead, 2026-11-21.** v0.2 had four screens and the Plux dock. v2 has six places in a left rail on desktop, the dock under every one of them, and Admin for judges.

| Place | Its one job | What it holds |
| --- | --- | --- |
| Today | What do I do now? | One thing at a time, in this order: the question (LOOP-28), the one next step [v0.2], then one line, "Also waiting", with counts for the deck, packs and changes, each opening from there. The exam countdown (EXM-02) sits in the header |
| Plan | Where am I going, and why this order? | The trail, the degree view, the skills graph, history [v0.2 + trail] |
| Board | Learn it | Generated lessons [v0.2 + BRD-20] |
| **Arena** [new] | Prove it under real conditions | Mocks, voice interviews and role plays offered for this goal; **Studio** for open work (`03g` §2); past results with feedback |
| **Notebook** [new] | Keep what I learnt | The goal and mix views, every notebook, version history (§3.15) |
| You | What does Plux know about me? | What Plux thinks you know (YOU-10), weeks kept, comebacks and the stamp book (ECO-11, CMB-02), chalk tier (ECO-12), points and the shop, sources, settings, the Quick, Balanced or Deep control |
| Admin and eval lab | For judges | `04` §4.8 |

- **NAV-01 One rail, one framework.** The six places sit in the same order on every screen and share one header, type and spacing system before any place gets its own polish (`design` skill). On a small window the rail folds to icons with labels on hover.
- **NAV-02 The dock is everywhere, and it reads the page.** It knows what's selected (a card, a Board line, a notebook block, a mock result) and answers about that. It holds: typing and voice; attach a file; a side question (`/btw`, LLM_v2 §5); quick capture ("add to my DS notebook: ..."); and **Talk**, which opens Just talk full screen from the dock. Talk is a mode of the dock, not a place (it was a screen in the first v2 draft).
- **NAV-03 The changes tray.** Everything Plux changed or proposed today, newest first, each with Accept or Undo: plan changes, notebook edits, memories, to-dos. It opens from the dock. It's the one place a student checks to see what Plux did (PRN-03).
- **NAV-04 One badge at most.** The rail shows at most one badge at a time, on the changes tray when something waits for a yes. No red dots for streaks, packs or new content (PRN-08).
- **NAV-05 The Notebook is a place and a pane.** The page holds the goal and mix views; the side pane opens on the Board, from the dock and on Arena results. This settles Q-NB-SCREEN.
- **NAV-07 Proof is the number on screen.** Today shows one number, proofs this week, plus the weekly ring. Points, tiers, stamps and packs live on You and in their own moments (the "+{points}" after a pass, a pack opening), never as a row of meters on Today. A student shouldn't have to read twelve numbers to know how they're doing.
- **YOU-10 What Plux thinks you know** [new]. A page on You lists each skill with its proof word, Plux's current belief and why ("2 passes, the last one 18 days ago"). Every row has "That's wrong". Disagreeing never changes the belief by itself; it starts a 60-second check. A pass moves the belief up; a miss shows exactly what was missed. Agents should show what they believe and let people correct it, and every dispute adds evidence.
- **YOU-11 Plux calls your bluff** [new]. A claim the student makes anywhere ("I know recursion", in chat, onboarding or the proof wallet) shows as Not started with "You said you know it" (MOD-08) and one offer: "60 seconds to prove it?" Never a block; "Later" costs nothing. Proving it gives the Called it stamp (ECO-11).
- **NAV-06 Keyboard first.** `/` focuses the dock, `1` to `6` jump between places, `Esc` closes a pane. Shown once, on the first visit.

## 3.15 Notebook [new]

Asked for by the product lead (2026-11-21), all three slices. A student's own notes, made by saving things while they learn, kept tidy by Plux, and changed by asking her. It is called **Notebook** so it never gets mixed up with the institute's class **notes** (the graph's notes, retrieval, citations, R-010).

**Today [built, as a mock].** The design prototype has a "Save to notes" button on Board lines and side answers. Saves go to an in-memory list in the "Words and notes" drawer and are lost on reload (`wbs/1.3-holo-card`, `frontend/src/base/LearnBoard.tsx`, `save()`).

**Evidence [untested].** No coded pain point (P1 to P19, `research/01`) is about students' own notes or what they revise from (searched for notes, revision, cheat sheet, formula sheet and screenshots). How we'd test it: add "Last time you revised for an end-sem, what did you revise from?" to round three (Q-INT).

**NB-01 What a student can save**

| From | What is kept |
| --- | --- |
| The Board | A written line, or a whole scene (its component and props, so it draws again, live) |
| A question (practice, daily deck, rapid fire) | The item id, the student's answer, the right answer, and the worked solution when code has one |
| A timed mock | Nothing during the test (NB-04) |
| A side question (`/btw`) | The question, Plux's answer and its citations |
| The Plux dock | Anything Plux said in the main lane |
| The student | Their own text, typed on the page or in the dock ("add to my DS notebook: ...") |

**NB-02 Blocks, not a page.** A notebook is an ordered list of blocks. Each block has a kind (text, scene, question, citation, own words), a source (card, scene, item, citation or turn id), a skill id, an author (the student, Plux, or saved word for word) and a version. Code draws every block with the Board's component library, so a saved search tree stays a live diagram and a saved question can be tried again. Text is Markdown, rendered by code with raw HTML and links stripped. The model never writes HTML or a URL: links are built from source ids, as with `board_cite` (BT-12). It should feel like a document growing in a side pane while you talk, not like a chat log.

Why not model-written HTML pages: HTML can carry links and scripts (PS §5 egress, BT-12), code can't check it, and it won't match the design.

**NB-03 It sorts itself.** Code files each block under course, unit and skill, in syllabus order, from its skill id. No model call is needed. Three views:

- **Course notebook**, one per course the student has touched (the default).
- **Goal notebook**: the blocks whose skills sit on the goal's route, in route order.
- **Mix**: any set of courses or goals, merged in syllabus order ("one notebook for DS and Algorithms").

A block with no skill (own words, say) waits under "Loose" until Plux proposes a home for it.

**NB-04 Mocks.** No saving while a timed mock runs, so the test stays a test. The student can flag a question quietly. On the results screen after submitting (Arena's past results with feedback, §3.14), flagged questions and wrong answers offer Save, with the right answer and what went wrong.

**NB-05 Living, but the student's own.** Plux keeps notebooks tidy: she merges duplicates, writes a short summary at the top of a unit, adds a line like "you got this wrong twice", and links ideas across courses. Every change she makes is a **proposal shown as a diff**, with Accept, Decline and Edit. Each notebook keeps a version history with undo.

- Plux never changes a block the student wrote without a yes, and never deletes one.
- Every sentence she writes must trace back to a block's source or to the retrieved class notes. The same validators as a main turn apply (LLM_v2).
- To edit by asking: with a notebook open, the student types in the dock ("make the trees part shorter", "add today's AVL rotations") and gets one proposal (PRN-03).
- Engineering: edits go through the existing `propose_change` with a new kind, `notebook`, whose args are the ops (add, move, merge, rewrite, summarise). Code validates them, shows the diff and applies them after the student accepts (Q-NB-TOOL). This reuses the propose-then-apply path on purpose; it isn't a tool-count limit (the ceiling is now twelve, AGT-02). Side turns can call `search_notes`, `recall` and `remember` and write only a memory, so saving a side answer to a notebook is a button, not a tool call.

**NB-06 Never proof, both ways.** Saving or reading a note is not evidence of mastery (PRN-01). The mastery dot beside each skill heading comes from the engine, not from the notebook. And the notebook must not leak into proof:

- The Notebook pane is closed during rapid fire, any check and any timed mock, as hints are.
- Trying a saved question again from the notebook is practice: it logs no evidence.
- A question saved with its answer showing is never served to that student as one of a skill's proof questions; another item from the same family is used (Q-NB-PROOF, stream 5).

**NB-07 Mistakes come back.** No second schedule: the engine's review ladder already decides when a skill is due (DLY-01, `03d` §1). When it is, the daily deck shows the student's own saved mistake on that skill first, as a reminder, and then a fresh question from the same family for the actual check (NB-06).

**NB-08 Cheat sheet as a view.** CHT-01 (`03c`) becomes a Notebook view. Asking for "one page for end-sems from my DS notebook" picks the student's weak spots and the past-paper patterns, lays them out with code, and downloads the page to the student's machine. Nothing leaves it.

**NB-09 Make me notes.** The student can ask for notes they never saved: "make notes for DS unit 3", "notes for my AI goal", "one set across DS and Algorithms". Plux drafts a notebook from the graph's class notes, ordered by syllabus, with the student's weak skills first and their saved blocks folded in. Every sentence cites a class note, and the draft arrives as one proposal, like any edit (NB-05). A skill with no class notes says so instead of being filled by the model.

**Small rules.** An empty notebook says in one line what to save and where the button is. Saving the same thing twice keeps one block, marked "Saved" (as in the prototype). In the Board drawer, "From the class notes" stays and is labelled by origin. Notebook text is the student's data: the eval lab's hidden students get synthetic notebooks only.

**NB-10 Settled limits** (product lead, 2026-12-06, T301). These close the five gaps found while wiring slice A.

- **Saving what Plux said (NB-01).** A saved dock turn becomes one block: kind `citation` if the turn cited class notes, `text` if not; author **saved word for word**; source is the turn id; the turn's citations come with it. Code files it under the first skill the turn retrieved; with none, it goes to Loose. A side answer (`/btw`) is saved the same way, as kind `citation`. There is no sixth block kind.
- **Units (NB-03, NB-05).** The unit comes from the course graph: each skill's parent unit in the syllabus. A skill with no unit is filed under its course's "Other" unit. A course appears as a book only once the student has saved something to it.
- **Plux's edits (NB-05).** One proposal touches one notebook and at most 8 blocks. Plux proposes unasked only when a notebook is opened, at most once per notebook per day, and only into the changes tray (NAV-03), never as an interruption. A proposal the validators reject is never shown; the dock says it couldn't make that change safely. A proposal whose blocks changed after it was made is dropped as out of date, never applied.
- **The basics.** The server is the store (`/api/students/{sid}/notebook`, versioned rows). The browser keeps an unsent queue: a save that fails stays on screen marked "Not saved yet" and retries. Removing a student's block asks for a yes first, and the removal is a new version, so history and restore still bring it back. Export: "Download my notebook" writes every block as one Markdown file to the student's machine (as NB-08: nothing leaves it). Privacy: notebook text never goes into memory or logs (logs carry block ids only). It reaches a prompt only when the student asks about or edits a block in the dock, and only the blocks in question. The dock's sensitive-topic rules apply to those requests. Empty states: an empty book says what to save there and where the button is; an empty search says nothing matched and offers to clear it; a course with no class notes says Make me notes can't draft it.
- **The learning link (NB-06, NB-07).** The Notebook feeds learning in exactly two ways, both through the engine. A saved mistake on a skill moves that mistake to the front when the engine says the skill is due (NB-07); it never changes the schedule. A line like "you got this wrong twice" is read from engine evidence, never from model memory. Nothing else in the Notebook reaches mastery, plans or rewards.

**Slices** (rows R-178 to R-186, `05b` §5b.6; day estimates [untested]):

| Slice | What | When | About |
| --- | --- | --- | --- |
| A | NB-01 to NB-04 and NB-06: saving everywhere, course notebooks sorted by code, mock review | S2 | 2 to 3 days |
| B | NB-05 and NB-09, plus goal and mix views: Plux's proposals from the dock, diff, undo, notes made on request | S3 | 4 to 5 days |
| C | NB-07 and NB-08: mistakes in the daily deck, cheat-sheet download | S3 | 2 days |

## 3.16 Exam-aware: past papers and the countdown [new, product lead 2026-11-21]

The prototype hinted at both: a hard-coded "4 of last 5 papers" line and a countdown to the mid-sem. Both become real, from data we already hold.

**EXM-01 What this course's papers asked.** On a card, code shows how often the institute's own papers asked about that skill: "In {n} of our {m} past papers." The years show on hover

- The data: 1,740 CSE past-paper questions, 1,128 of them with a year (`ops/insights/I-404`). Skill tags were made by a model and nobody has checked them, so accuracy is [untested].
- Shown only when the course has at least 3 dated papers, the skill was asked at least twice, and a spot check of that course's tags passes (bar: 18 of 20 tags right, stream 4). Otherwise the line doesn't appear. We never write "will come up" or "important"; only the count.
- Needs: each question linked to its paper and course. The 120 exam papers in the sources suggest it exists; stream 4 confirms before S2.
- It feeds four things: exam weighting in the plan (often-asked skills come earlier before an exam), Plux's lines ("This course's papers asked this {n} times. Start here?"), the cheat sheet (NB-08), and practice labels ("past paper, {year}", R-165).

**EXM-02 The countdown, only to real dates.** From the campus calendar (OUT-12) and the student's courses, Today and the top of the rail show the next exam: "DS mid-sem in {days} days."

- Real dates only (CPY-02). If we don't know the date, there's no countdown; Plux asks once ("When's your DS mid-sem?") and keeps the answer as the student's.
- No red, no "hurry", no ticking seconds. The number is a fact, not a threat.
- In the last {exam_mode_days} days the plan switches to exam mode for that course: review its cards, Shaky ones first, then by EXM-01 counts, with past-paper items before generated ones.
- After the date, the countdown goes away and Plux asks one thing: "Which topics came up?" The answer is a weak signal for EXM-01's next term, never proof.

**EXM-03 What this paper usually asks** [new]. When a course has a countdown (EXM-02), the course gets one view: its topics ranked by EXM-01's counts, each with the student's own proof word next to it ("Trees: in {k} of {n} papers. You: In progress."), and one button, "Mock this paper", that builds a timed mock in that paper's format from past-paper items first (M4, MOCK-01). The countdown says when; this says what. Same gates as EXM-01, and the same rule: "how often it came up", never "will come up", and no syllabus topic is hidden. Spike before S2: rank topics on a course's older papers and check the newest one; bar: the top 5 topics cover at least half of the newest paper's marks.
