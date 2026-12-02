---
id: I-603
type: insight
owner: tech-lead
stream: 6
feeds: [2, 6]
links: [T010, D009, O7]
updated: 2026-12-02
status: done (20 real plan changes from the seed, 3 trigger kinds; the plan-level half of the metric is not tested)
---
# I-603: P3, "why did my plan change?". Keep the template, the model's reason and the claim check as built. The model invented nothing here, so the check is a safety net, not a filter

**Question.** How should the Professor explain a plan change: free model text, a code template plus a model reason,
or that plus the claim check (D009 EXP P3)?

**Strategies.**
- `free`: the model writes 2 to 3 sentences from the change's facts.
- `template`: code writes "Your plan is on vN. The last change happened because …", and the model adds one reason
  sentence.
- `checked`: `template`, then each model sentence goes through the app's claim check (`narrate.check` plus
  `CLAIMS_DONE`), and a failing sentence is dropped. This is what the Professor ships.

**Setup.**
- Runner `evals/t010/p3_why.py`.
- 20 plan changes from 7 seeded students (`views.history`), with the same facts the `why_changed` handler sends.
  There are 3 trigger kinds: `you_changed_it`, `hard_going` and `new_answers`.
- 2 runs each. Call type `explain`, model `gpt-5.6-terra` at low effort, response cache off.
- 2 Dec. Spend $0.05.

**Results.**

| Strategy | Claim check pass | Invented codes, ids or numbers | Sentences dropped | Word overlap, different triggers (lower = more specific) | Same trigger | Run-to-run overlap | Median words |
| --- | --- | --- | --- | --- | --- | --- | --- |
| free | 1.00 | 0 | — | **0.24** | 0.41 | 0.81 | 21 |
| template | 1.00 | 0 | — | 0.42 | 0.91 | 0.90 | 21 |
| **checked (built)** | **1.00** | **0** | **0** | 0.42 | 0.91 | 0.90 | 21 |

**Reading it.**
- The model made no claim the facts don't support, in 40 tries either way. The check had nothing to drop.
- Free text reads more specific to the change: it names the topics that came in ("AI applications, amortized
  analysis"). The template's fixed first sentence makes every explanation look alike: 0.91 overlap between changes of
  the same trigger.
- The template is steadier run to run (0.90 against 0.81).

**Cost.** The same for all three: one `explain` call, about $0.001.

**3 worst cases.**
1. The template's fixed opener ("because you changed something") says nothing. The useful part is only in the
   model's sentence.
2. Free text named the inserted topics but not the plan version, so the student can't match it to the Changes tab.
3. The claim check can't catch a wrong statement that uses only numbers and names from the facts, such as swapping
   "40 to 5" for "5 to 40". Neither strategy did that here, but no check stops it.

**Recommendation (confidence: medium).**
- Keep `checked` as built. The check is free and it is the safety net for a model or prompt change. Today's model
  didn't need it, and the next one may.
- Cheap improvement, not built: give the template a specific opener from the facts ("your weekly hours went from 40
  to 5"), not the generic trigger words. That would take the specificity of free text while keeping the template's
  steadiness.
- Untested: T010's second bar, "same goal, different evidence, visibly different plans", is about the planner, not the
  text. The text-level answer here: explanations of different triggers share 42% of their words with the template,
  24% when free.

**What changes in D009.** EXP P3 is settled as template + model reason + claim check, as built (DECISIONS §6, 2 Dec).
The claim check's word list (O7) stays open with tech-3.
