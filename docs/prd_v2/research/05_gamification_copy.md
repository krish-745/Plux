# Research track 5: gamification, retention, copy and naming

**For** the PRD v2 integrator. **Date** 2026-11-19. **Status** research, not a decision. Nothing here is agreed until the product lead says so.

Markers follow the PRD: **[prototype]** exists in the design prototype, **[new]** is proposed here, **[untested]** is a number or claim nobody has checked. Every number is either from a repo decision or insight, from a cited source, or marked [untested].

**Files in this track.** This file is the overview, decisions and requirements. `05b_copy_voice.md` is Plux's copy and voice guide and the string deck. `05c_trail_modalities_ideas.md` covers the goal trail, modalities, ideas and what we don't copy. `05d_engagement_build_spec.md` is the build spec: tables, engine modules, routes, tests, every number challenged, game reward containers, and admin levers.

**Second pass, 2026-11-19 evening.** Renamed to Plux, with the copy deck rewritten in its voice and matched to `03b-plux.md`. Deeper research on Duolingo copy and game reward containers. These rules changed: no pack shelf cap, calibration needs 20 judgments to show and 50 to count, a 66-day habit milestone, no card subtype twice in 3 days, and a new when-then plan (WHEN-01).

Internal document. Copy strings here are drafts for the product. Anything moved into a judge-facing deliverable needs the `/humanizer` pass and `scripts/anonymity-check.sh`.

---

## 0. The short version

1. **Keep proof as the one currency, and make it fun to earn.** Every mechanic below either produces evidence for the deterministic loop or rewards evidence that already exists. Nothing pays for logging in. This is what lets us go hard on gamification without the panel reading it as unserious (risk row in §14 of the PRD).
2. **The Daily Deck** [new] is the holo-card idea made concrete: 3 to 5 swipeable cards a day, built by code from due reviews, one "chocolate problem", an outside-work check-in, and now and then a "ball knowledge" or quest card. A swipe is a self-rating, so every "got it" swipe on a revision card turns into a one-tap check. The gap between what students say they know and what they show becomes a new data point: **calibration**.
3. **Packs** [new]: bronze every 3 days, silver every 7, gold every 30, but each one *charges* on proof-days, not on time alone. Contents are drawn from the student's own gaps with a fixed seed, so the same student state always opens the same pack (M-06 holds). An **admin clock**, built on the existing time machine (ADM-04), lets a judge skip ahead a week in one click, which is the only way they will ever see a silver or gold pack.
4. **Hints on the core path stay free** (PRN-06). Points buy hints only on optional cards: chocolate problems, quests and pack challenges. That honours the brief's "spend points on hints" without pricing help the goal needs. This is a flagged drift, see §1.
5. **The goal trail** [new] runs top to bottom, ends in a cup, the cup opens career fun facts, a hard overscroll reveals a faded "season 2" of the career, and the very bottom is a 404 that says this is where we let go. It is a view of the plan, not a second data structure.
6. **Modality follows the gate, not a "learning style".** Each journey gets the practice formats its real assessment uses (timed sets, voice mock interviews, role-play, case rounds, answer writing). Research does not support matching to visual or auditory learners (Pashler et al. 2008), so we don't.
7. **Copy: one voice, tone that moves with the moment.** This is the core of Duolingo's method as far as we could verify it. The voice we propose is "the senior two years ahead who actually helps": funny at the edges (rewards, empty states, the 404), plain in the middle (teaching, plan changes, rules, grades). §8 has a full string deck in Warm, Crisp and Strict, with Hinglish variants.
8. **Name: Plux**, for the product and the agent, settled by the product lead. Plux has no gender (updated by the product lead, 2026-11-30; it was a woman before). Its character lives in the PRD's persona bible, and its voice in `05b_copy_voice.md`. We give the invented word a meaning in the copy: Plux is the "+1", one more step, one more card proven (§10).

---

## 1. Where this track pulls against the current PRD

CLAUDE.md asks us to flag drift, never pick silently. Each row gives the current line, the new ask from the v2 brief, and what we recommend.

