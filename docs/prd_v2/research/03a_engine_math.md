# PRD v2 research, track 3a: the deterministic engine math

Part of track 3. The index, interview evidence, decisions, requirements, questions and sources are in `03_engine_evals.md`; evals and the admin lab are in `03b_evals_lab.md`. Numbers come from repo decisions, insights or cited sources; anything else is marked [untested]. Every number here is a starting point to be hill-climbed, not a fact (the brief asks us not to anchor).

## 1. What exists today

| Piece | State | Where |
| --- | --- | --- |
| Ability per skill: θ and variance, weighted 3PL update, 2–3 fixed Newton steps | Built, tested on Postgres | prototype 2 `belief.py` |
| Evidence weight: 0.7 per hint, slow-answer factor, rapid wrong guess dropped, first attempt only, total scores spread at the paper's median difficulty | Built | `evidence.py`, ARCHITECTURE 5.2 |
| Guessing floor by format: MCQ 1/options (else 0.25), multi-select 0.10, numeric/open 0.02 | Built | `item_params.py` |
| Memory: FSRS-6, desired retention 0.90; forgetting widens uncertainty and never lowers θ | Built | `memory.py` |
| Proven: cautious estimate (75% lower edge) ≥ 0.80 on a typical question, 2 different questions passed, last answer not a miss | Built | `mastery.py` |
| Question calibration: seed b from the 1–10 rank, nightly Newton batch, max shift 1.5, bank mean anchored | Built | `calibrate.py`, ARCHITECTURE 12 |
| Starting guess redesign (population prior plus precision-weighted pulls), adaptive diagnostic, prerequisite spreading | Design only | ONBOARDING.md |
| Practice difficulty targeting (70–85% band), confidence, ease-down ladder, time and attempts | Proposal | `engine/ADAPTIVE_DIFFICULTY.md` |
| Review timing: the fixed ladder 1, 3, 7, 14, 30, 60, 120 days | Agreed (D017), backed by I-505 | `engine/review.py` |
| Proof rule while the bank is thin | Historical D019 proposal: fast-K bar + Elo. Proof-3 sets the current rule (`04e` §1) | D019 |
| Synthetic students: 63 profiles (60 generated plus 3 personas) with hidden truth, 21 edge tags, 99% pairwise coverage | Built | `evals/students/` on `wbs/2.1-synthetic-profiles` |
| Eval harness: 12 bars (calibration, monotonic, decay, recovery, determinism and others), proposed scorecard with 10 hard gates | Built, scorecard proposed | `evals/` on `wbs/2.2-harness` |
| Langfuse: harness traces, backend spans, LLM generations; off without keys | Built, no live server yet; no app code attaches scores | D015, `wbs/7.1-tracing`, `wbs/6.1-llm-tracing` |
| Admin page | Built in prototype 1.1: needs-attention view, students, edits of student, score, course and question with an audit log, fast-forward, twins (compare), situations (presets), checks run, onboarding, coverage, cost. 6.1 has a model panel (model picker, fake mode) and a call log | `prototype/api/admin.py`, `admin_edit.py` (`wbs/2.5-prototype-1-1`); `frontend/src/admin-test/` (`wbs/6.1-integration`) |
| Percentile difficulty, mastery by question type | Not on the research branch: the only percentile is the 25th-percentile cautious bound in prototype 1 | grep of `wbs/5.1-research` |

**Drift to settle (flagged, not resolved here):** prototype 2 runs FSRS-6 while D017 locks the ladder (I-505 backs the ladder); D019 is still proposed; three mastery bars coexist (0.8 in profiles and prototype 2, 0.70 in T020, "bar met" in CARD-09); D018's 20 to 60 minute micro-topic vs bite-sized lessons (2.6); PTS-08 vs points buying hints (2.8).

## 2. The core math, v2

### 2.1 One scale, three readings of difficulty

Students and questions share prototype 2's logit scale (θ for ability, b for difficulty). "Percentile difficulty" is a way to read that scale, not a second model.

| Reading | Formula | Used for |
| --- | --- | --- |
| Chance for this student | P = c + (1 − c)·σ(a(θ − b)) | Picking the next question (target P by intent, 2.3) |
| Question percentile within its skill | rank of b among the skill's calibrated questions, 0–100 | Levels (2.2), copy ("harder than 70% of questions on this"), bank coverage reports |
| Student percentile in the cohort | rank of (θ − b_ref) among students who answered on that skill, shrunk toward 50 when fewer than 30 answered [untested] | "Ahead or behind" on Plan, the PS's "who's ahead", leaderboards if any |

