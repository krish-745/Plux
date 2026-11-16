# Adaptive question difficulty: what to try, in order

Status: proposal from stream 5 (tech-2), 16 Nov 2026. Not a decision. It feeds T025 (adaptation) and needs a yes
from the tech lead before anything outside `engine/` changes.

## 1. The problem

A student should not get questions in a random order of difficulty. A question that is far too easy teaches
nothing and tells us nothing. A question that is far too hard only frustrates. The question we give next should
depend on what we currently believe about the student's level in that skill.

The brief asks for this in several places (`docs/PS.md`):

- Section 2.4: assess continuously, and adapt on assessment scores, exercise performance, number of attempts,
  time spent and topics repeatedly missed. A struggling student gets extra explanations, exercises or
  prerequisite content. A student who shows mastery skips introductory material.
- Section 2.2: record the source of each piece of evidence and weigh it. Assessed results are strong.
  Self-declared skills are weak until backed by evidence.
- Section 2.3: never assign content the student has already mastered.
- Section 7, Mastery Evaluation (15%): the diagnostic is "short and adaptive", generated questions and grading
  are reliable, and mastery is based on tested evidence.
- Section 7, Adaptation (15%): move the student toward the goal efficiently, without redundant content.
- Section 7, Engineering (10%): consistent results on re-runs, and a sound split between the LLM and
  deterministic code. Section 6 adds no GPU and a 5 GB image limit.

## 2. What the engine does today

Read from the code on 16 Nov. `diagnose.py` and `next_step.py` were read in full, the rest by their header notes.

| Piece | What it does | Where |
| --- | --- | --- |
| Ability and difficulty | One ability number per leaf skill and one difficulty number per question, on the same Elo scale. Ability moves after each answer. | `engine/diagnose.py` |
| Hints | A hinted correct answer counts half. | `engine/diagnose.py` |
| Diagnostic picking | Least-tested skill first, then the question closest to a 50% chance of success. | `engine/diagnose.py` (`_pick`) |
| Test-out | Three questions of rising difficulty. One miss ends it. Three clean answers is proven. | `engine/diagnose.py` |
| Stopping | 3 questions for placement, 12 at most for finding gaps, earlier once every skill has two answers. | `engine/diagnose.py` |
| Next step | Review due, then a struggling prerequisite, then the next core card. Struggling is 2 of the last 3 assessed attempts failed. | `engine/next_step.py` |
| Prerequisites | A student is never sent to a card whose prerequisite card is not started. | `engine/next_step.py` |
| Revision timing | A fixed ladder of 1, 3, 7, 14, 30, 60, 120 days. FSRS runs in shadow for comparison. | `engine/review.py`, `engine/fsrs.py` |

The gaps:

1. Practice has no difficulty targeting. `next_step` says "practise this card" but nothing picks which
   question or how hard.
2. A rating has no confidence. An ability built on one answer is trusted like one built on ten.
3. Question difficulty is set once and never corrected by answers.
4. Nothing gets easier when a student slips. There is no switch to a hint, a worked example or a simpler format.
5. Time taken and number of attempts are not used.
6. No code in `app/` or `experiments/prototype_1` calls `diagnose`. It runs only in tests and experiments.

## 3. How the options were judged

The source was an outside survey of how modern tutoring systems choose question difficulty (item response
theory, adaptive testing, Elo, Glicko-2, FSRS, deep knowledge tracing, reinforcement learning). The survey was
not written for our brief and it ranks methods by how advanced they are. We ranked them by four tests instead:

1. **Does it work with no real answer data?** We have about 100 questions and simulated students. Any method
   that must be fitted on thousands of real answers fails this test.
2. **Does the brief ask for it?** A method that maps to a line in section 2 or a rubric row goes up.
3. **Is it deterministic and explainable?** The same evidence must give the same question on every run, and we
   must be able to tell the student why this question came next.
4. **Can one person build and check it before 6 Dec?**

