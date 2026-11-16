# How our engine works today, and how to make it much better: onboarding, personalisation, adaptation, mastery

## Context
This is a comparison, not a coding plan. It walks through the engine from onboarding to personalisation (the plan and its changes), adaptation (how the ability score moves) and mastery (keeping skills over time). At each step it says what prototype 1 does today, what the 16 Nov meeting wanted, and what we should do instead, with the reasons and sources. Big improvements come first. Small tweaks are at the end or left out. Everything here is a proposal. Anything that changes stream 5 or 6 code becomes a task for that stream's owner.

**How each idea is labelled:**
- **Agreed, not built:** we already decided it (D017, the PRD) but it isn't switched on.
- **Tested:** T020 has numbers for it.
- **Meeting:** it came from the 16 Nov meeting.
- **New:** it came from competitors or research.

---

## The short version
"If we only do five things, these are the five:
1. **Onboarding becomes a short test that uses the graph,** not a chat. Each answer settles several skills at once, and we stop as soon as one more question wouldn't change the plan.
2. **Speed stops being a penalty.** We learn each student's own pace. Slow and right means 'knows it, not fluent yet'. It doesn't mean 'doesn't know it'.
3. **The ability score moves fast at first and slower later.** Right now three right answers only get a student to 0.54, so nobody ever reaches 0.85. That's why the simulated student mastered nothing.
4. **Mastery gets levels: understands, can implement, keeps it.** Harder questions are generated as the student climbs.
5. **Revision becomes part of the plan.** Skills fade, review cards show up on a fixed schedule, and a topic the student keeps redoing after mastering it gets archived."

---

## 1. Onboarding

**Today, in plain words.** We ask up to six "I know this" claims. Each one is 'a little' or 'comfortable', and the claim sets the same flat guess for every topic in that card: 0.55 or 0.85. Then there's a check of up to eight questions, which the student can skip. 'Don't know' counts as wrong. Grades and CGPA come later, so on day one a finished course counts as a bare pass and CGPA is zero. The adaptive diagnosis code in `engine/diagnose.py` exists but isn't wired in. The PRD asked for 2 to 3 placement questions and 12 or fewer in total. The code allows 8, so we are already off the PRD.

**What the meeting said.** Test, don't interview. Let an LLM map vague words onto graph cards, with at most one follow-up, and make that a tap, not typing. Use prerequisite links so one answer settles many skills. Ask from the middle of a chain first, like binary search. Test 'understands' and 'can implement' separately. Stop when one more answer won't change the plan: about 3 per card, about 12 in total, 5 to 8 minutes. Keep learning after onboarding, and when unsure, plan a 5-minute check rather than a skip.

| Part | What we do today | What we should do | Why it's better | Label |
| --- | --- | --- | --- | --- |
| Where we start | We start from the student's claims and treat them the same across a whole card. | We start from grades and finished courses first. Claims only decide which topics to test first, never the result. | Grades are real evidence. Claims are mostly guesses, and students often overrate themselves. | Meeting, new |
| The follow-up | There isn't one. A claim is one of two buttons. | An LLM maps the student's words to cards, then asks one tap question: "Which of these have you used? Bubble, merge, quick, heap, topological." | One tap covers five skills in a few seconds. Typing explanations covers almost nothing. | Meeting |
| Which question to ask | We ask 2 to 3 questions per subject, in a fixed order. | We ask from the middle of a prerequisite chain. A right answer marks the skills below it as likely known. A wrong one marks the skills above it as likely unknown. | This is how ALEKS works: each answer settles many skills, so we need far fewer questions. | Meeting, new |
| Two kinds of knowing | One score per topic. | Two levels: "understands" (what does the array look like after one partition?) and "can implement" (find the bug in this quicksort). We only test implementing when the goal needs it. | A software-engineer goal needs code. A theory exam doesn't. | Meeting |
| When to stop | We stop at a fixed count of up to 8. | We stop when one more answer wouldn't change the first week's plan. As a guard: at most 3 per card and about 12 in total. | The rule gives a reason for the number, which the meeting asked for. ALEKS also keeps its school check short, at most 16 questions. | Meeting, new |
| "Don't know" | Counted as wrong. | Kept as its own answer. It tells us "start teaching here" with no guessing noise. | It stops honest students from being scored like guessers. | New |
| After onboarding | The check can be skipped, and claims stay as "you said so". | Week one opens with 5-minute checks on anything we're unsure about. If we're unsure, we check before we skip. | Guessing wrong is cheap if we check early. The costly mistake is assuming a student knows something they don't. | Meeting |

