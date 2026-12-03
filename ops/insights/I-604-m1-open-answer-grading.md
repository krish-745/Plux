---
id: I-604
type: insight
owner: tech-lead
stream: 6
feeds: [2, 6]
links: [T010, D009, E8]
updated: 2026-12-02
status: done, decided 2 Dec by the tech lead: code only (E8 stands); see "Decision" at the end
---
# I-604: M1, open-answer grading. The code recipe is perfectly stable but marks correct answers in other words as near zero. Model ticks plus a code score is the best trade

**Question.** How should open answers (mock interviews, vivas, answer writing) be graded, so that the same answer
always gets the same grade and the grade is right (D009 EXP M1)?

**Strategies.**
- `code`: `open_marks.mark` with each question's recipe. This is E8, as built. There was no embedding in this run, so
  no closeness cap applied; the keyword-stuffing cap did.
- `one_call`: the model grades 0 to 10 against the model answers, 9 separate calls per answer.
- `vote3`: the median of 3 `one_call` grades (3 separate triples).
- `rubric`: the model ticks each required point and each wrong idea (yes or no), then code turns the ticks into the
  score with open_marks' own weights and penalty. 5 calls per answer.

**Setup.**
- Runner `evals/t010/m1_grading.py`.
- 3 questions (recursion, hash tables, deadlock), 6 answers each, written to probe known failures: strong, the same
  ideas in other words, partial, a wrong idea, keyword stuffing and off-topic.
- Model `gpt-5.6-terra` at low effort, response cache off.
- 2 Dec. Spend $0.19.

**Results.** Stable means every repeat of an answer got the same grade. In band means the median grade fell in the
band the answer was written for: high ≥ 0.7, mid 0.35 to 0.7, low < 0.35.

| Strategy | Stable (18 answers) | Mean spread (0..1) | In band | Calls per answer |
| --- | --- | --- | --- | --- |
| code (E8) | **1.00** | 0.00 | 0.50 | 0 |
| one_call | 0.61 | 0.05 | **0.89** | 1 |
| vote3 | 0.72 | 0.03 | **0.89** | 3 |
| rubric | 0.94 | 0.01 | 0.83 | 1 |

**Where each goes wrong.**
- **code:**
  - Correct answers in other words scored 0.00 to 0.25, against "high" expected. The recipe only knows its listed
    phrasings.
  - Keyword stuffing scored 0.40, which falls in the mid band: `CLOSENESS_CAP` (0.4) sits above the low band.
  - Partial answers scored 0.19 to 0.25.
- **one_call and vote3:**
  - Keyword stuffing got 0.5 on one question.
  - The wrong idea on another got 0.3.
  - Grades wobble by one point between runs.
- **rubric:** its only misses are the 3 partial answers (0.19 to 0.25 against "mid"), which is arguably right for a
  one-line answer. It handled the reworded answers and the stuffing.

**Cost.** One `explain`-sized call per answer, about $0.002, against zero for `code`. `vote3` costs three times that.

**3 worst cases.**
1. code: deadlock, the same ideas in other words ("two programs each grab something the other needs… request the
   devices in one agreed sequence") scored 0.00.
2. code: hash tables, a keyword list scored 0.40, which counts as mid.
3. one_call: deadlock, a keyword list got 5 out of 10.

**Recommendation (confidence: medium; needs hand grades to confirm).**
- **Change E8 to `rubric`.** The model only says which points the answer states, and code computes the score with the
  fixed weights. Cache the ticks by recipe version and answer hash, so the same answer always gets the same grade
  (stability then holds by construction, not by luck).
- This keeps E8's spirit (code sets the score, and the model never picks a number). It fixes the recipe's biggest
  flaw: a student who explains well in their own words fails.
- Fix either way: put `CLOSENESS_CAP` below the low band (for example 0.3), so stuffing can't reach mid.
- Still open: agreement with hand grades. T010 asks for it, and 04i §6 plans 20 to 30 team-marked answers per kind.
  Until those exist, "right" here means the band the answer was written for.

**What changes in D009.** This needs the tech lead's call, because it changes E8. Until then, EXP M1 is recorded as
"code recipe stable but fails reworded answers; rubric ticks + code score proposed" (DECISIONS §6, 2 Dec).

**Decision (tech lead, 2 Dec).** Code only: E8 stands, and no model takes part in grading. The rubric option was
weighed and not taken. What follows for the recipe, since it now carries grading alone:
- more accepted phrasings for each required point, so a student who explains in their own words isn't marked near
  zero;
- the stuffing cap below the low band (for example 0.3);
- agreement with 20 to 30 team-marked answers per kind, as 04i §6 plans, before the weights are frozen.