## 4. What to try, in priority order

### 4.1 Pick practice questions by level

**What.** When the next step is "practise" or "unblock", choose the question from the bank instead of leaving it
open. Use the student's ability for the skill and each question's difficulty to work out the chance of a
correct answer. Pick the unseen question whose chance sits inside a target band. If nothing sits in the band,
take the nearest one.

**Why a different target from the diagnostic.** The diagnostic wants to learn about the student, so it aims at
a 50% chance, where one answer tells us the most. Practice wants the student to learn and keep going, so it
aims higher. The usual band in the learning literature is roughly 70 to 85% success. That figure is a starting
value from general knowledge, not from our data, and it should be a config value we test in `experiments/`.

**Why first.** It is the gap the question was about, and it is cheap: the ability and difficulty numbers exist
already, so this is a new selection rule and not a new model. It maps to "exercise performance" in section 2.4
and to "without redundant content" in the Adaptation row.

**Rules that go with it.**

- Only pick questions for skills whose prerequisites are proven. This is the "mask" idea from the survey's
  reinforcement learning section, kept as a plain rule.
- Never pick a question for a skill that is already proven and not due for review (section 2.3).
- Do not repeat a question the student has seen recently.
- Spread picks across the card's failing skills, so practice does not drill one skill.
- Ties break on question id, so re-runs give the same pick.

**Done when.** A test shows that for a fixed student and bank, the picked question is in the band, and that a
stronger simulated student gets harder questions than a weaker one on the same card.

### 4.2 Put a confidence number on every rating

**What.** Next to each ability number, keep an uncertainty number. It starts wide and shrinks with each
assessed answer. Do the same for each question's difficulty. This is the core idea of Glicko, in a simple form,
without its volatility part.

**How it is used.**

- **Starting point.** A self-declared skill sets the starting ability a little higher but leaves the
  uncertainty wide. A course grade narrows it somewhat. A tested answer narrows it most. This is the
  weak-versus-strong evidence rule from section 2.2, expressed as one number.
- **Step size.** When uncertainty is wide, each answer moves the ability a lot. When it is narrow, each answer
  moves it a little. Today the step is a fixed constant.
- **Mastery gate.** A skill counts as proven only when the ability is above the bar and the uncertainty is
  below a threshold. That guarantees a minimum amount of tested evidence, so one lucky answer cannot prove a
  skill. This is "mastery based on tested evidence" from the Mastery row.
- **Stopping the diagnostic.** Stop when uncertainty is low enough, with the current counts as an upper limit.
  That is what "short and adaptive" means: a clear student finishes in fewer questions.
- **Decay over time.** Uncertainty can widen slowly when a skill has not been tested for a long time. This
  links to revision but is optional.

**Why second.** Items 4.4 and 4.5 are unsafe without it, and it is the strongest answer we have to two rubric
rows at once (Personalisation: weigh evidence by reliability; Mastery: tested evidence).

**Cost.** It changes the record for ability, so `engine/types.py` and the card roll-up in `engine/cards.py`
are touched. The thresholds need an experiment to set.

**Done when.** A test shows that a student with one correct answer is not proven, that the same student with
several is, and that a self-declared student starts with wider uncertainty than a graded one.

### 4.3 Make it easier when the student slips

**What.** When a student misses twice on a skill, or their chance of success on every available question falls
below the band, keep the same skill but lower the load. The ladder, from most to least support: a worked
example, then a hinted question, then a multiple-choice question, then an open question. Move one rung down on
a miss and one rung up on a clean answer.

**Why.** Section 2.4 gives this as its own example of adaptation: the struggling student "could receive
additional explanations, exercises, prerequisite content". It is also the easiest adaptation to show in the
demo video, because the screen visibly changes.

**What it needs.** Each question needs a format tag, and some skills need a worked example. That is content,
so it touches stream 4 (question data) and stream 6 (the Professor, who delivers hints). File a task to those
owners instead of changing their paths. Supported answers must count for less as evidence, the way a hinted
answer already counts half.