"So the big change is that onboarding stops being a form and becomes a small, smart test. For 'a little sorting, a little DP' it's about six questions and four minutes, and we end up knowing far more than 'sorting: beginner'."

---

## 2. Personalisation: the first plan and how it changes

**Today.** CP-SAT builds the semester plan, and compose builds the week. That part is built and tested, and the independent checker re-checks every plan. But four things are wrong:
- The planner reads a copied `graph.json`, not Postgres. A fresh clone crashes, and admin edits are ignored (the meeting's first to-do).
- The engine re-plans after every single answer.
- The meeting saw plan versions change with "No trigger" written on the card.
- The same week showed topics both added and removed.

| Part | Today | Improvement | Why | Label |
| --- | --- | --- | --- | --- |
| Where the graph comes from | A copied JSON file that nothing keeps in sync with the database. | The planner reads the graph from Postgres at start, and again whenever an admin changes it. | One copy of the truth. Fixes the fresh-clone crash and makes admin edits count, which the PS requires. | Meeting (first to-do) |
| How often we re-plan | After every answer. | Once per block: all the answers on one topic in one sitting. | Fewer jumpy plans, and no week where a topic is added and then removed. | Agreed (D017), not switched on |
| Every new version | Some versions have no trigger. | Every saved version names its trigger and the event behind it. If nothing triggered it, it isn't saved. In the app, small changes are logged quietly and only real changes are shown. | Fixes the "No trigger" bug, and the student only sees changes that matter. | Meeting |
| Sizing the first week | Fills the student's hours assuming an average pace. | Size week one from the student's own pace in onboarding (seconds per question against the norm) and their hours. Then correct it after week one. | Slow learners don't start with a week they can't finish. Research shows each student's learning speed is worth modelling (Yudelson 2013). | New |
| Topics nobody can prove | They sit at 0.55 forever. | List them as "can't be proven yet, no questions" and generate questions for them at runtime. | Today some topics can never be mastered, which looks like a bug to the student. | Meeting |
| Outside work | External courses and internships aren't in the plan. | Let them in as evidence and as plan items, at a lower weight than a graded check. | Students learn outside class too, and the plan should know that. | Meeting |
| Changes to watch | None. | A "shadow week": for the first week, log what the plan would change without changing it, then check those changes were sensible. | Duolingo ran Birdbrain this way before launch. It's a safe way to tune triggers. | New |

---

## 3. Adaptation: how the ability score moves

**Today.** Each answer goes through a normaliser:
- An attempt penalty.
- A slow-answer penalty above 1.5 times the expected time.
- Fast wrong answers count only 30%.

Hints are counted as extra attempts. Proof needs three or more answers, two or more different ones right, the last one not wrong, and ability of at least 0.85. Ability moves a small fixed step each time, and the meeting saw 3 of 3 right leave ability at only 0.54. The live trigger setting is still the old `baseline`, even though D017 agreed the new rules on 14 Nov.

### The big fixes
| Problem | Why it happens | Fix | Label |
| --- | --- | --- | --- |
| Ability barely moves: 0.54 after 3 right. | Every answer moves ability by the same small step, however little we know about the student so far. | Make the step big when we know little and smaller as evidence builds up. Elo variants used in learning systems do this, shrinking the step as attempts grow (Pelánek's work on Elo in education). Harder questions also move the score more than easy ones. | New |
| Being slow is punished. | The time penalty assumes everyone works at the same speed. | Measure speed against the student's own normal pace, not a fixed time. Slow and right means "knows it, not fluent", which raises the target for practice but doesn't cut mastery. Very fast and wrong is still treated as a likely guess. | Meeting, new |
| The rapid-guess limit is fixed. | One cut-off of 15% of expected time and under 50% score, for every question. | Set the cut-off per question from how long people usually take on it (Wise and Kong). Start from a fixed default and update it with the frozen calibration, so replays stay the same. | New |
| Hints are treated like wrong tries. | `attempts = 1 + hints`. | Log hints separately. A hint before the first try (help-seeking) and hint after hint (hint abuse) mean different things. Use them to choose the next step, not to cut the score twice. | Agreed (ADP-03), not built |
| Struggle fires too often. | The 2-of-3 rule raises about 18 false alarms per 100 answers. | Switch on wheel-spin: 10 tries without 3 right in a row. That's about 0.7 false alarms per 100, at the cost of about 9 answers of warning instead of 2. | Tested, agreed (D017) |
| The thresholds are guesses. | 0.85, 0.70, 20% and 0.60 are all hand-set. | Keep them fixed for the demo, but record every one in `settings.py`. Re-fit them from real activity at set points, not live. The meeting noted the goal threshold was remembered as 25%; the code says 20%. | Meeting, new |

### Pace and behaviour signals: what to track
| Signal | What it tells us | What we'd do with it | Today | Label |
| --- | --- | --- | --- | --- |
| Time per answer, against the student's own pace | How fluent they are | Slow and right gets more practice. Fast and right moves the student up a level sooner. | A penalty against a fixed time | Meeting, new |
| Very fast wrong answers | They probably guessed or didn't try | Count it less. If it keeps happening, check in kindly rather than penalise. | Counts 30%, and the guess check isn't wired in | New |
| Hints | Needed help | Hint first means guided mode. Many hints means step down a level. | Counted as attempts | Agreed (ADP-03) |
| "Don't know" | An honest gap | Start teaching right there. | Counted as wrong | New |
| Skipped steps | The plan is too much, or the step is boring | Rebalance the week, and after several skips change the pace. | Not read | Agreed (ADP-04) |
| Coming back to a mastered topic again and again | Comfort zone, avoiding hard topics | Say "you've already got this" and archive it from the week. | Not read | Meeting |
| Gaps between sessions | Drifting away, or forgetting | Bring due reviews forward, and make the next session shorter and easier to start. | Not read | New |
| How long sessions last against what they planned | The real pace | Correct the weekly hours. | Stored, not used | Agreed (pace dial) |
| How sure they felt (optional tap) | Confident and wrong is a misconception | Give an explanation, not just another question. The research on this is mixed, so log it first and use it later. | Not asked | New |

**Rules every new signal must follow:**
- It goes into the evidence log, so an admin edit plus a replay still gives the same plan (PS section 5).
- It stays on our machine.
- It never shames: no streak guilt (PRN-08).

---

## 4. Mastery: proving a skill and keeping it

**Today.**
- There's one proof bar, and no levels.
- Proven skills are never reviewed, because the live setting has no review ladder.
- Ability fades with time only when a new answer arrives, so a student who stops using the app never sees anything fade.
- On the simulated students, the bar as built called about half the cards Proven when they weren't really known: 54% false-Proven on sim-1, 12% on sim1b. The fishbone's "8%" came from a different run, the closed-loop run on real data. We should always say which number we mean.

| Part | Today | Improvement | Why | Label |
| --- | --- | --- | --- | --- |
| When a skill counts as proven | Bar only (live setting). | Bar plus Elo at 0.85 or above. | False-Proven drops from 54% to about 9% on sim-1, at about 4 more checks per card. D017 accepted that cost. | Tested, agreed |
| Levels | One bar. | Four steps the student can see: tried, understands, can implement, keeps it. A strong first try can jump a level, and a weak result drops one. | Khan Academy does this, and the meeting asked for it. It shows progress before full proof, so a student never sits at "0.54, why?" | Meeting, new |
| Questions | Fixed questions from the graph, and some topics have none. LLM questions repeat with only the wording changed. | Generate questions at runtime, tagged with a difficulty, and make each one harder as the level rises. Vary the format by level: multiple choice, then fill-in, then code or short written answers graded against a rubric. Reject any new question that is the same as an old one. | We can't pre-build every question, and repeats teach nothing. | Meeting |
| Too much practice | Nothing checks it. | Stop asking once more answers wouldn't change the estimate. The same "would it change anything?" rule as onboarding. | Research on mastery rules shows over-practice is a real cost (Pelánek and Řihák 2018). | Meeting, new |
| Revision | No reviews. Skills fade only on paper. | Switch on the fixed ladder: reviews at 1, 3, 7, 14, 30, 60 and 120 days, at most 8 a week. Show a strength bar that drops over time, and pull review cards into the week. | T020 found a plain fixed ladder did as well as or better than smarter schedulers once forgetting was modelled. Duolingo uses a strength bar that fades in the same way. | Tested, agreed (D017), meeting |
| Credit for related practice | None. | When a student passes a harder topic, give part of a review's credit to the prerequisites it used. | Math Academy's FIRe does this, so fewer separate reviews are needed. | New |
| Fancier review schedulers | Not used. | Wait. FSRS and half-life regression need real review data to tune. On our simulated students, no scheduler helped, because the simulation has no real spacing effect. | Saying this plainly stops us from claiming an improvement we can't show. | Tested |

---

## 5. Triggers: today and proposed

| Trigger | When it fires today | What we propose | Label |
| --- | --- | --- | --- |
| T1 fast-forward | The topic becomes proven. | Same, but it fires on the "understands" or "can implement" level the goal needs, and it also archives topics the student keeps redoing. | Meeting |
| T2 struggle | Two misses in a row, or one weak answer while ability is under 0.60. About 40% of events fire it. | Wheel-spin (10 tries without 3 right in a row), then step down to guided practice or a prerequisite. | Tested, agreed |
| T3 done but not checked | A passed course or a finished module isn't proven yet. | Same, and it also covers everything onboarding wasn't sure about, with 5-minute checks first in week one. | Meeting |
| T4 goal looks out of reach | Four or more results, and under 20% chance of reaching the goal level. | Keep options A and B. Set the threshold from real activity later, and say the number in the doc (20%, not 25%). | Meeting |
| T5 student says no | Student rejects a course. | Same. Core courses can only go to "request an exception", and electives get the best swap. | Built |
| T6 new goal | The goal changes. | Same. | Built |
| T7 admin edit | Admin changes data, and the event log is replayed. | Same, but it must read live Postgres, or edits made in Adminer never count. | Meeting |
| **T8 slow but right (new)** | Not a trigger today. | Several right answers well over the student's own pace. Add fluency practice, and don't lower mastery. | New |
| **T9 drifting away (new)** | Not a trigger today. | No session for longer than the student's usual gap. Bring reviews forward, offer a short restart session, and send no guilt message. | New |
| **T10 exam coming (new)** | Named in the PRD (ADP-10), not built. | Exam within N days. Offer a sprint week of review and timed sets on that course. | Agreed (ADP-10), not built |
| **T11 review due (new)** | The `review_due` state exists, but nothing acts on it. | A ladder date is reached. Add a short review card to the week. | Agreed (D017), not built |

**Rules for all triggers:**
- One re-plan per block.
- Every plan version names its trigger.
- The priority order stays T7, T6, T5, then the struggle triggers, then the rest.

---

## 6. Events: today and proposed

**Today.** 11 events are named: `evidence_recorded`, `mastery_changed`, `goal_changed`, `constraint_added`, `hours_changed`, `grade_entered`, `step_skipped`, `session_ended`, `exam_near`, `kb_changed` and `review_due`. But there's no event bus. The prototype runs it all in one process, and only answers and the review-due state really exist.

| Event | Who writes it | What it should change | Today |
| --- | --- | --- | --- |
| `answer_given` (with time, hints, "don't know", confidence) | The quiz screen | Ability, then T1, T2 or T8 | Only the score goes in |
| `step_skipped` | The week screen | Rebalance the week. After several skips, change the pace. | Named, not read |
| `session_started` and `session_ended` | The app | Real pace, and T9 drifting away | Not read |
| `topic_revisited` (new) | The app | Archive the topic, via T1 | Doesn't exist |
| `review_due` | The review ladder | T11 adds a review card | Exists as a state only |
| `exam_near` | The calendar | T10 sprint | Named, not built |
| `grade_entered` | The student or an admin | Update cards, maybe move a course | Named |
| `kb_changed` | An admin or stream 4 | Re-check plans against live Postgres | Named. The planner reads JSON |
| `plan_changed` (new) | The engine | Logged with its trigger, and shown only if it matters | The trigger is sometimes missing |

---

## 7. What others do (short)
| Product | What we can learn from it | How sure we are |
| --- | --- | --- |
| ALEKS | A short adaptive placement over a map of skills. The school version asks at most 16 questions. | Published (EDM 2024 industry paper) |
| Duolingo | A strength bar that fades over time (half-life regression), and a new model run in shadow mode before launch. | Published paper. The engagement-gain figures are Duolingo's own claims. |
| Khan Academy | Mastery levels: attempted, familiar, proficient, mastered. Levels go up and down. | Help-centre page |
| Carnegie Learning MATHia | Separate detectors for gaming the system, stable across years of data. | EDM 2022 paper |
| Math Academy | Passing a harder topic counts as part-review of its prerequisites (FIRe). A short adaptive diagnostic. | Company pages. "10 times fewer questions" is their claim. |
| Squirrel AI | Different mastery bars per subject (0.75 for maths, 0.85 for English), and a pre-test that skips what's known. | Company-affiliated paper |
| Anki and FSRS | A personal forgetting model fitted to each user's own reviews. | Project documentation |

---

## 8. Open questions and owners (by role)
- **Product lead:** Do we show levels to students, and what are they called? Do we archive a topic automatically, or ask the student first?
- **Tech lead:** Do we accept 4 more checks per card (D017 says yes) when the onboarding cap is 12 questions? How do we grade runtime written answers?
- **Stream 5 (tech-2):** Switch the live preset to `d017`. Make the ability step depend on how much we know. Replace the slow penalty with a personal pace. Move the graph read to Postgres.
- **Stream 6 (tech-lead):** Runtime question generation with a difficulty tag, a repeat check, and a temperature of zero where possible.
- **The onboarding and diagnosis owner:** The graph-aware placement and the "would it change the plan?" stop rule.
- **Stream 2 (tech-pm):** Add false-Proven, reached-goal, questions asked at onboarding, and plan changes per week to the eval run. Do the retention-curve study from the meeting.

---

## Sources
**Repo:**
- `prototype/api/onboarding.py`, `prototype/api/diagnostic.py`
- `experiments/prototype_1/normalizer.py`, `triggers.py`, `settings.py`, `full_pipeline_detailed.md`
- `experiments/t020/T020-results.md` (P-best table, A1, A6 and A2 sections)
- `ops/decisions/D017-engine-picks-t020.md`
- `ops/insights/2026-11-16-meeting-kg-source-mastery.md`
- `docs/product/systems.md` (CARD, STR, ADP, ONB rows)
- `docs/PS.md` section 5

**Outside:**
- Beck and Gong 2013, wheel-spinning: https://link.springer.com/chapter/10.1007/978-3-642-39112-5_44
- Yudelson, Koedinger and Gordon 2013, individual learning rates: https://link.springer.com/chapter/10.1007/978-3-642-39112-5_18
- Wise and Kong 2005, rapid guessing: https://eric.ed.gov/?id=ED490202
- Settles and Meeder 2016, half-life regression: https://research.duolingo.com/papers/settles.acl16.pdf
- Pelánek and Řihák 2018, mastery criteria: https://www.fi.muni.cz/~xpelanek/publications/mastery-modeling.pdf
- Wilson et al. 2019, the 85% rule: https://www.nature.com/articles/s41467-019-12552-4
- ALEKS, EDM 2024: https://educationaldatamining.org/EDM2024/proceedings/2024.EDM-industry.61/index.html
- MATHia gaming detectors, EDM 2022: https://educationaldatamining.org/EDM2022/proceedings/2022.EDM-short-papers.38/index.html
- Math Academy: https://www.justinmath.com/individualized-spaced-repetition-in-hierarchical-knowledge-structures
- Squirrel AI: https://arxiv.org/pdf/1901.10268
- Duolingo blog: https://blog.duolingo.com/how-we-learn-how-you-learn
- Pelánek's work on Elo with a shrinking step: not checked in this pass. Link still to be added.

**Not covered yet:** what research says about students drifting away and about nudges (for example in online courses). One search is needed before T9 is final.