| # | Current line | New ask (v2 brief) | Recommendation | Cost |
| --- | --- | --- | --- | --- |
| 1 | **PRN-06** Help is free. **PTS-08** Hints do not cost points (why.md §8.2) | "points which they can use to avail hint answers" | **Split by card type.** On core and support cards, hints stay free and lower evidence strength, as today. On optional cards (chocolate problem, quest, pack challenge) a hint costs points. The goal never sits behind a price, and points get a real sink | PRN-06 needs one clause: "on cards the goal needs". The rest is unchanged |
| 2 | **PTS-06** Nothing is earned for time spent or logging in | Packs that open "in fixed intervals of days" | **Packs charge on proof-days.** A bronze pack needs 2 proof-days inside its 3-day window, silver needs 4 in 7, gold needs a passed milestone or 12 proof-days in 30 [untested thresholds]. The timer sets the rhythm, and proof fills it | None. It's stricter than a plain timer |
| 3 | **PRN-08** No manufactured urgency | Time-bound cards, timed packs, retention pressure | **Deadlines are real or there are none.** A quest card's deadline comes from something true (an exam date, an internship form closing, the end of a sprint). A pack never expires. When the pack slots are full, charging pauses, and nothing is lost | We lose Duolingo-style "your streak is about to die" pressure. We think that's correct for this audience (§4.4 on the coaching-stress evidence) |
| 4 | **ui-craft copy rules** No "Oops", no exclamation marks | Duolingo-level personality, a "lighthearted, expressive" agent | **Amend the rule.** Allow one exclamation mark per screen, only in a celebration. Keep "never in an error" and "no Oops" | One line in `colour-copy.md` |
| 5 | **PROF-10 prototype** (now Plux) declines jokes, cricket and movies as off-topic | An agent that can "have a lighthearted conversation" | **One line of banter, then back to the plan.** Safety guards (injection, harmful asks) stay hard. Small talk gets a short human reply and a return | The off-topic regex in the prototype needs a lighter branch. The agent-persona track owns the details |
| 6 | **M section** "We do not use streak length or time in app as a success measure." Risk row: "points and streaks read as unserious" | Retention and stickiness as the moat | **Keep the measure rule.** We measure retention as *proof-days per week* and **M-11** (following the plan for 4+ weeks, the PS's own example metric). Streak length stays a display, never a target | None |
| 7 | **PTS-14** Nothing is sold | Packs, points economy | No change. Packs are earned only. No money, so loot-box regulation doesn't apply to us. We still publish what can be in each pack, which is good practice anyway (§3.3) | None |
| 8 | **D012** Civil services moved to Later | UPSC answer-writing and mock-board modalities | Designed here so they're ready, but nothing UPSC is P0 | None |

---

## 2. What the interviews say about motivation

20 interviews, read in full in this session and never passed to any agent. Counts are my reading. Paraphrased, with no names, scores or projects.

| Signal | Count | What it means for this track |
| --- | --- | --- |
| Goal changed at least a little since joining college | 12 of 20 (9 clearly) | The trail must survive a goal switch. A stashed trail keeps its cup and its progress (EXP-04) |
| Solved zero practice problems "last week" | 4 of the 6 asked | The gap between intention and action is the real enemy. A daily nudge sized at 5 minutes fits what they actually do |
| Had not taken any mock test for their target (GRE, CAT, placement OA) | at least 6 of the 9 asked | Timed mocks are a hole the product can fill. Every journey gets one (§6) |
| Plan to practise "a month or two before" the exam | 2 | Students start late. The Daily Deck builds the habit long before a sprint |
| Started an online course and stopped partway | 1 said it outright; several named courses with no finish | The "hill where most quit" (why.md §8.5). Bite-sized deck cards come in under the hill |
| Stopped practising after landing an internship | 1 | Motivation drops right after a goal. The post-goal peek (§5) and maintenance reviews answer that |
| Gets unstuck by asking AI | 5 | AI is the default helper. Plux has to beat a raw chatbot by knowing their plan and their proof |
| Gets unstuck by taking a short break | 2 | A real "take 15 minutes" button is kinder than another hint |
| Learning preference: video vs text | split; 2 said it depends on the subject (books for maths, lectures for theory) | Personalise resources per *skill*, not per person (§6) |
| Named a stated CGPA target | 7 | The trunk matters. Reviews protect grades, not only the goal |
| Busy with an inter-college tech meet, hackathons or an internship this month | 6 | Irregular weeks are normal. Streaks freeze on calendar events, and a weekly mode exists (§4) |
| Could name a topic they could teach a junior right now | 7 of 7 asked | A cheap way into first proof: ask it in onboarding, then test that topic first (§7, idea 1) |
| Quick check answers (hash map, SQL join, process vs thread) | answers varied widely, from solid to "no idea" | What people claim and what they can show come apart, which is the whole reason the calibration signal exists (§3.2) |
| Money as the stated motive | 2 | Career fun facts can include pay ranges, but only from a cited source |

---

## 3. The economy, the Daily Deck and packs

### 3.1 Earning and spending

Earning stays as **PTS-02 to PTS-06** [prototype formula]. New lines:

| What | Points | Note |
| --- | --- | --- |
| Daily Deck finished (all cards swiped and any checks answered) | 10 [untested] | A completion bonus. It pays only because the deck contains checks |
| Chocolate problem solved | 30, or 15 with a hint [untested] | Each item pays once (PTS-05) |
| Quest card completed (proved by its check) | 40 to 80 by size [untested] | |
| Calibrated swipe (said "got it", then passed) | 0 | Calibration is shown as a stat, never paid, so nobody games it |

**Spending** (PTS-07 extended):

| Spend | Price [untested] | Why it is safe |
| --- | --- | --- |
| Deeper card | 80 to 200 [prototype] | Already agreed |
| Hint on an optional card | 5 to 15 | The goal never needs these cards (drift row 1) |
| An extra bronze pack | 60 | Bronze only. Silver and gold can't be bought, so they keep their meaning |
| Plux and Board cosmetics (chalk colours, board themes, Plux's outfits and accessories) | 100 to 300 | Pure delight, no proof |
| "Second look" on a quest deadline: 48 more hours | 20 | Only for quests, never for reviews or the plan |

**Balance check** [untested]: a student doing one check a day at a ×1.3 streak earns about 10 × 2 × 1.3 ≈ 26 a day from one support check, so roughly 180 a week before bonuses. That buys one deeper card or three extra bronze packs a week. Admin should expose the prices so we can tune them in a sim (§9).

### 3.2 The Daily Deck (holo cards, daily) [new]

**Job.** Give the student one small, finished thing every day, and feed the loop evidence it can't get any other way: reviews, outside work, and how well the student knows what they know.

**Shape.** 3 to 5 cards, about 5 minutes in total [untested]. It's built by code each morning in the student's time zone, seeded by `(student_id, date)`, so a re-run on the same state builds the same deck.

| Slot | Source | Swipe right ("got it" / "done") | Swipe left ("not yet") |
| --- | --- | --- | --- |
| **Recall** (1 to 3) | Due reviews from the ladder (`engine/review.py`), prerequisites of the next topics first (I-505: beats lowest-recall-first by 0.019) | The card flips to **one quick question** on that micro-topic (D018 L3). A pass holds the review (CARD-11) and counts for the streak (PTS-09) | The ladder rung drops, and a short Board lesson is offered for later. No points lost |
| **Chocolate problem** (1, optional) | One harder problem on a topic the student has proven, so it stretches rather than teaches | Opens the problem. 30 points [untested], with a shareable result line | Skips. It's tomorrow's chocolate now |
| **Outside check-in** (0 to 1) | An outside step from the plan whose date has passed. This surfaces OUT-03 and OUT-04 [prototype rules] in the deck; nothing new in the rule | "Did it." Records the tick as weak evidence (OUT-03), then the two-minute return check (OUT-04) | "Not yet." The step moves, and Plux asks if the week needs re-balancing |
| **Ball knowledge** (0 to 1, about 2 days a week [untested]) | A sourced insight for the journey: how a real interview round works, a fact about the field, what seniors wished they knew. Each one cites the knowledge base | "Saved" to the card back | "Meh". This tunes which kinds appear |
| **Quest** (0 to 1, about 1 day a week [untested]) | A challenge with a true deadline: "one timed medium set on Graphs before Sunday's contest" | Accepted. It sits on the desk with its date | Declined, never shown again for that week |

**The chocolate problem.** This is the product lead's term from Kota coaching: a teacher puts up a hard problem and whoever cracks it gets a chocolate. We found no public write-up of it (search came back empty), so it's the lead's lived knowledge, not a cited format. The closest documented daily formats are LeetCode's daily problem (one a day, 24 hours, coins, and up to three "time travel tickets" a month that fill missed days but don't count toward the max streak, per [LeetCode support](https://support.leetcode.com/hc/en-us/articles/14677342930835-What-Are-Time-Travel-Tickets)), GeeksforGeeks' problem of the day, and UPSC daily answer writing (Insights IAS "Secure": one question a day, 20 to 30 minutes, with a model answer after, per [Insights](https://www.insightsonindia.com/2021/08/11/revamped-secure-2022-daily-answer-writing-initiative-by-insightsias/)). From Wordle we borrow the spoiler-free result line. Its creator added the share button after players invented the emoji grid ([Wikipedia](https://en.wikipedia.org/wiki/Wordle)). Our version is copy-to-clipboard text, so there's no network call (PS §5):

```
Plux chocolate #42 · Graphs
🍫 solved in 6:12 · 0 hints · first try
```

**Why a swipe is never proof.** Judgments of learning made straight after study are poor, and delayed ones are much better (Nelson & Dunlosky 1991, via [Memory & Cognition 2017](https://link.springer.com/article/10.3758/s13421-017-0740-1)). Under CARD-05 a swipe is weak evidence. So every right swipe on a recall card asks one question. Deck cards are delayed by design, since they arrive on review day, so they're the most honest self-ratings we can collect.

**Calibration** [new data point]. For each student, keep the share of "got it" swipes that pass the follow-up check, as a rolling 30-day figure. It does three things in the loop:
- It weights claims. A student whose "got it" passes 90% of the time can have "I know this" on onboarding cards treated as stronger weak evidence (more test-out offers). One at 50% gets more checks before skipping content.
- It goes on the You page as a stat students will actually care about: "You know what you know: 8 in 10." It's honest and it's about them (PRN-07).
- It's a lever in admin for hill-climbing personas.

**How many swipes before we trust it.** Fewer than we first thought is not enough. Split-half reliability of metacognition measures gets high only past about 100 trials, and test-retest reliability is poor for most measures at typical trial counts (Rahnev et al. 2025, [Nature Communications](https://doi.org/10.1038/s41467-025-56117-0); Guggenmos 2021, secondary). So: show it on You after 20 judgments as "early read", and let it touch the loop only after 50, as a mild prior that is never a penalty [untested thresholds]. Before that, it's a class-level number in admin, not a judgment of one student.

**When a topic's questions run out.** The ladder reviews a card about 7.7 times (I-505), and only 25 to 27% of goal topics have two different questions (D019). So the deck rotates items and never asks the same one twice in a row. When a topic has only one item, a review on it can hold the card at Review due → Proven (CARD-11), but it is logged as a *seen* item and never counts toward first-time Proven, which needs an unseen variant (CARD-09). A topic that hits this gets flagged in admin as "needs questions", so the deck tells the bank team where to write next. Every deck answer is logged with the T028 fields (item, gap, rung, shown level).

**Constraint: the question bank.** D019 found 61% (SDE) and 64% (AI) of goal topics have no quick question yet. The deck draws recall cards only from topics that have at least one question. When a due topic has none, the card becomes a **say-back**: "Explain heaps to a junior in two lines," graded on the say-back rubric (PTS-04). This makes the deck a reason to grow the bank, not a victim of it.

### 3.3 Packs: bronze, silver, gold [new]

Builds on `openPack()` in the holo-card hand-over (`ops/handoffs/2026-11-14-holo-card.md`): the drag-to-tear, which never tears by itself, Esc to skip, and reduced motion are already done.

| Pack | Rhythm | Charges when [untested thresholds] | Holds | Can buy with points |
| --- | --- | --- | --- | --- |
| **Bronze** | Every 3 days | 2 proof-days in the window | 3 cards: mostly ball knowledge, a chocolate problem, one cosmetic chance | Yes, 60 |
| **Silver** | Every 7 days | 4 proof-days in the week. Rest days and exam-day freezes count as kept | 4 cards: one quest, one elite ball-knowledge card, a streak freeze, a cosmetic | No |
| **Gold** | Every 30 days | A milestone check passed, or 12 proof-days | 5 cards, including one **boss challenge** (a mock-round-sized challenge with a big bounty) and a guaranteed foil card | No |

Rules borrowed from games, with what we keep and drop:
- **No slot cap** (changed after the second research pass). Clash Royale's four chest slots, with a timer running only while a chest sits in a slot ([esports.net](https://www.esports.net/news/mobile-games/clash-royale-chest-cycle/)), were removed in March 2025 in favour of instant rewards. RoyaleAPI's summary says the fixed slots were too static a limit, and most players had one free slot per login (secondary; the RoyaleAPI page didn't open). Our first draft held at most 3 unopened packs and paused charging when full. **We now drop the cap.** Packs stack on the shelf, and charging never pauses. The return hook is the charging bar, not a full shelf.
- **Pity** (Genshin's published hard pity is the part players trust most, per [Sportskeeda](https://sportskeeda.com/esports/what-pity-soft-pity-50-50-genshin-impact-banner-drop-rates-explained), blog-grade). Every gold pack guarantees one foil card, and the card back says so. There's no hidden rate.
- **Disclosure.** Long-press a pack and it lists everything that *can* be inside. Researchers find opaque odds inflate beliefs about winning ([arXiv 2511.01597](https://arxiv.org/pdf/2511.01597), read only as a search result).
- **Deterministic contents.** The contents are drawn when the pack *charges*, seeded by `(student_id, pack_kind, pack_index)` and weighted toward the student's open gaps. It feels like a surprise to the student, but the same state always gives the same pack, so M-06 holds and judges see consistent re-runs.
- **Reacts to judges' edits.** Judges may change scores, time or goals and check the advice updates (judges' answer in the brief). Unopened packs re-draw when the goal changes, because a pack full of SDE quests is wrong for a new Designer goal. Opened cards stay.

**Second research pass on game reward containers.** Games have been moving away from timed, random containers and toward fixed, guaranteed rewards (Brawl Stars 2022, Clash Royale 2025, Marvel Snap 2025). Duolingo already pays bronze, silver and gold chests for daily quests. That backs our design: kinds of contents are known in advance, packs charge on work and not on returning, and there are no static caps. Full table and five rules: `05d_engagement_build_spec.md` §9.

### 3.4 Streaks, version 2

Keep **PTS-09 to PTS-12**: a proof-day counts, multipliers apply, freezes are automatic on exam days and holidays, there's one rest day a week, and a break is stated once without drama. Add:

The new lines use the prefix **STK**, because STR is already the struggle protocol (STR-01 to STR-05).

- **STK-01 Comeback** [new, untested rule]. After a break, two proof-days within the next three days restore the old streak count, once a month. It's earned by proof, so it's never sold. The pattern comes from Duolingo's Weekend Amulet, where letting people take breaks helped them keep learning: +4% returned a week later and 5% fewer lost streaks ([Duolingo blog](https://blog.duolingo.com/how-streaks-keep-duolingo-learners-committed-to-their-language-goals), opened). It's close to LeetCode's tickets too.
- **STK-02 Weekly mode** [new, untested]. Students with irregular weeks (6 of 20 interviews) can switch to "4 proof-days a week" in place of a daily streak. The flame becomes a weekly ring. Both count the same toward packs.
- **STK-03 The stop suggestion** [new, untested]. When the time the student set for today is spent, Plux says so and stops pushing more steps. The student can keep going, and sprints (PACE-02) are exempt. The evidence is indirect: Duolingo found learners who binge are more likely to quit than those who pace themselves ([streaks post](https://blog.duolingo.com/how-streaks-keep-duolingo-learners-committed-to-their-language-goals), opened). I-505 does *not* back it; that's about the weekly revision share. It's also the most un-Duolingo thing we can do, which makes it a good pitch line.

### 3.5 What we don't copy

Leaderboards and leagues, hearts or energy, guilt notifications, and rewards for effort alone. Reasons and evidence: `05c_trail_modalities_ideas.md` §8.

---

## 4. Retention: what to measure and how to show it

### 4.1 Measures

- **M-11** (PS example metric): share of students following their plan for 4+ weeks. Real users only. In a sim we report it on personas.
- **Proof-days per week** [new], our CURR. Duolingo's growth model found that next-day return of current users moved DAU about 5× more than the next lever ([Duolingo blog](https://blog.duolingo.com/growth-model-duolingo/)). Ours counts days with evidence, not visits.
- **Deck completion rate** and **calibration** (§3.2).
- **Guardrails** (M-13 extended): share of deck cards swiped left (too high means the deck is mis-sized), and share of days that hit the stop suggestion.

### 4.2 Data points this track adds to the loop

Each one is a row the deterministic engine can read. None is stored as a guess about personality (LLM_v2 §8, "never stored").

`deck_swipe(card, dir, latency_ms)` · `calibration(hit)` · `chocolate(attempted, solved, secs, hints)` · `quest(accepted, done, due)` · `pack(kind, charged_at, opened_at, contents_seed)` · `streak(event: day | freeze | rest | comeback)` · `modality(offered, chosen, result)` · `trail(cup_opened, peek_reached, page_404_reached)` · `stop_rule(hit)`

### 4.3 How a judge sees it in one sitting

The **admin clock** extends the time machine (ADM-04 [prototype rule], and M-09 already names a "time machine script"). What is new: "Advance 1 day / 3 days / 7 days / 30 days" for a persona. It runs the persona's simulated behaviour through those days, so the deck, streak, packs and plan all move. One click on 7 days, and the judge sees a silver pack charge, a streak freeze on a calendar exam day, and the plan re-balance. Without it, packs are invisible in a demo.

### 4.4 Coaching-culture caution

A survey of 500 students at four Kota institutes named packed schedules, weekly tests and parental expectations as the main stressors ([ISPOR 2024](https://www.ispor.org/heor-resources/presentations-database/presentation/euro2024-4018/146509)). The Supreme Court issued binding mental-health guidelines for coaching centres and colleges in July 2025 ([ThePrint](https://theprint.in/judiciary/sc-issues-pan-india-guidelines-to-protect-mental-health-of-students-in-colleges-coaching-centres/2702711)). We borrow the joy of the chocolate problem and leave the public rank list behind.

---

## 5 to 7. Trail, modalities and ideas (full text in `05c_trail_modalities_ideas.md`)

- **Goal trail** [new]: a top-to-bottom view of the plan, not a second store. Proven stops are solid, review-due ones fade, and "counts for 2" marks shared cards. The cup is the goal and fills with readiness, and clicking it opens sourced career fun facts. Past the cup, a resisted scroll reveals a faded "season 2" of the career, then a 404 at the very bottom. Keyboard and mouse-wheel users reach both with End and a link. A changed goal pauses the trail and keeps its cup. When the cup fills, maintenance mode keeps proven cards alive. This answers the post-goal drop one interviewee showed.
- **Modalities** follow each journey's real gate: timed sets and mock rounds for SDE and AI, case rounds and investor or customer role-play for product and founder, critique and design challenges for designers. UPSC formats (daily answer writing, a mock board) are designed but Later (D012). We personalise resource format per subject, never by "learning style" (Pashler et al. 2008).
- **Top ideas:** a "teach a junior" onboarding question that becomes the first proof, a "prove me wrong" button, the stop suggestion, the calibration stat, an AI-proof map per journey, and a ghost run against your own best. 7 more ideas and the quality-of-life list are in the companion file.

## 8. Copy and voice (full study and string deck in `05b_copy_voice.md`)

- **Duolingo's method, as far as we could verify it:** one voice that stays constant, a tone that moves with the learner's moment, never blaming a mistake, a mascot that speaks rarely and only as itself, and short sentences. Their official guide wasn't reachable, so this is method-level, not string-level.
- **Our voice:** the senior two years ahead who has been through it and actually helps. Funny at the edges (rewards, empty states, the 404), plain in the middle (teaching, plan changes, rules, grades). No guilt, and no jokes about grades, results, jobs or AI fear.
- **Warm, Crisp, Strict** [prototype] change how much the voice says, not who it is. Hinglish code-mixes reactions and chat, and teaching stays in English.
- **The deck** covers the 6 Board reaction kinds × 3 voices (LLM_v2 §11), the Daily Deck, streaks, packs, the trail with 3 to 4 options for the 404 and the peek, onboarding, and errors. Each line has a Hinglish variant where it matters.
- **10 copy rules** are proposed for `colour-copy.md`, including the one drift: one exclamation mark per screen, only in a celebration.

## 9. Admin levers

The clock, simulated behaviour, streak mode, calibration, deck size, pack thresholds and prices, voice, and the seed. Each is per persona and logged. Full table: `05d_engagement_build_spec.md` §10.

---

## 10. The name: Plux

**Decided by the product lead (updated brief, 2026-11-19).** The product and the agent are both **Plux**, and Plux has no gender (updated 2026-11-30). Its full character (who it is, why it helps) belongs to the PRD writer's persona bible (PRD v2 §3.10, VOX-07). This track owns the copy and voice guide that applies it (`05b_copy_voice.md`).

**What to do about the risks the first search found:**

| Risk | What we found | What to do |
| --- | --- | --- |
| A close name in Indian edtech | "Class Plx+", an iPad learning app from an Indian company ([App Store](https://apps.apple.com/in/app/class-plx/id6465949836)) | Different spelling and product. Run a trademark search before any public launch. For a hackathon submission it doesn't matter |
| A biosignals company called PLUX (from memory, not verified) | Different industry | No action for the hackathon |
| No built-in meaning | Plux is an invented word | **Give it one in the copy.** Plux reads as "plus": always one more step, the +1 to whatever you can do today. That ties to PRN-05 (one next step) and to proof ("+1 card proven"). A small "+" mark can do work in the UI: "+1 proven", "+30", "+1 day" |

**Why one name for product and agent.** Students talk to a someone, not a something. When the app and the character share a name, every screen is its voice: "Plux moved Databases up" reads as a person taking a decision, which is what PRN-03 wants (the agent proposes, the student decides). Duolingo keeps them apart (Duolingo and Duo). We don't need to, because we have one character and no cast.

**Hinglish words stay in the copy.** "Pakka" was the earlier name pick; it now lives on as one of Plux's words ("Pehli baar mein. Pakka.").

**Older candidates, kept for the record.** The first pass compared Pakka, Funda, Agla, Plux, Goldie and 28 others. Goldie stays ruled out: said aloud it sounds the same as "Goldy" Brar, whom India declared an individual terrorist in January 2024 ([Scroll](https://scroll.in/latest/1061492/goldy-brar-accused-in-sidhu-moosewala-murder-case-declared-terrorist-under-uapa)).

---

## Recommended decisions

- **Hints cost points only on optional cards.** This keeps PRN-06 for anything the goal needs and still gives the brief its points-for-hints sink.
- **Packs charge on proof-days, with fixed rhythms of 3, 7 and 30 days.** This keeps PTS-06, since nothing is paid for logging in, and gives the waiting the brief asks for.
- **Pack contents are seeded from the student's state.** M-06 (same input, same output) has to hold for judges re-running personas.
- **Ship the Daily Deck with one-question follow-ups and the calibration signal.** It turns swipes, which are weak, into evidence and adds a new data point to the loop.
- **Extend the admin time machine (ADM-04) into a clock with simulated behaviour.** Without it, judges can't see packs, streak freezes or review fading in one sitting.
- **Build the trail as a view of Plan,** with the cup, the peek and the 404 as fixed content per journey. That means no new data model and one source of truth.
- **Personalise modality by the journey's gate and resources by subject, not by learning style.** That's what the research supports.
- **Adopt the voice in §8.2 and the copy rules in §8.4,** amending the exclamation-mark rule. It gives the brief's personality without breaking PRN-08.
- **No leaderboards or public ranks.** The Kota stress evidence and Hanus & Fox 2015 both point the same way.
- **Name: Plux (decided).** Give the word its meaning in copy ("+1"), and run a trademark search before any public launch, because "Class Plx+" exists in Indian edtech.

## Requirements

| ID | Priority | Requirement | Acceptance criterion (judge-checkable) |
| --- | --- | --- | --- |
| DECK-01 | P0 | The Daily Deck shows 3 to 5 cards built by code from due reviews, prerequisites first | For a persona with known due cards, the deck lists them in the order the review scheduler gives, and re-running the same day shows the same deck |
| DECK-02 | P0 | A right swipe on a recall card asks one question, and only a passed question changes proof | Swipe right and answer wrong: the card's proof state does not move. Answer right: the review is held and the streak counts the day |
| DECK-03 | P0 | Calibration is recorded, shown on You after 20 judgments, and used by the loop only after 50 | At 19 judgments You shows nothing. At 20 it shows "early read: x of 20". At 49 the claim weight is unchanged |
| DECK-04 | P1 | One optional chocolate problem a day with a copyable result line | The line copies to clipboard and the network panel shows no request |
| DECK-05 | P1 | The deck surfaces due outside steps (OUT-03, OUT-04) as a check-in card | Mark an outside step done: a check appears, and evidence is weak until it is passed |
| DECK-06 | P1 | When a due topic has no question, the deck uses a say-back card | A persona whose due topic has 0 questions gets a say-back, not a skipped review |
| PACK-01 | P0 | Bronze, silver and gold packs charge on proof-days on 3, 7 and 30 day rhythms | Advance a persona 7 days with 4 proof-days: a silver pack is ready. With 3 proof-days it is not |
| PACK-02 | P0 | Pack contents are seeded and repeatable | Reset and replay the same persona and days: the same pack opens with the same cards |
| PACK-03 | P1 | Unopened packs redraw on a goal change | Change the goal: the unopened pack's quest cards match the new journey |
| PACK-04 | P1 | Long-press lists possible contents, and gold guarantees a foil | The list shows. 3 gold packs in a sim each hold a foil |
| PACK-05 | P1 | No cap on unopened packs, charging never pauses, nothing expires | Hold 5 unopened packs and advance 7 days: a new silver still charges |
| PTS2-01 | P0 | Hints on core and support cards stay free. Hints on optional cards cost points | Ask a hint on a core card: points unchanged, evidence medium. On a chocolate problem: points drop by the shown price |
| PTS2-02 | P1 | Points spend on extra bronze packs, deeper cards and cosmetics, never on proof | No spend option changes a proof state or readiness |
| STK-01 | P1 | Comeback restores a broken streak once a month after 2 proof-days in 3 | Break a streak, add 2 proof-days in 3: the old count returns. Try again the same month: it does not |
| STK-02 | P2 | Weekly streak mode | Switch modes: the flame shows x of 4 days this week |
| STK-03 | P2 | The stop suggestion appears when today's set time is spent, except in a sprint | With a 20-minute budget used, Home shows the stop line and the next step moves under "If you want more"; in a sprint it does not appear |
| TRAIL-01 | P0 | The trail is a top-to-bottom view of the plan's cards with "you are here" | The trail order equals the Plan order, and the first unproven card is marked |
| TRAIL-02 | P1 | The cup shows readiness and opens 3 to 5 fun facts, each with a source or an "unsourced" label | Open the cup: each fact shows its source line |
| TRAIL-03 | P1 | Past the cup, resisted scroll reveals the season 2 peek, and the very bottom shows the 404 | Reachable by trackpad, by mouse wheel and by keyboard (End, then the link) |
| TRAIL-04 | P1 | A changed goal pauses the old trail with its cup and progress | Change goal, then reopen the old journey: the cup is still at its old percentage |
| MOD-01 | P0 | Each journey lists the modalities its gate uses, from §6 | A founder persona sees role-play and case stops, and an SDE persona sees timed sets and mock rounds |
| MOD-02 | P1 | Resource format preference is stored per subject area | Set "books" for maths and "video" for systems: recommendations follow per card |
| COPY-01 | P0 | Every Board reaction is a template naming the evidence, in Warm, Crisp and Strict | 6 kinds × 3 voices = 18 strings render, each naming hints and tries |
| COPY-02 | P1 | Hinglish variants for reactions, deck and streak lines | Set language to Hinglish: those strings switch, and the lesson text stays English |
| COPY-03 | P1 | Copy rules in §8.4 added to the design skill and checked by a lint (exclamation count, banned words) | The lint fails on a string with "Oops" or two exclamation marks |
| ADM-04a | P0 | Extend the time machine (ADM-04): advance a persona 1, 3, 7 or 30 days with simulated daily behaviour | One click moves deck, streak, packs and plan, and the log shows each event |
| QOL-01 | P1 | "Teach a junior" onboarding question leads to a test-out on that topic | A new profile that names linear algebra is offered 3 questions on it and can prove it in onboarding |
| QOL-02 | P2 | AI-proof map card on each journey, with sources | The card sorts that journey's skills into two groups, each citing a source |
| WHEN-01 | P1 | When-then plan in onboarding: the student picks a daily moment, and the deck follows it (`05d` §8) | A new profile answering "after dinner" sees the deck labelled for after dinner, and admin shows the answer as a preference with its source |

## Questions for the person

1. Are you OK with hints costing points **only on optional cards** (chocolate, quests, pack challenges), so help on the goal path stays free? That keeps PRN-06. If you want points on all hints, PRN-06 and PTS-08 need rewriting.
2. The name is settled as Plux. Should the "+1" meaning show in the UI (for example "+1 proven" after a check), or stay in the copy only?
3. Do packs charging on proof-days, not just time, match what you had in mind? The thresholds (2 of 3, 4 of 7, 12 of 30) are guesses to tune in sims.
4. May we amend the "no exclamation marks" copy rule to "one, only when celebrating"?
5. For "chocolate problem": is there a source or a teacher we can talk to, so the pitch can describe it properly? We found nothing public.
6. Does the trail replace Plan's main view, or sit beside it as a tab? This is a design call, so it's yours.

## Sources

Opened in full by the research agents, or read in the repo:
- Duolingo, streaks post: https://blog.duolingo.com/how-streaks-keep-duolingo-learners-committed-to-their-language-goals
- Duolingo, widget post: https://blog.duolingo.com/widget-feature/
- Goldy Brar designation: https://scroll.in/latest/1061492/goldy-brar-accused-in-sidhu-moosewala-murder-case-declared-terrorist-under-uapa and https://www.jurist.org/news/2024/01/india-declares-canada-based-goldy-brar-an-individual-terrorist/ (search results agree on the facts)
- Repo: `docs/product/systems.md` (PTS, CARD, OUT, STR, ADP), `docs/product.md` (PRN), `docs/product/surfaces.md` (ADM), `docs/product/measures-risks-decisions.md` (M), D012, D016, D018, D019, I-505, T028, `ops/handoffs/2026-11-14-holo-card.md`, LLM_v2 §8, §11, §12, the interview transcripts (local, not shared with agents)

Named as primary by the agents but not confirmed opened (treat as medium confidence):
- Duolingo, growth model: https://blog.duolingo.com/growth-model-duolingo/
- Mazal, How Duolingo reignited user growth: https://lennysnewsletter.com/p/how-duolingo-reignited-user-growth
- LeetCode, time travel tickets: https://support.leetcode.com/hc/en-us/articles/14677342930835-What-Are-Time-Travel-Tickets

Secondary, or search results only (confidence marked where used):
- Duolingo voice summary: https://www.unfairly.ai/brand-guidelines/duolingo/
- Duolingo mascot strategy: https://www.attlasdesign.com/articles/duolingo-brand-mascot-strategy
- Clash Royale chest cycle: https://www.esports.net/news/mobile-games/clash-royale-chest-cycle/
- Gacha pity: https://sportskeeda.com/esports/what-pity-soft-pity-50-50-genshin-impact-banner-drop-rates-explained
- Odds presentation experiment: https://arxiv.org/pdf/2511.01597
- Wordle: https://en.wikipedia.org/wiki/Wordle
- Judgments of learning: https://link.springer.com/article/10.3758/s13421-017-0740-1
- Insights IAS Secure: https://www.insightsonindia.com/2021/08/11/revamped-secure-2022-daily-answer-writing-initiative-by-insightsias/
- Kota stress survey: https://www.ispor.org/heor-resources/presentations-database/presentation/euro2024-4018/146509
- Kota reporting: https://www.tribuneindia.com/news/nation/kota-suicides-fear-of-aftermath-not-failure-pushes-students-to-end-lives-say-experts-462864
- Supreme Court guidelines: https://theprint.in/judiciary/sc-issues-pan-india-guidelines-to-protect-mental-health-of-students-in-colleges-coaching-centres/2702711
- Deci, Koestner & Ryan 1999: https://pubmed.ncbi.nlm.nih.gov/10589297/
- Hanus & Fox 2015, Computers & Education 80:152–161
- Sailer & Homner 2020, Educational Psychology Review 32:77–112 (secondary summary)
- Goal gradient: https://business.columbia.edu/sites/default/files-efs/pubfiles/1200/goalgradient.pdf
- Fresh start: https://faculty.wharton.upenn.edu/wp-content/uploads/2014/06/Dai_Fresh_Start_2014_Mgmt_Sci.pdf
- Post-goal dip: https://dlab.sauder.ubc.ca/sjdm/presentations/2023-Talk-Owsley-Nicholas_Calbraith-Motivation-Loss-Dynamic.pdf and https://www.gsb.stanford.edu/index.php/node/486266
- Overscroll: https://github.com/tholman/overscroll
- Learning styles: https://www.apa.org/pubs/highlights/spotlight/issue-22
- AI voice mock anxiety study: https://arxiv.org/pdf/2506.16542
- AI anxiety, India: https://www.freepressjournal.in/education/74-indian-graduates-fear-ai-will-make-jobs-harder-to-secure-turn-to-skills-and-certifications-cfa-graduate-outlook-survey
- Names: Pakka Lokal https://apps.apple.com/in/app/pakka-lokal/id6464084013 · Class Plx+ https://apps.apple.com/in/app/class-plx/id6465949836

Not verified, flagged: Duolingo's official voice guide (the live pages redirect and the web archive is blocked from here), the "chocolate problem" format, Pokémon TCG Pocket and Marvel Snap pack timers.
