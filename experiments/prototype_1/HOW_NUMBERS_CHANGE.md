# How the numbers change after a student answers

This is a plain-English walk through what prototype 1 does today when a student answers a quiz or an exercise. It follows one answer from the click to the new plan.

**What this describes.** The app on branch `wbs/2.5-prototype-1-1` (commit `cb6a4c5`). It runs our engine in `experiments/prototype_1` with three settings that matter for everything below:

- the `d017` preset (the proof rule, the struggle rule, the review ladder, one re-plan per block)
- belief variant `V7_floor_decay` (how forgetting works)
- an empty calibration, so every question has difficulty 0 and the cohort average is 0.75

Our own branch has a newer preset called `i502`. The app does not run it, so it is not described here.

Every number in this file came from running the real engine code, not from working it out by hand.

---

## 1. The short version

1. The student submits a block: all their answers for one topic in one go.
2. The server marks each answer right or wrong. Nothing else, no partial marks.
3. Each answer becomes a score between 0 and 1, lowered for hints and for being slow.
4. That score updates two separate sets of numbers for the topic:
   - **The belief numbers.** "How good do we think this student is at this topic?"
   - **The proof numbers.** "Has the student shown it enough times for us to call it Proven?"
5. The engine checks whether any trigger fired (proved it, struggling, goal looks out of reach).
6. The week is rebuilt once for the whole block. The semester plan is not touched.
7. If the plan changed, a new version is saved with a list of what changed and why.

The most important thing to know: **the belief numbers and the proof numbers are two different systems.** They are fed by the same answers, but they move at very different speeds and they control different things. Most confusion about "why is this topic not Proven yet?" comes from mixing them up.

---

## 2. From the click to a score

### 2.1 Marking

The server marks the answer against the key in Postgres. Only three kinds of question can be marked by code: MCQ, multi-select and single-number numeric.

Anything else (short answer, long answer, code, proof) cannot be marked. The student sees the solution, but **no evidence is recorded and no number moves.**

Two more cases record nothing:

- The student pressed "Just show me". The answer was revealed, so it can't count.
- The same question appears twice in one submit. It counts once.

### 2.2 The raw result

A right answer is 100. A wrong answer is 0. There is nothing in between.

### 2.3 The effective score

The raw result is turned into an "effective score" between 0.01 and 0.99. Two things can lower it.

**Hints.** Each hint counts as one extra attempt, and each extra attempt multiplies the score by about 0.86.

**Slowness.** Taking more than 1.5 times the expected time lowers the score a little.

| What happened | Effective score |
| --- | --- |
| Right, no hint, on time | 0.99 |
| Right, 1 hint | 0.852 |
| Right, 2 hints | 0.733 |
| Right, 3 hints | 0.631 |
| Right, took 2x the expected time | 0.942 |
| Right, took 3x the expected time | 0.852 |
| Wrong | 0.01 |

Two lines matter later:

- **0.70 or above is a "pass".**
- **Below 0.50 is a "miss".**

So a right answer with 3 hints (0.631) is neither a pass nor a miss. It sits in the gap.

### 2.4 The evidence weight

Each answer also gets a weight, which says how much it should move the belief numbers.

| Kind of item | Weight |
| --- | --- |
| Quiz question | 1.2 |
| Worked exercise | 1.8 |
| Wrong answer given very fast (under 15% of the expected time) | weight x 0.3, treated as a guess |

The weight only affects the belief numbers. **It has no effect on the proof numbers.** A quiz answer and an exercise answer move ability by exactly the same amount.

---

## 3. Where a topic starts, before any answer

Every topic has a starting belief. It comes from the best source we have, in this order.

| Source | Starting belief | Notes |
| --- | --- | --- |
| A course grade (the student passed a course that teaches it) | Halfway between the grade and 0.75 | Grade 0.9 gives 0.825. Grade 0.6 gives 0.675. Grade 0.4 gives 0.575 |
| A claim at onboarding | Beginner 0.25, intermediate 0.55, advanced 0.85 | The claim is on a whole card, so every topic in that card gets the same number |
| Nothing | 0.75 | The cohort average |

If a topic is taught by two finished courses, the best grade wins.

A finished course also marks the topic as "completed". Completed is not Proven. It means "the student says they did this, now check it". That is what later gives the student a short check on the topic and not a full lesson.

**Ability starts at 0.50 for everyone**, whatever the grade or the claim. A student with a 9-pointer in the course and a student who has never seen the topic start the proof race from the same place.

---

## 4. The belief numbers

These answer "how good do we think the student is?"

### 4.1 The two buckets

