# E4: struggle detection on real question counts

**Question.** Does D017's wheel-spin rule (≥ 10 attempts, never 3 right in a row) work on the question counts the prototype really produces, per leaf or per card, compared with today's T2? And what does T2 do to the plan today?

**Arms.** Three observers on one answer stream (paired). T2 stays live, so the stream is the prototype's own.
- T2: `triggers.py`, read from the real orchestrator output.
- WS_LEAF: ≥ 10 attempts on the leaf, never 3 right in a row in them. It restarts after a flag.
- WS_CARD: the same rule over all attempts of a card. A card is the week block's `course` (COURSE_PATH and repair blocks, as `micro.py` groups them). A block with no course is its own unit (the leaf).

**Setup.**
- Commits: graph 1d32a5d, harness af107e4, branch 8f5b5c0, plus the `on_answer` hook (default off).
- Students: S028, S026, S013, N01, S004. Seeds 0, 1, 2. 8 weeks. 5730 answers, 589 leaves, 213 cards. No scope cuts.
- Engine and loop settings: V7_floor_decay, skip-p 0.1, forget-h 60.
- Truth, fixed before running: unit true mastery < 0.70 AND not up by ≥ 0.05 over the last 10 attempts on the unit. Fewer attempts use what exists. It is judged from the 5th attempt on. Card mastery is the mean of the leaves the card has attempted.
- A struggle episode is a maximal run of judged answers with truth true.

## Results (15 runs pooled)

| Arm | Fires /100 answers | False alarms /100 calm answers | Episodes | Detected | Mean lead (answers) | Cannot-fire share |
|---|---|---|---|---|---|---|
| T2 (leaf) | 20.84 | 18.29 | 36 | 39% | 0.89 | 89% (31 of 35 struggling leaves) |
| WS_LEAF | 0.87 | 1.45 | 36 | 0% | 1.64 (whole episode) | 89% |
| WS_CARD | 0.30 | 0.35 | 98 | 2% | 6.55 (whole episode) | 27% (10 of 37 struggling cards) |

- Unflagged episodes count their full length as lead.
- T2 detection by seed: 56%, 47%, 17%. The WS arms never exceeded 7%.

**Stream facts**
- Attempts per leaf: median 7 (10th percentile 2, 90th 18). Only 39% of leaves ever reach 10 attempts.
- Attempts per card: median 10. 56% of cards reach 10.
- Only 59 of 3514 judged answers (1.7%) are in true struggle.

**What T2 does to the plan today** (baseline run, 15 runs)

| Measure | Count |
|---|---|
| T2 fires | 1194 |
| T2 fires that created a plan version | 858 |
| Plan versions created by answers (all causes) | 2219 |
| Remediation entries inserted | 444 |
| Remediation path items inserted | 1063 |

Only 19 of the 1194 T2 fires fell inside a true leaf struggle.

## 3 worst cases
1. T2: 18 false alarms per 100 calm answers, and 1194 fires for 36 true episodes. The plan is rebuilt after about one answer in four, from noise.
2. WS_LEAF cannot fire where it matters: 31 of 35 ever-struggling leaves never reach 10 attempts.
3. WS_CARD fires rarely (0.3 per 100). Grouping lifts reach (cannot-fire 27% against 89%), but the rule is almost silent.

**Scorecard.** Not run. This is a detector comparison, and the scorecard has no struggle column.

**Pick (medium-low confidence).** If D017's wheel-spin stays, use it per card, not per leaf. T2 should not drive plan rebuilds by itself. The false-alarm results are firm; the detection rates rest on a small denominator.

> **In plain words:** in the prototype, students rarely stay stuck, because the simulated learner improves a little with every answer. Today's T2 fires on about one answer in five, mostly on students who are fine, and each fire often rebuilds the plan. The "10 tries and never 3 right in a row" rule almost never fires, because most topics get fewer than 10 questions in eight weeks. Grouping topics by course helps it reach more students, but it's still quiet. We can't yet say wheel-spin catches real struggle, only that it doesn't cry wolf.

**Decisions taken.**
- Truth is judged from the 5th attempt.
- Shorter windows use the attempts available.
- Unflagged episodes count their full length as lead.
- A block with no course is its own card.
- Observers hook in through the default-off `on_answer` callback.

**Leads' calls.**
- Is a 1.7% true-struggle rate realistic?
- Is a 10-attempt window right when most topics get fewer than 10 questions?
- Should T2 keep driving remediation at this precision?

**Tasks for other streams.** Harness (stream 2): a simulated learner that stalls, so wheel-spin has real positives to find.

**Not run.**
- Other truth definitions or WS_N below 10 (no tuning on the scored students).
- The plan effect of replacing T2 (observers only).

**Test.** `python -m pytest experiments/t020/test_e4.py -q` gives 4 passed.
