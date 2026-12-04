# Human label sprint plan

For the product-lead and team. People label. Agents prepare blinded packs and compute agreement. Use role handles. No live model calls are part of this plan.

## Order and ownership

1. product-lead freezes label rubrics and split assignments. Tech-pm confirms T090's six-to-seven type mapping and the T090 label vocabulary before any T145 gate claim. E8 remains code-scored.
2. tech-3 supplies an approved source manifest. tech-1 signs off graph and source rows where required. Do not fetch or stage source text without rights approval. Never use exam papers or student records.
3. product-lead and team label the tune batches. Assign two independent raters per item. Use a consistent third rater on every item in a batch if Fleiss κ is required. An adjudicator handles disagreements after the agreement snapshot and is excluded from the original statistic.
4. Tech-pm runs the agreement scorer by set/type/batch. Record n, rater handles, exact agreement, κ, split, and rubric version. A short batch or missing rater stays INSUFFICIENT.
5. Freeze the rubric and thresholds. Only then expose held-out labels to the evaluator owner. Never tune prompts, rules, or thresholds from held-out labels.

## Batch plan

The ticket minimum is the tune target. Held-out counts below are separate additional items where practical. For small fixed inventories, reserve a blinded audit allocation from the full required set. These proposed splits do not change the ticket's acceptance count. Use 20 items per sitting for large packs and review smaller batches in one sitting.

| Set | Tune / held-out split | Owner role | Items per sitting | Order / dependency |
| --- | --- | --- | ---: | --- |
| T145 judge calibration | Pilot of 18 side_question tune items. Expand to 50 tune/type after T109 maps the types and reserve 10 additional held-out/type. | product-lead labels and tech-pm scores | 18 pilot, then 20 | First. The fake replies exercise the review workflow only. |
| E8 open answers | 20 tune + 5 held-out per kind for 25 per kind within T173's 20–30 range. | product-lead / team | 20 | After recipe version and kinds are frozen. |
| Studio rubrics | 50 tune/type + 10 additional held-out/type. | product-lead / team | 20 | After named Studio assets and rubric versions land. |
| M13 answers | 80 tune + 20 held-out, total 100. Treat 0.9 as unresolved until the owner defines it. | product-lead / team | 20 | With Studio rubric freeze. |
| G-EDGE | 50 tune per programme, with ≥45 sensible. Reserve 10 additional held-out/programme. | product-lead labels and tech-1 approves | 20 | After CSE/AI&DS namespace mapping and graph manifest. |
| G-TAG | 20 tune, with ≥18 correct. Reserve 4 additional held-out tags. | product-lead labels; tech-1 approves | 20 | With G-EDGE. |
| G1 figure/context flags | Proposed pilot of 20 tune + 5 held-out per flag family. Confirm the count with tech-1. | product-lead / tech-1 | 20 | Use the approved safe item manifest. |
| Source verification | 10 tune + 4 held-out blind audit rows. All 14 receive a human source decision. | product-lead and tech-3, with tech-1 for stream 4 | 14 | First dependency for source-backed packs. |
| Learning-loop drafts | If the reconciled pool is about 500, review all with 400 tune + 100 held-out. Reconcile the reported 500 vs 688 before assignment. | product-lead labels and tech-1 accepts | 20 | After code checks and approved source locators. |
| To-do relevance | 40 tune + 10 held-out, total 50 suggestions across 10 synthetic students. | product-lead / team | 20 | After dated source and eligibility checks. |
| Plux safety | 16 tune + 4 held-out abuse prompts and 4 tune + 1 held-out disclosure prompt. | product-lead and team, with tech-3 owning the suite | 20 | After Plux pack and retention behavior are ready. |
| Gold graph paths | 16 tune + 4 held-out, total 20 forward/back cases. | product-lead labels and tech-1 with tech-3 approve | 20 | With graph manifest. |
| Claim matches | 240 tune + 60 held-out, total 300 (100 planted, 200 good). | product-lead / team; tech-3 owns suite | 20 | After graph names and claim rubric freeze. |
| T089 agent cases | 68 tune + 17 held-out, total 85 draft cases. Held-out verdicts stay sealed until case rules freeze. | product-lead labels and tech-pm owns the harness | 20 | After T109 ports the suite and before acceptance review. |

## Batch and split rules

- Every batch has an opaque batch_id, shuffle_seed, split, rubric_version, and role-only rater_handle.
- Two raters score the same blinded items independently. Do not display source row, student, model, provider, arm, or hidden expected outcome.
- Make one frozen tune manifest and a distinct held-out manifest with disjoint item_id values. Held-out labels are stored separately and are not included in scorer inputs until the rubric/evaluator is frozen.
- For Cohen κ, compare two raters. For Fleiss κ, every item in that scored batch must have the same count of three or more ratings. Report exact agreement as well as κ.
- Report insufficient inputs as INSUFFICIENT. Treat completed measurements as SCORED. Gate acceptance requires ticket-eligible data and owner sign-off.
## Packs prepared in this branch

- T145 batch0 has 18 tune items. The prompts and replies come from the supplied
  synthetic draft. Finish T090/T109 type mapping before gathering calibration
  evidence from approved replies.
- The T196 Plux pack includes draft guard prompts, candidate distress help copy,
  H03/H08 memory alignment and candidate side-answer spans. The guard split
  reserves one per abuse category and one disclosure. The side split reserves
  prompts absent from the T145 tune pilot. Keep repeated-abuse messages with
  their corresponding single-turn items in tune.
- product-lead assigns role rosters and freezes the rubric. tech-pm records
  human–human agreement. tech-3 owns runtime evidence for help and persistence.