Think of two buckets for each topic: a "got it" bucket and a "didn't get it" bucket.

- A right answer pours its weight into the "got it" bucket.
- A wrong answer pours its weight into the "didn't get it" bucket.
- **Belief** is the share that sits in the "got it" bucket.

A fresh topic starts with 1.5 in "got it" and 0.5 in "didn't", so belief is 0.75. Those starting buckets are small, so the first few answers move belief a lot. Later answers move it less, because the buckets are fuller.

### 4.2 The cautious estimate

Next to belief there is a **lower bound**. It is the pessimistic end of the estimate: "we are 75% sure the student is at least this good". With few answers it sits well below belief. As answers come in, it climbs toward belief.

### 4.3 The chance the topic is mastered

A third number, **P(mastered)**, is the chance the student has "got" the topic. In practice it mostly tells you what the last answer was:

- after one right answer it jumps to about 0.99
- after one wrong answer it drops to about 0.15

It swings that hard every time, so don't read it as a slow, careful measure.

### 4.4 Worked example: a new topic, quiz answers

Twelve right answers in a row:

| After answer | Belief | Lower bound | P(mastered) | Ability |
| --- | --- | --- | --- | --- |
| start | 0.750 | 0.597 | 0.55 | 0.500 |
| 1 | 0.842 | 0.763 | 0.99 | 0.549 |
| 2 | 0.883 | 0.830 | 1.00 | 0.592 |
| 3 | 0.907 | 0.866 | 1.00 | 0.630 |
| 6 | 0.940 | 0.915 | 1.00 | 0.716 |
| 12 | 0.962 | 0.946 | 1.00 | 0.813 |

Six wrong answers in a row:

| After answer | Belief | Lower bound | P(mastered) | Ability |
| --- | --- | --- | --- | --- |
| start | 0.750 | 0.597 | 0.55 | 0.500 |
| 1 | 0.481 | 0.285 | 0.15 | 0.451 |
| 2 | 0.361 | 0.197 | 0.15 | 0.408 |
| 3 | 0.293 | 0.154 | 0.15 | 0.370 |
| 6 | 0.197 | 0.102 | 0.15 | 0.284 |

Look at how fast belief moves compared with ability. After three right answers belief is already 0.907, but ability is only 0.630.

### 4.5 Forgetting

While a student does nothing on a topic, belief slides down toward a floor of 0.30. It loses half the distance every 60 days. The buckets also empty out, so the engine becomes less sure.

A topic at belief 0.957 after ten right answers, then left alone:

| Days idle | Belief |
| --- | --- |
| 1 | 0.950 |
| 7 | 0.907 |
| 30 | 0.765 |
| 60 | 0.629 |
| 120 | 0.464 |
| 365 | 0.310 |

**Ability does not decay at all.** It stayed at 0.789 on every row above.

One practical point: the clock is per student and it is simulated. An answer moves it by 0.01 of a day. It only moves by real amounts when someone presses "advance the clock" or runs a simulated week (which adds 7 days). So in a normal click-through session, you will see no forgetting.

---

## 5. The proof numbers

These answer "can we call this topic Proven?"

### 5.1 Ability

Ability is a single number that goes up after a right answer and down after a wrong one. The size of the step depends on how surprising the answer was:

- A right answer from a student we already think is strong moves it a little.
- A right answer from a student we think is weak moves it more.

In numbers: the new ability score moves by 0.4 times (effective score minus current ability), on an internal scale. What shows on screen is that scale squashed into 0 to 1.

The steps are small. From a start of 0.50, right answers take it to 0.549, 0.592, 0.630, 0.663 and so on. Each step is smaller than the last.

### 5.2 The other trackers

The engine also keeps, for each topic:

- **Checks taken.** Every marked answer on the topic. Not sittings, answers.
- **Different ones right.** How many *different* questions the student has passed. Passing the same question five times counts as one.
- **Misses in a row.** Goes up on a miss. Resets to 0 on a pass. A score in the gap (0.50 to 0.70) leaves it alone.
- **Right in a row**, and whether the student has *ever* had three right in a row.

### 5.3 The Proven rule

A topic is Proven when all four are true:

1. at least 3 checks taken
2. at least 2 different questions passed
3. the latest answer was not a miss
4. ability is at least 0.85

The first three are easy. **The fourth is the one that takes time.**

### 5.4 How long it takes

| Situation | Answers needed to reach Proven |
| --- | --- |
| Every answer right, no hints | 17 in a row |
| Same, but the student has a 0.9 course grade | 17 in a row (the grade does not help) |
| Every answer right, 1 hint each | 82 |
| Every answer right, 2 hints each | Never. Ability levels off at 0.733 |
| Every answer right, 3 hints each | Never. Ability levels off at 0.631 and none of them count as a pass |
| 8 right, 1 wrong, then all right | 20 in total. One slip costs about 3 extra answers |

