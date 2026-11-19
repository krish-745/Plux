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

Plux may *suggest* a re-check in conversation ("want me to see if Recursion stuck?"), but only code triggers one. This answers the brief's "diagnostic is not one-time".

**LOOP-21 Time to value [new].** Targets, all [untested], measured in the eval lab on the 30 held-out students and in hallway tests:

- First moment the student thinks "it found something I didn't know": **under 5 minutes** from sign-up (v0.2 had 10 for first proof).
- A usable picture of the leading journey (belief certain enough that week one's plan stops changing): **within 3 sessions**.
- First proven card: **within the first session** for a student who claims something true.

**LOOP-22 Lesson size fits the student [new].** The student still picks 5, 10 or 30 minutes (v0.2 HOME-01). Inside that, code sizes each step from the student's own history: when sessions of a length keep getting abandoned, the next ones get shorter steps and an earlier check; when they keep finishing early, steps grow. Drop-off points (which beat of which lesson students leave at) are logged for every lesson and fed to the eval lab. Method: `research/03_engine_evals.md`.

## 3.2 Mastery levels a student can see and climb

The brief: show mastery as beginner, intermediate or hard, and push the student up a level.

**MOD-01 Three levels on every card [new]:** **Beginner, Intermediate, Advanced.** ("Hard" reads as a difficulty, not an achievement; we use Advanced. `10` Q-LVL.)

| Level | Reached when (default; a card may set its own) | Proof state it maps to (v0.2) |
| --- | --- | --- |
| Beginner | Passed checks on the easier items, help allowed | Practising |
| Intermediate | v0.2's bar: two strong passes on different items, one an unseen variant done alone, at medium difficulty | Proven |
| Advanced | Intermediate, plus one pass on a hard item (top quarter of that skill's difficulty) and one timed or interleaved pass (a timed set, a mock or an interview answer), inside the review window | Proven, Advanced badge |

- **MOD-02** Difficulty is a **percentile within the skill**, from the item's calibrated difficulty (Elo, later IRT, `04` §4.2). A brand-new item starts from its author's or generator's estimate and moves with real answers.
- **MOD-03** **The goal sets the level it needs**, from the goal graph's existing `needs` weight (`research/02` §6): weight 1.0 asks for Advanced, 0.7 Intermediate, 0.4 Beginner, 0.2 read only. So a core software skill asks for Advanced and a background one only for Beginner. Readiness counts a card as done at the goal's level. Going beyond is a stretch, paid in points (v0.2 PTS-07).
- **MOD-06** **Levels need questions.** Each level needs two different questions in its band and format (`research/03` §2.2). A card that can't support a level shows "not checkable yet", never a level it can't back (D019).
- **MOD-07** Difficulty bands use a stored raw score frozen per bank version, because the stored 1 to 10 value is a rank that moves whenever an item is added (`research/02` §6).
- **MOD-04** **The push up.** After a card reaches Intermediate, Plux offers the next level once, with what it buys ("Advanced on Graphs is what round one actually asks"). It never nags.
- **MOD-05** Levels can fall. A failed review drops one level, not to zero (v0.2 CARD-11).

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
| M10 | Daily problem | One hard problem a day (§3.7) | Strong if right | Code |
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

Then the student's own record adjusts it: someone who freezes in voice gets text-first interviews and a gentler ramp; someone who aces quick checks gets pushed to timed and spoken modalities sooner. **MOD-12** A student can always ask for any modality; the defaults only decide what is offered.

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

Scene language, system prompt, repair loop and caching: `research/04_voice_tech_genui.md`.

## 3.7 Daily deck and packs

The brief: swipeable revision cards, daily hard problems (Kota-style "chocolate" problems), occasional insider tips and challenges, and packs that open after a wait. Full design: `research/05_gamification_copy.md` §3.

**The Daily Deck.** 3 to 5 cards a day, about 5 minutes, built by code and seeded by student and date, so the same state gives the same deck.

| ID | Slot | Swipe right | Swipe left |
| --- | --- | --- | --- |
| DLY-01 | **Recall** (1 to 3): due reviews from the ladder, prerequisites first | Flips to **one quick question**. Only a pass holds the review and counts for the streak. A swipe alone never moves proof (PRN-01) | Review rung drops; a short lesson offered for later. Nothing lost |
| DLY-02 | **Chocolate problem** (1, optional): one harder problem on a topic the student has already proven, with a copyable, spoiler-free result line | Opens it. Strong evidence if right | Skipped; no penalty |
| DLY-03 | **Outside check-in** (0 to 1): an outside step whose date has passed | "Did it", then one return check | The step moves; Plux asks if the week needs re-balancing |
| DLY-04 | **Insider card** (about 2 days a week): sourced "how it actually works" knowledge for the goal. **Every one cites the knowledge base**; no invented insider facts | Saved to the card back | "Meh" tunes which kinds appear |
| DLY-05 | **Quest** (about 1 day a week): a challenge with a **true** deadline (an exam, a form closing) | Accepted; sits on the desk with its date | Declined for the week |

- **DLY-06 Calibration** [new data point]: the share of "got it" swipes that pass their question, rolling 30 days. It shows on You ("You know what you know: 8 in 10") as an early read **after 20 judgments**, and feeds the engine (weighting the student's claims) **only after 50**, because the measure is unreliable before that (`research/05d` §8). A lever in admin.
- **DLY-08 One follow-up question per card per day.** More recalls in one sitting add little; spacing does the work (`research/05d` §8).
- **DLY-09 No card subtype twice in 3 days** (insider topics, quest kinds, cosmetics), because rewards satiate after 2 or 3 repeats (`research/05d` §8).
- **DLY-07** When a due topic has no question, the recall card becomes a two-line **teach-back** graded on the say-back checklist, so the deck grows the bank instead of failing on it.

**Packs.**

| ID | Pack | Rhythm | Charges when [untested thresholds] | Holds |
| --- | --- | --- | --- | --- |
| PACK-01 | Bronze | Every 3 days | 2 proof-days in the window | Insider cards, a chocolate problem, a cosmetic chance |
| PACK-02 | Silver | Every 7 days | 4 proof-days; rest days and exam freezes count as kept | A quest, an elite insider card, a streak freeze, a cosmetic |
| PACK-03 | Gold | Every 30 days | A milestone passed, or 12 proof-days | A **boss challenge** (mock-round sized), a guaranteed foil card, a special role play, a recap of the month |

- **PACK-04 Packs charge on proof, not on time.** The timer sets the rhythm; proof fills it. Nothing is paid for logging in (v0.2 PTS-06).
- **PACK-05 Never anything the goal needs, never sold** (v0.2 PTS-01, PTS-14). Contents are listed on long-press, gold guarantees a foil, and there are no hidden odds.
- **PACK-06 Deterministic contents**, drawn when the pack charges, seeded by student and pack, weighted to the student's open gaps. It feels like a surprise and still replays identically for judges (v0.2 M-06). Unopened packs redraw when the goal changes.
- **PACK-07** **No shelf cap; charging never pauses**, and nothing expires (`research/05d` §8: the game we borrowed the cap from removed it in 2025).
- **PACK-08 Admin clock.** Judges can advance a student 1, 3, 7 or 30 days in one click, the only way to see a silver or gold pack, review fading and streak freezes in one sitting.

## 3.8 The trail

The brief: the goal plan as a Duolingo-like trail, but our own design, **top to bottom only**, ending in a cup. Design and evidence: `research/05` §5.

- **TRL-01** One journey drawn as a vertical path: branches as stretches, cards as stops, milestones as big stops, semesters as side markers. "You are here" is the first unproven card. Proven stops are solid; review-due ones fade. Cards shared with another journey show "counts for 2".
- **TRL-02** **A head start.** A new trail starts with whatever onboarding already proved (the teach-a-junior topic, test-outs) filled in (goal gradient and endowed progress).
- **TRL-03** **The cup** fills with readiness. Tapping it opens 3 to 5 career fun facts, each with a knowledge-base source or labelled "fun fact, unsourced".
- **TRL-04** **The peek.** Past the cup, scrolling resists like a rubber band; pushing through reveals a faded **season 2** of the career (first on-call shift, then senior; ten paying users, then seed, then Series A), labelled "a peek, not a plan". Reachable by trackpad, wheel and keyboard.
- **TRL-05** **The 404.** The very bottom is a playful "you're on your own from here" page, plus one line offering the next goal so an anxious student doesn't read it as being dropped (`research/01` §7).
- **TRL-06** **When the cup fills**: maintenance mode keeps proven cards alive with reviews, and a look back at the path ("41 cards, 6 weeks, 3 mock rounds"). A one-line **letter to future you**, typed at the start, appears here.
- **TRL-07** The trail is a view of the same plan as Plan's Journey tab (v0.2 PLAN-01), never a second data structure. A paused goal keeps its trail with the cup half-full.

## 3.9 Points and streaks

v0.2's rules stay (PTS-01 to PTS-14). Changes, from `research/03` §2.8 and `research/05` §3:

- **ECO-01 Harder proof pays more.** Points per pass are multiplied by (2 − the engine's predicted chance of a right answer), so a hard pass pays more than an easy one; each item still pays once. Level-ups pay a bonus [untested values].
- **ECO-02 Spending:** extra bronze packs, deeper cards (v0.2), streak freezes, card art and Plux cosmetics, extra role-play characters beyond what the goal needs. Nothing a points purchase does changes proof or readiness.
- **ECO-03 Hints, the brief's ask, reconciled with PRN-06.** Three research tracks proposed three shapes. Recommendation: **hints and "just show me" stay free on every card the goal needs; hints cost points only on optional cards** (chocolate problems, quests, pack challenges). The goal never sits behind a price, and points get the sink the brief wants (`10` Q-HINT).
- **WHEN-01 When-then plan** [new]. After the first proof in onboarding, Plux asks one question: "When will you do your daily deck? Pick a moment, not a time" (after dinner, on the bus, before bed, between classes). The deck and the greeting follow that moment; after 7 days the moment is inferred from real session times; if the student misses their own moment 3 days running, Plux offers to change the moment, never the goal. Implementation intentions are among the larger effects in behaviour research, larger where self-regulation is hard (Gollwitzer and Sheeran 2006), which is exactly the "zero practice last week" pattern (`research/05d` §8).
- **ECO-07 The habit milestone is day 66**, the median time for a habit to plateau (Lally et al. 2010; "21 days" is a myth). Days 1 to 66 are the window the product must protect.
- **ECO-04** A streak day counts on one check, one review or one daily-problem attempt. It freezes on exam days and holidays (v0.2 PTS-11), and campus weather shrinks the day's bar instead of breaking it (OUT-12). **Comeback:** a broken streak is restored once a month after 2 proof-days in 3.
- **ECO-05 No ranked leaderboards** (v0.2 NOT-04; coaching-stress evidence in `research/05` §4.4). Competition is against yourself: a **ghost run** races your own best on a timed set. [proposal] A shared **batch goal** that everyone on the same goal fills together each week.
- **ECO-06 The stop rule.** When the day's time budget is spent, Home says so and offers nothing more. No other study app tells you to stop.

## 3.10 Copy and character

- **CPY-01** Duolingo-grade copy throughout: short, specific, warm, funny where it fits. Studied line by line in `research/05_gamification_copy.md`.
- **CPY-02** **Playful, never guilty** (PRN-08 amended). Cheeky reminders, yes. "You let your streak die", "everyone else is ahead of you", countdowns that aren't real: never.
- **CPY-03** **Plux has a character**: a woman mentor with a name, a sense of humour, habits, and three moods the student picks (v0.2 Warm, Crisp, Strict). She can make small talk and joke, then return to the plan. Full character, boundaries and evals: `03b-plux.md`.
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
| LOOP-24 | **Calibration game.** Before a check, one tap predicts the score; the gap is shown back | Claim bias per student, a cheap and rich signal |
| LOOP-25 | **Energy tap.** "Fresh", "okay" or "fried" at session start sizes today's unit. Never stored as a health measure | A daily covariate for drop-off and lesson size |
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
| — | Session length, voice mood, resource style (video first or text first), modality preferences | | From onboarding |

The student sees one control, **Quick, Balanced or Deep**, mapped to efforts through env, with a speed hint from our own traces ("usually about 2 s"), never a price. A model menu appears only when more than one model is listed. Voice caps the thinker at low effort for latency. Admin and the eval lab see every model by every effort (`research/04` §4). Judges and the eval lab see the exact model and effort. Exact model ids are to confirm: the brief says "GPT 5.6 Luna", the prototype's `.env.example` says `gpt-6-luna` (`10` Q-MODEL).

## 3.13 Making outside work visible

Plux also finds outside to-dos herself, grounded in the graph and seed data: `04b-board-tools-and-todos.md` Part B.

The brief: work done outside is invisible, so the system can't tell who is ahead or behind. v0.2's outside steps and return checks stay (OUT-01 to OUT-06). v2 adds:

- **OUT-10** **The proof wallet.** 23 of 30 interviewees described real work no course or app records (P8). The student adds it: a rating, a project, a paper, an internship, a certificate, a competition rank, or simply "I did 20 graph problems" (typed or spoken). It is weak on its own, and becomes strong through a check: a short quiz on the linked cards, or a 90-second **viva** on a project scored on a rubric. We cannot fetch outside profiles (PS §5), so our check is the verification (`research/01` A2).
- **OUT-11** **Marks and grades** entered after each exam, by the student or by a judge in admin, re-plan at once [built: score edits re-plan in MVP 1.1].
- **OUT-12** **Campus weather.** The plan knows the campus calendar: mid-sems, end-sems, fest, competition and online-assessment season. In a storm, or when the student taps "slammed this week", the week shrinks to a 5-minute keep-warm dose, the streak counts that dose, and the plan says what slips (P1; `research/01` A3).
- **OUT-14** **CPI runway.** Code works out the semester GPA needed each remaining term to reach the student's target CPI, with an honest "not reachable" when it isn't (P7; `research/01` A4).
- **OUT-15** **After the win.** An offer, an admit or a selection opens the next horizon (fundamentals upkeep, the next exam) instead of ending the plan (P2; `research/01` A5).
- **OUT-13** The weekly reckoning (v0.2 LOOP-10) asks one question: "Anything you did outside that I should know?"

## 3.14 Screens

v0.2's four screens and one agent stay (Today, Plan, Board, You, plus Plux dock). v2 adds:

| Screen | What it holds |
| --- | --- |
| Today | The one next step [v0.2], the daily deck, packs waiting, change cards |
| Plan | The trail, the degree view, the skills graph, history [v0.2 + trail] |
| Board | Generated lessons [v0.2 + BRD-20] |
| **Arena** [new] | Mocks, voice interviews and role plays offered for this goal; past results with feedback |
| **Talk** [new] | Just talk, full-screen voice |
| You | The student's model, sources, settings, model and effort picker |
| Admin and eval lab | `04` §4.8 |