**Done when.** A simulated student who fails two questions on a skill gets a more supported format next, and
the support level is written into the step so the Professor can explain it.

### 4.4 Use time taken and number of attempts

**What.** Today an answer is right or wrong, or half if hinted. Give partial credit by how the answer was
reached:

- correct, first try, no hint: full credit
- correct after a hint: half (as now)
- correct on a later attempt: reduced credit
- correct but much slower than the question's expected time: slightly reduced credit

**Why.** Section 2.4 lists "number of attempts" and "time spent" by name. Using them is a direct match to the
brief, and it separates a student who knows a skill from one who got there by trial.

**Care needed.** Time is noisy. A student may step away from the screen. So time should only ever reduce credit
a little, never decide pass or fail, and it needs an expected time per question. Attempts are a cleaner signal
and should be done first.

**Done when.** The answer record carries attempts and seconds, and a test shows a third-try correct answer
moves ability less than a first-try one.

### 4.5 Let question difficulty update from answers

**What.** After each answer, move the question's difficulty a little as well as the student's ability. If
strong students keep missing a question, it is harder than its label. Use the question's uncertainty from 4.2
so a new question moves fast at first and then settles.

**Why.** The Mastery row asks that "generated questions and grading are reliable". An LLM-written question has
a guessed difficulty. This is how the guess gets corrected without a pilot study. Until a question has settled,
its answers should count for less in the student's rating, so a badly labelled question cannot distort a
student's level.

**Care needed.** Re-runs must stay consistent. Difficulty should be recomputed from the stored evidence in
order, never changed in place, so a reset and replay gives the same numbers. With only simulated students the
update mostly learns the simulator, so in the submission this is a mechanism we demonstrate, not a result we
claim.

**Done when.** A replay of the same evidence gives the same difficulties, and a mislabelled question in a
simulation drifts toward its true difficulty.

### 4.6 Wire it into the app

**What.** Have the running product call the diagnostic and the new practice picker, so a student actually gets
level-matched questions and the step carries the reason for the pick.

**Why last.** It is plumbing and not a new approach, and it crosses into streams 6 and 7. But nothing above
reaches a student or the demo until it is done, so it must not be dropped.

## 5. Later, if time allows

- **FSRS for revision timing.** It answers "when to ask again", which is a different question from "how hard".
  It already runs in shadow. The link to this doc: when a memory is fading, start the review with an easier
  question.
- **Sharper diagnostic picks** (expected model change, information over a range of abilities). Small gain on
  a bank of about 100 questions.
- **LLM-written questions at a requested difficulty.** Strong in a demo. The real difficulty is unverified and
  grading is less reliable, so it is only safe after 4.2 and 4.5.

## 6. Not building, and why

| Method | Why not now | Where it goes |
| --- | --- | --- |
| Full item response theory with discrimination, maximum information picking | Needs hundreds of real answers per question to fit | Report: the upgrade path with real students |
| Full Glicko-2 with volatility | The simple uncertainty number in 4.2 gives most of the value | Report |
| Deep knowledge tracing | Needs very large answer logs | Report |
| Reinforcement learning policies | A policy trained on our simulator only learns the simulator. Hard to explain, hard to repeat | Report: future work |
| SM-2 | Outdated, replaced by FSRS | Skip |
| Half-life regression | Needs data we do not have | Skip |
| Exam paper generation by genetic search | Built for cohorts, not one student | Skip |
| Quantum learner models | Research only | Skip |

## 7. Open questions

| Question | Owner |
| --- | --- |
| Is this order agreed, and does it become the T025 plan? | tech lead |
| Target success band for practice: start at 70 to 85% and tune by experiment? | tech-2 |
| Who adds format tags and worked examples to the question data (4.3)? | tech lead, stream 4 |
| Does the answer record carry attempts and seconds today (4.4)? | stream 7 |