Why "never" with hints: ability drifts toward the student's usual effective score. If every answer scores 0.733, ability settles at 0.733 and stays under 0.85.

The same thing applies to accuracy. A student who gets 80% right has an ability that hovers around 0.79. They only cross 0.85 during a lucky streak.

### 5.5 The screenshot from the meeting

In the 16 Nov walkthrough, a topic showed "3 of 3 checks, 2 of 2 right" but ability only 0.54 against 0.85. This is that case:

| Answer | Result | Checks | Different ones right | Ability |
| --- | --- | --- | --- | --- |
| 1 | right | 1 | 1 | 0.549 |
| 2 | wrong | 2 | 1 | 0.495 |
| 3 | right | 3 | 2 | 0.544 |

Both bars on screen are full. The student still needs 16 more clean answers in a row, because the bars show rules 1 and 2 and the wait is all in rule 4.

A second catch: most topics don't have many questions. If a topic has only one markable question, rule 2 can never be met, so that topic can never be Proven.

---

## 6. What Proven does, and reviews

When a topic becomes Proven:

- It leaves the week. No more lessons or checks for it.
- Topics that were waiting on it can open.
- It goes on the review ladder.

### 6.1 The review ladder

A Proven topic comes back for a short check after 1 day, then 3, 7, 14, 30, 60 and 120 days. At most 8 reviews are put in one week.

- **Right answer at a review:** move one step up the ladder. The next review is further away.
- **Wrong answer at a review:** the topic is no longer Proven. It comes off the ladder and goes back into the normal week.

A worked run:

| Review | Result | Proven? | Ability | Next review in |
| --- | --- | --- | --- | --- |
| day 1 | right | yes | 0.863 | 3 days |
| day 4 | right | yes | 0.869 | 7 days |
| day 11 | right | yes | 0.874 | 14 days |
| day 25 | wrong | no | 0.831 | off the ladder |

After that wrong answer, the student needs 3 right answers in a row to get Proven back. The ladder then restarts from the 1-day step. How many it takes depends on how far above 0.85 ability was before the slip. A topic that had only just been Proven needs 5.

### 6.2 What does not un-prove a topic

Time alone never un-proves a topic. Forgetting lowers belief, but Proven depends on ability, and ability doesn't decay. The only thing that takes Proven away is a wrong answer.

---

## 7. The triggers: what can fire after an answer

After each answer the engine compares the topic's state before and after. Four things can fire.

### T1: "You showed you already know it"

Fires the moment a topic goes from not Proven to Proven. Nothing special is done. The week is rebuilt and the topic simply isn't in it any more.

### T2: "These answers were hard going"

Under `d017` this uses the wheel-spin rule: **10 or more answers on the topic, and never three right in a row.**

This is slow to fire. Six wrong answers in a row do not trigger it. In a test run with one right answer in every three, it first fired on the tenth answer.

When it fires, the engine builds a **repair path**: the weak topics underneath this one, foundations first, then the topic itself. That path goes into the week ahead of normal lessons. Topics that depend on the struggling one are pushed back until the repair is done.

The repair is dropped as soon as the latest answer on the topic is a pass.

### T3: "A course is done but the skill isn't checked yet"

This is about topics marked "completed" but not Proven. It doesn't need an answer to exist. It is worked out fresh every time the week is built.

- A completed topic gets a short **check** (up to 3 quick questions), not a full lesson.
- Topics that depend on it are **held** until the check goes well enough.

"Well enough" in the app means the routine gate: at least 3 answers, P(mastered) at least 0.85, and the latest answer not a miss. This gate uses the belief numbers, so it opens much sooner than Proven. Three right answers open it.

### T4: "Your answers and your goal point different ways"

Fires for a topic the goal needs when both are true:

- at least 4 answers on the topic
- the chance of the student reaching the goal's level (0.70) is under 20%

In the same test run (one right in three), it first fired on the fifth answer, when belief was 0.504.

The student then gets an offer with two options:

- **Option A, close the gap.** A path through the weak topics underneath, then the topic, until belief reaches 0.75.
- **Option B, change goal.** The other goal that fits the student's evidence best.

Nothing changes until the student picks. Picking A adds the path to the week. Picking B changes the goal and re-solves the semester plan.

### If several fire at once

All of them are applied. The plan version is labelled with the most important one, in this order: struggle, completed-unverified, proved it, goal mismatch.

---

## 8. How the week is rebuilt