Converting a share-correct p into b: for a 1PL question answered by students near θ = 0, b ≈ −logit(p). Use a Beta-shrunk p, never raw p on a handful of answers [untested]. Percentiles only mean something once a skill has several calibrated questions, so with 0–2 questions per skill the percentile reading is hidden.

### 2.2 Levels: beginner, intermediate, hard

The brief wants a level shown and a push to the next one. Use the existing Proven test with the reference point moved. A level k holds when σ(a_ref(θ − 0.674·√var_eff − cut_k)) ≥ 0.80 and two different questions at or above that band were passed, the latest not a miss.

| Level | cut_k | Extra condition | Questions it needs |
| --- | --- | --- | --- |
| Beginner | b_ref − 1 | None; hinted passes count at reduced weight | 2 different with b ≤ b_ref − 0.5 |
| Intermediate | b_ref | None. **This is exactly today's Proven rule**, so readiness (CARD-13) does not change | 2 different (as today) |
| Hard | b_ref + 1 | One of the passes is timed, from a mock, or a produce-the-answer format (numeric, code, proof) | 2 different with b > b_ref + 0.5 |

Cuts and band edges are [untested]. A level is held until a review at that level fails, as Proven works today.

**Bank cost.** All three levels need about 6 questions per skill (2 per band). Today most goal skills have 0 to 1 (D019). So: Intermediate first, Beginner and Hard only where the band has questions. A skill with 0 to 1 questions shows "not checkable yet" ("checked once" in D019 option 2), asks for a generated variant (2.10), or lets a mock or milestone item count. Never award a level the questions cannot support.

**Mastery by question type** becomes a small matrix stored per skill: format × band → passes and last date. θ stays one number per skill; splitting θ by format would need several times the questions [untested]. The matrix is what Hard reads and what the Professor explains ("you've done these as MCQs; try one where you write the answer").

### 2.3 Which question next: target success by intent

ADAPTIVE_DIFFICULTY 4.1 proposes a 70–85% band for practice. The "85% rule" (Wilson et al. 2019) was derived for gradient-descent learners on two-choice tasks, so treat it as a prior, not a law.

| Intent (PACE-04 derives it from the card) | Target P | Why |
| --- | --- | --- |
| Diagnose or placement | Most information: P near (1 + c)/2 | One answer teaches us the most there |
| Learn (new card) | 0.80 [untested] | Success keeps the student going |
| Practise | 0.75 [untested] | Slightly harder, after the teach step |
| Review | 0.85, but on a question **different from the proof questions** | I-502 #4: reviews caught only 3 of 21 faded topics |
| Stretch (push to the next level) | 0.60 at the next band [untested] | The level push the brief asks for |
| Mock test | The exam's blueprint, not the student | A mock measures, it does not adapt |

Ties break on a fixed hash of (student, skill, question). Same state, same pick (M-06). The same picking code serves the diagnostic, test-outs (CARD-12), practice and reviews with different settings, as ONBOARDING.md §1 already plans.

### 2.4 Time to calibration, and diagnosing again

**The bound.** With a = 1, one question carries at most 0.25 units of information, so 12 questions on one skill give a standard deviation near 0.55 at best (I-501). A whole goal cannot be measured in 12 questions. The honest promise is a rough map that sharpens in practice (ONBOARDING §2).

**So measure calibration by decisions.** Define time to calibration (TTC) as the number of answers until the sort of the goal's first-two-weeks skills into skip, learn or locked stops changing: two answers in a row with no skill changing bucket. In simulation, also score that sort against the sort from true ability. This replaces "SD below a bar", which never fires within 12 (I-501).

**What shortens TTC, in order of expected gain:**
1. **The student's own general level** (ONBOARDING §4, "the biggest gain"): untested skills start near the student's level, not the typical student's.
2. **Decision-weighted picking** (ONBOARDING approach 4): ask where an answer could flip a bucket.
3. **Prerequisite spreading, one-way** (approach 3a): pass an advanced skill and its basics move. Math Academy and ALEKS work this way.
4. **"I haven't covered this"**: a full-weight miss with no guessing, so a fresh student does not burn 12 questions.

**Targets.** M-07 (12 or fewer questions to a usable diagnosis) and M-02 (first proof in under 10 minutes) stay. Add TTC ≤ 12 answers for 80% of simulated students [untested] and report minutes alongside.

**Diagnose again, deterministically.** One-off diagnostics go stale. Trigger a 3-question mini-check on a skill area when any of these fire:

| Trigger | Rule |
| --- | --- |
| Forgetting | Recall from the active scheduler (today the ladder's bucket level, which tracked hidden recall within 0.013 to 0.021 in I-505; FSRS later) drops below 0.85 on a goal skill the plan relies on this week |
| Drift | A one-sided CUSUM on residuals (y − P) over the last 20 answers on the area crosses a set limit: the model has been wrong in one direction for a while [untested limits] |
| New outside evidence | A grade entered, a mock test, a semester advanced, a goal changed (the admin time machine fires these too) |
| Long gap | 21 or more days with no answer in the area [untested] |
| Student asks | "Find my gaps" (ONB-20) |

CUSUM is a standard change-detection rule, cheap and explainable ("we kept being surprised, so we checked again").

### 2.5 More data points: the event schema v2

Prototype 2 logs right or wrong, hints, time, attempt, weight, θ and variance before and after, R, the FSRS grade and due dates, with config, FSRS and question versions (ARCHITECTURE 3, 11). Add:

| Level | New fields | What they feed |
| --- | --- | --- |
| Answer | time to first action; answer changed (count); hint rung reached; confidence tap (sure / not sure); "haven't covered"; misconception tag when a known wrong option was picked; format; band; percentile; was it unseen; was it timed; input mode (typed, voice) | Evidence weight, levels, misconception reviews, speed model |
| Session | start, end, planned vs done minutes, bites started and finished, the step where they left, tab-away count, time of day, device | Bite length (2.6), drop-off (2.7), scheduling |
| Plan | change shown, accepted, declined with reason ("Not this"), undone | Personalisation, M-10 |
| Engagement | cards swiped (done or not), packs opened, points earned and spent, streak events (kept, frozen, broken, repaired) | Economy (2.8), retention |
| Outside work | self-logged item (e.g., a practice-site problem), linked skill, claimed result | Weak evidence only (PS 2.2) |
| Modalities | mock test per section and per item; mock interview rubric scores; say-back result | Evidence (2.9) |

**The confidence tap is the cheapest alpha.** One tap after each answer gives four cases:
- Right and sure: full weight.
- Right and not sure: a likely guess or a shaky skill, so a lower weight and an earlier review [untested weight].
- Wrong and not sure: a normal miss.
- Wrong and sure: a misconception. Errors made with high confidence are corrected more readily once shown the answer (the hypercorrection effect, Butterfield and Metcalfe 2001). Show the explanation now and schedule an early review.

Over time it also yields a calibration score per student (are they right when they say they're sure?). That is a metacognition signal the Professor can talk about, and a profile lever.

**Speed.** Model log time per question as question time intensity minus student speed (van der Linden's lognormal model), fit nightly like calibration. It flags "right but very slow", which matters for timed exams and the Hard level.

### 2.6 Bite-sized lessons, sized per student

D018's micro-topic (L3) is 20–60 minutes and proven by 1–3 short questions. Keep it as the unit of mastery. Split delivery into **bites**: one idea plus one check, about 5 minutes. Guo, Kim and Rubin (2014, 6.9M edX sessions) found engagement falls off for videos past about 6 minutes.

Personal bite length L:
- Start at 5 minutes [untested].
- After each session, L ← clamp(0.8·L + 0.2·(median finished-bite minutes over the last 5 sessions), 3, 12) [untested].
- Two abandoned bites in a row: L − 1 minute and switch to a lower-load format (worked example first, ADAPTIVE_DIFFICULTY 4.3).
- Three finished sessions in a row with time left: L + 1 minute.

Bites per day = available minutes today / L, minus the revision share (I-505: a 10% revision share lifted the 45-day exam mark by about 0.28 in simulation; 20% added only 0.01 to 0.02 more).

### 2.7 Drop-off risk

A deterministic risk score per student, computed daily. Start with set weights and fit them once real data exists.

risk = σ(β0 + β1·days since last answer + β2·(sessions this week vs their usual) + β3·abandoned bites share + β4·recent accuracy drop + β5·broken streak in the last 3 days + β6·declined plan changes) [untested weights]

MOOC studies predict a stop one week ahead from activity features with AUC reported at 0.88 to 0.95 (Taylor, Veeramachaneni and O'Reilly 2014; secondary reading), so these features carry signal. Interventions, cheapest first, each logged as an event:
1. Shrink tomorrow's bites and pick an easier first question (P 0.85).
2. An automatic streak freeze (PTS-11 already freezes on exam days).
3. Switch modality (a daily-problem card instead of a lesson).
4. An implementation-intention prompt ("When will you do 5 minutes tomorrow?"). The original meta-analysis found d = 0.65 (Gollwitzer and Sheeran 2006). Bias-corrected re-analyses report much smaller effects, so expect a modest one.
5. The Professor checks in, in yap mode, without pushing the plan.

### 2.8 Points, streaks and packs

PTS-01 to PTS-14 already define a proof-based economy. Keep its spine (points only from proof; each item pays once; nothing for time or logins). One addition:

**Points pay more for harder proof.** PTS-02 pays 10 × card weight × streak multiplier. Multiply by (2 − P), where P is the chance the engine gave before the answer [untested]. An easy pass (P 0.9) pays ×1.1, a hard one (P 0.4) ×1.6. Each item still pays once (PTS-05), so grinding easy items pays nothing extra. Level-ups pay a bonus: Beginner 20, Intermediate 30, Hard 50 [untested].

**Hints, packs and streaks belong to the gamification track** (`05_gamification_copy.md`): hints stay free on core cards and points buy hints only on optional cards; packs charge on proof-days; contents are seeded and disclosed. This track agrees, and asks only that pack contents come from the engine's gaps and that every economy event is logged (2.5) so drop-off (2.7) can read it.

### 2.9 More ways to show mastery, chosen per student

Each modality has an evidence weight, a cap, and a rule for who gets offered it.

| Modality | Evidence | Can it prove? | Offered to |
| --- | --- | --- | --- |
| Practice question | Standard (2.2) | Yes | Everyone |
| Daily problem set (10–15 mixed questions, Kota-style DPP) | Standard, interleaved across 2–3 skills; interleaving helps (Brunmair and Richter 2019) | Yes | Everyone; size from bite length |
| Revision card swipe (done or not) | Self-report: schedules a review, never moves θ | No | Everyone |
| Timed mock test | Item-level, flagged timed; counts toward Hard | Yes, Hard needs it | Goals with a timed exam: placement tests, GATE, UPSC prelims |
| Mock interview (voice) | Historical model-rubric proposal. E8 uses a fixed code recipe (`04e` §9) | Not alone | SDE, AI and PM goals; UPSC (personality test) |
| Role play (voice, e.g., a founder pitch or a stakeholder) | As mock interview | Not alone | PM, founder, UPSC |
| Build or project | Rubric plus a short viva on their own work (CARD-14) | Milestone | SDE, AI |
| Say-back | Existing browser checklist | Medium | Everyone |
| Outside work log | Weak; prompts a check | No | Everyone |

The router is a table from the goal's blueprint (which formats its target exam or interview uses) plus preferences and anxiety signals. It is not a model call. A student who reports test anxiety starts with easy, untimed mocks: easy practice tests reduce anxiety more than hard ones, per a 2023 meta-analysis (Educational Psychology Review). Mock cadence: one full mock every 2 weeks, weekly in the last 6 weeks before the target date [untested].

### 2.10 Growing the bank without losing determinism

Rules that keep the engine honest as the bank grows:

| Source | Key verified by | Starting difficulty | Weight until calibrated |
| --- | --- | --- | --- |
| Parameterised template (numeric, code) | Code computes the answer | Template's calibrated b plus a parameter adjustment | Full after 10 answers [untested] |
| LLM variant of an existing question | k solvers (different GPT-5.6 tiers) agree with the key, and a code check where possible | Pairwise "harder or easier than this anchor" by the model; a 2026 study found pairwise ranking beats absolute rating | 0.5 until 10 answers [untested] |
| New LLM question from notes | As above, plus a source span it must quote | Rank among anchors | 0.5, and never one of the 2 proof questions until calibrated [untested] |

Floors: 3 quick questions per goal skill (I-502 #1) for Intermediate with a spare; about 6 for all three levels (2.2). The bank coverage report (questions per skill per band) goes on the admin lab's Content tab and is an eval (3.3).

Skill size: D018's three levels stand. Merge skills that have fewer than 3 questions into a sibling only when a data check supports it (Learning Factors Analysis style, once answers exist). Never merge by name alone.

### 2.11 What students do outside the product

The brief: "Students' outside work and unfinished steps are invisible to the system." In the interviews, 7 of 20 students measured their own progress on outside practice sites (problem counts or contest ratings), and most named YouTube, online courses or AI chat as where they actually learn. The engine treats this as three kinds of input.

| Input | How it enters | Weight | Example |
| --- | --- | --- | --- |
| A rating from a site with its own rating system (a contest rating) | A prior on the matching skills: map the site's percentile to a θ offset from b_ref, like a course grade (ONBOARDING §4 grade pull) | Medium; a pull, never proof | A mid-level contest rating raises the starting guess on algorithm skills; it does not prove SQL joins |
| A volume claim ("about 400 problems solved") | A claim (PS 2.2, weak) | Weak | In the interviews, a student with hundreds of contest problems could not answer a joins or process-vs-thread question; volume is not breadth |
| A logged outside step ("did the course's week 3", "took a mock") | An OUT event; the next check on those skills is offered sooner | None until checked | The Professor asks one quick question when the student returns |

### 2.12 Proactive to-dos outside the product

The brief (updated) wants the agent to propose to-dos that sit outside the product, drawn from the graphs. Keep the choice deterministic and let the model only phrase it.

1. **Candidates** come from the goal graph and the knowledge base: a resource on a weak skill (with a timestamp where the transcript has one), a practice set on an outside site, a mock exam, an application or exam deadline from the calendar, a professor or research step for higher-studies goals, a project milestone.
2. **Score** each candidate: expected readiness gain per hour × urgency × fit [untested form].
   - Readiness gain: the goal-weighted (`needs` weight) share of skills it moves, times the chance it moves them (from the student's θ and the resource's level).
   - Urgency: 1 + max(0, 1 − days to its deadline / 28) [untested].
   - Fit: the student's preferences (video, text, practice), bite length and language.
3. **Pick** the top 1–3, with ties broken by a fixed hash. Show each with its reason ("Your interview round is in 3 weeks, and graphs is your weakest core skill").
4. **Close the loop:** each to-do has a return check (one quick question or a mock section), so outside work turns into evidence.

### 2.13 Goals that change

9 of the 20 interviewed students had clearly changed goals since joining, and 2 more had narrowed them. 6 named a second or fallback goal (a job first, then research, a master's or a startup; or a job, else higher studies). So:
- Mastery lives on skills, not goals, so a switch keeps every proof. Readiness is recomputed against the new goal's `needs` weights, and the screen shows what carried over ("62% of your proven skills count toward the new goal").
- A fallback goal is a first-class lever (the profiles already have `goal.fallback`). The plan reserves a share for skills both goals need [untested share].
- A goal switch fires the re-diagnosis trigger (2.4) only on the new goal's untested core skills.

### 2.14 Irregular weeks

4 of 20 students had done zero practice on their goal in the previous week, while busy with an internship, a club or an inter-college competition, not because they had quit. The engine should:
- Read declared busy periods and exam days from the calendar and lower the load, rather than flag drop-off (2.7).
- Let a student set a weekly target instead of a daily one (the gamification track's weekly mode).
- Count a planned pause as a pause, not a broken streak or a risk signal.

### 2.15 Build map for the engine

So the team can build in auto mode. Everything sits in `experiments/prototype_2/` (its own core loop; it imports nothing from prototype 1), on Postgres, with every constant versioned in `p2_config`.

| Module (new unless marked) | Functions | Tables | First tests |
| --- | --- | --- | --- |
| `select.py` | `pick(student, skill, intent, now) -> question_id` (2.3) | reads `p2_item_param`, `p2_answer_log` | stronger student gets a harder question; same state, same pick; never a recently seen question |
| `levels.py` | `level(state, matrix) -> beginner/intermediate/hard/none`; `format_matrix_update` (2.2) | `p2_format_matrix` | Intermediate equals today's Proven on every replayed log; Hard needs a timed or produce-the-answer pass |
| `diagnose.py` | the adaptive diagnostic and mini-checks; TTC (2.4) | `p2_answer_log` tag `onboarding` / `recheck` | 12 or fewer questions; decision sort stable; same answers, same questions |
| `triggers.py` | forgetting, CUSUM drift, new evidence, gap (2.4) | `p2_trigger_log` | a 30-day jump fires a mini-check; a planned pause does not |
| `evidence.py` (exists) | add confidence, format, band, timed, unseen, outside (2.5, 2.11) | `p2_answer_log` new columns | right-but-unsure moves θ less than right-and-sure |
| `speed.py` | nightly lognormal time fit (2.5) | `p2_item_time` | replay exact; slow-right flagged |
| `bites.py` | `bite_length(student)` (2.6) | `p2_session_log` | two abandons shorten the next bite |
| `risk.py` | daily drop-off score and intervention (2.7) | `p2_risk_log` | idle 3 days gives a smaller first step, logged with a reason |
| `points.py` | `points(event, p_before)` (2.8) | `p2_economy_log` | harder proof pays more; each item once |
| `outside.py` | candidates, score, pick (2.11, 2.12) | `p2_todo` | deadline nearer ranks higher; the same state gives the same list |
| `bank.py` | template variants, k-solver check, pairwise seeding (2.10) | `p2_item_seed` (exists), `p2_item_source` | an uncalibrated generated question is never a proof question |

Replay stays the master test: rebuilding every table above from the logs alone must match the stored state (closes T028 for the new tables too).