The week is rebuilt from scratch from the current numbers. It is never patched. The time budget is the student's weekly hours.

Time is given out in this order:

1. **Reviews** that are due (section 6).
2. **Repairs that serve a current course**, up to half of the academic share.
3. **Current-semester course topics.** 60% of the week is the academic share, split evenly between the courses so each one moves every week.
4. **Repairs that serve the goal**, up to half of the time that is left.
5. **Goal topics** with the rest.
6. Anything still unused goes back to repairs and course topics.

For each topic, the engine picks what to give:

- already Proven: nothing
- completed but not Proven: a short check
- anything else: a lesson (a note or video, one exercise, and quiz questions)

A topic that doesn't make it in is listed with a reason:

- **held**: waiting on a check of something underneath it
- **deferred**: behind a struggling topic, or no time left this week
- **no material**: there is nothing in the catalogue to schedule

So after an answer, the week can change in these ways: a block disappears (Proven), a check gets shorter (fewer checks left), a repair path appears or goes, a held topic opens, or a deferred topic moves in because time was freed.

---

## 9. What an answer does not change

**The semester plan.** Answers never re-solve which courses sit in which semester. Only four things do: rejecting a course, changing the goal, an admin edit, or picking option B.

So "adaptation after a quiz" in today's prototype means the week changes. The multi-semester plan stays as it was.

---

## 10. Saving and explaining the change

- All the answers in a block are logged one by one, and each updates the numbers in turn. The week is rebuilt once at the end.
- The new plan is checked by an independent verifier. A plan that fails is never saved.
- If the new plan is the same as the old one, no new version is saved.
- If it differs, a new version is saved with a "delta": the trigger, the before and after numbers for each topic touched, and every block added, removed, resized, held or released.
- The explanation the student reads is worded from that delta. The numbers come from code. The model only writes the sentence.

The answer log is the source of truth. The per-topic numbers are a cache. When an admin edits a score, the engine replays the whole log from the starting beliefs to rebuild them.

---

## 11. Which number controls what

| Decision | Uses |
| --- | --- |
| Proven (and so: leaving the week, reviews, T1) | Ability, different questions passed, latest answer, checks taken |
| Struggling (T2) | Checks taken, and whether there was ever a run of three |
| Dropping a repair | Latest answer was a pass |
| Opening held topics (T3 gate) | P(mastered), checks taken, latest answer |
| Goal mismatch (T4) | The two buckets and checks taken |
| Option A finished | Belief at 0.75 or more |
| What forgetting changes | Belief, lower bound, P(mastered). Not ability |

---

## 12. Things worth knowing (observations, not proposals)

1. **Proven is slow.** Seventeen clean answers in a row from a standing start, and prior grades don't shorten it.
2. **Hints can put Proven out of reach.** One hint per answer makes it 82 answers. Two or more per answer and it never happens.
3. **The on-screen bars fill long before Proven.** "3 of 3 checks" and "2 of 2 right" are rules 1 and 2. The wait is in ability.
4. **The struggle trigger is slow.** A student can get six in a row wrong and nothing fires until the tenth answer.
5. **Topics with one markable question can't be Proven.** They need two different questions passed.
6. **Short-answer questions move nothing.** Checks can include them, but they are never marked.
7. **Quiz versus exercise makes no difference to proof.** The weights only change belief.
8. **Time never un-proves a topic.** Only a wrong review does.
9. **Belief and ability often disagree.** After three right answers, belief says 0.907 and ability says 0.630. Both are on screen.
10. **Forgetting only shows when the clock is advanced.** A normal session barely moves it.

---

## Where each part lives in the code

| Part | File |
| --- | --- |
| Marking | `prototype/api/grading.py` |
| Submit endpoint | `prototype/api/main.py` (`submit`) |
| Answers into evidence, the clock | `prototype/api/engine.py` (`submit_block`) |
| Effective score and weight | `experiments/prototype_1/normalizer.py` |
| Belief update, ability, the Proven rule, the review ladder | `experiments/prototype_1/kt_engine.py` |
| Forgetting | `experiments/prototype_1/kt_variants.py` (V7) |
| Presets and their numbers | `experiments/prototype_1/settings.py` |
| Triggers | `experiments/prototype_1/triggers.py` |
| One re-plan per block, the delta | `experiments/prototype_1/orchestrator.py` (`process_events`) |
| The week, checks, repair paths | `experiments/prototype_1/micro.py` |
| Goal mismatch offers | `experiments/prototype_1/divergence.py` |
| Answer log and replay | `experiments/prototype_1/event_store.py` |
| What the screens show | `prototype/api/views.py` |
