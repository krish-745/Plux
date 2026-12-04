Accepted by the human on 2026-12-02. Rows marked unsure stay unsure; the runner never counts them as failures.

# Mastery engine prototype 2 gold set notes

This folder holds 25 draft answer sequences for checking prototype 2 against what a careful teacher expects. Sixteen rows have a clear status across all four rule docs. Nine rows are marked unsure because the docs disagree or leave a gap (`S06`, `S07`, `S08`, `S11`, `S17`, `S19`, `S21`, `S23`, `S25`). Every row stays draft until accepted.

## Coverage and extra fields

The 25 rows cover lucky guesses and easy MCQs (`S01`, `S02`), steady passes on unseen items (`S03` to `S06`), borderline counts and mixed runs (`S07` to `S09`), repeating the same question (`S10`, `S11`), retries (`S12` to `S14`), mock-test totals (`S15` to `S17`), long gaps and review timing (`S18` to `S21`), due review outcomes (`S22` to `S24`), and hinted passes (`S25`). Expected outcomes span all four statuses: 1 `new`, 14 `practising`, 8 `proven`, and 2 `due`.

Every answer keeps the five required fields (`difficulty`, `format`, `correct`, `first_try`, `day`). Four optional fields make the special cases machine-readable:

- `question_id` on single-question answers distinguishes repeated items from unseen items (`S10`, `S11`).
- `read_day` on each row sets the day status is read. On gap rows (`S18`, `S20`, `S21`) it is later than the last answer day; on all other rows it matches the last answer day.
- `aggregate`, `score`, and `paper_weight` mark mock-test total entries (`S15`, `S16`, `S17`).
- `hints` records hint count on the hinted-passes row (`S25`).

## Skill reference difficulty per row

Every row's expected status depends on its skill's `b_ref`, the median of `kg_questions.difficulty` over the skill's `tests` edges in Postgres mapped with `b = (difficulty - 5.5) / 1.5`. The values below come from querying Postgres on `funda-p13-db-1`.

| row | skill | questions | b_ref |
| --- | --- | --- | --- |
| `S01` | `binary_search` | 10 | -1.33 |
| `S02` | `bfs` | 23 | -1.67 |
| `S03` | `dijkstra` | 39 | -1.67 |
| `S04` | `binary_search` | 10 | -1.33 |
| `S05` | `avl_rotations` | 28 | -0.33 |
| `S06` | `backpropagation` | 4 | -0.67 |
| `S07` | `bcnf` | 4 | 1.67 |
| `S08` | `bellman_ford` | 18 | -1.67 |
| `S09` | `bankers_algorithm` | 1 | 2.33 |
| `S10` | `normal_forms_1nf_3nf` | 4 | 1.33 |
| `S11` | `deadlock_conditions` | 2 | -1.00 |
| `S12` | `bst_search_insert` | 16 | -1.00 |
| `S13` | `computational_graphs` | 1 | 1.00 |
| `S14` | `multivariable_chain_rule` | 6 | -1.67 |
| `S15` | `graph_terminology` | 29 | -1.67 |
| `S16` | `adjacency_list` | 7 | -1.67 |
| `S17` | `binary_heap` | 14 | -1.00 |
| `S18` | `functional_dependencies` | 8 | 0.67 |
| `S19` | `avl_rotations` | 28 | -0.33 |
| `S20` | `bfs` | 23 | -1.67 |
| `S21` | `mlp_architecture` | 5 | -1.67 |
| `S22` | `dijkstra` | 39 | -1.67 |
| `S23` | `bcnf` | 4 | 1.67 |
| `S24` | `avl_rotations` | 28 | -0.33 |
| `S25` | `partial_derivatives` | 10 | -1.00 |

Looking up `b_ref` uncovered one more hidden issue in the draft: `S23` uses `bcnf` (`b_ref = 1.67`), so its six passes on difficulties 6 to 8 never reach `proven` before day 30 (cautious mastery stays around 0.44). It currently lands on `practising` without testing a failed due review. Left untouched pending your call.

The scenario runner forwards aggregate-row `difficulty` into `AggregateEvent`; this matters for `S17`, whose paper total is calibrated at its supplied difficulty rather than the skill reference.

## Doubts and rule conflicts

### One failed due review versus two (`S23`)
Prototype 2 and the learning math doc drop a skill back to `practising` and clear passed items after one failed due review. `CARD-11` says two failed reviews return a card to `practising`. `S23` uses `practising` to match prototype 2 and the learning math doc, and is marked unsure. `S24` has two failed reviews and stays `practising` under every doc.

### Hinted passes (`S25`)
`CARD-03`, `CARD-04`, and `CARD-09` classify a pass after a hint as medium evidence and require two strong unhinted passes for proof. Prototype 2 multiplies weight by `0.7^hints` and still adds hinted passes to `passed_items`, so ten hinted hard passes reach `proven` in prototype 2. `S25` sets `expected_status` to `practising` and is marked unsure.

### Repeating one question to inflate ability (`S11`)
Prototype 2 deduplicates `passed_items`, so passing `q1` five times and `q2` once gives two distinct items. Its ability update still counts all five first-try repeats of `q1`, pushing cautious mastery past 0.80 and marking the skill `proven`. A careful teacher counts `q1` once, leaving only two distinct passes from a cold start, and the item selector blocks items seen within 14 days. `S11` sets `expected_status` to `practising` and is marked unsure.

### Cold-start proof bar (`S07`, `S08`)
`CARD-09` states the default bar as two strong passes on different items, and `CARD-12` says three rising-difficulty questions on first contact can prove a card in one sitting. From a cold start with no prior, prototype 2's cautious bound (`>= 0.80` at `z = 0.674`) reaches about 0.50 on `S07` (`bcnf`, `b_ref = 1.67`) and 0.75 on `S08` (`bellman_ford`, `b_ref = -1.67`), and D019's fast-K Elo rule needs about 9 checks. Both rows keep `practising` and are marked unsure until we know whether `CARD-12` gets a test-out shortcut.

### Open-answer weight (`S06`)
Prototype 2 gives `open` answers a guessing floor of 0.02 and full weight 1.0, so six unseen open passes reach `proven`. The learning math doc gives rubric-graded open answers (`M5` to `M8`) weight 0.3 and says they never prove alone until the grader agrees with humans at kappa 0.6 on 50 labels. `S06` keeps `proven` and is marked unsure.

### Fixed ladder versus FSRS-6 review timing (`S21`)
The learning math doc and D017 lock review scheduling to the fixed ladder starting at 1 day, so a skill proven on day 0 is `due` on day 1. Prototype 2 schedules reviews with FSRS-6 stock weights, where an initial Good card has a 2-day interval and stays `proven` on day 1. `S21` keeps `proven` and is marked unsure.

### Mock-test total paired with two real passes (`S17`)
All docs agree a mock-test total never proves alone (`S15`, `S16`). In prototype 2, a heavy mock-test total raises ability and shrinks variance so that two unseen real passes the next day immediately cross 0.80 and prove the skill. The product and learning math docs do not state whether a mock-test total may supply most of the belief weight when paired with two real passes. `S17` keeps `proven` and is marked unsure.

### Wrong answer on a proven skill before it is due (`S19`)
Prototype 2 keeps a proven skill `proven` until a due review fails, so missing an unseen medium question before `due_at` leaves status unchanged. Neither `CARD-11` nor the learning math doc says whether a non-review miss on a proven skill should leave status alone or drop it. `S19` keeps `proven` and is marked unsure.

## What was not checked

- We did not run the engine tab's runner directly from this shell because this Python environment is missing `pydantic`. We queried Postgres (`funda-p13-db-1`) for every skill's canonical id, question count, and exact `b_ref`, and checked all 25 rows in Python with prototype 2's formulas (`belief.py`, `memory.py`, `mastery.py`, `evidence.py`, and `engine.py` on `origin/wbs/5.1-research`).
- `S18` was raised to difficulties 8 to 10 on `functional_dependencies` (`b_ref = 0.67`), giving cautious mastery 0.861 by day 2, due on day 14, and `due` on day 47. We have not re-run the engine tab's runner after this edit.
- On `S17`, the engine tab's runner omits `difficulty` when constructing `AggregateEvent`, so it evaluates the mock total at `b_ref` (-1.00, cautious mastery 0.780) and ignores difficulty 8 (which gives 0.885).
- We did not check D019's fast-K Elo values numerically on every row, because D019's `e12_proof.py` harness lives on another branch and this gold set targets prototype 2.

## Sources read

- `evals/engine_p2/scenarios.jsonl`
- `docs/prd_v2/04e-engine-and-learning-math.md` (§1, §2, §4, §5, §7, §8, §9)
- `docs/product/systems.md` (`CARD-03`, `CARD-04`, `CARD-09`, `CARD-10`, `CARD-11`, `CARD-12`)
- `origin/main:ops/decisions/D019-proof-rule-until-the-bank-grows.md`
- `origin/main:ops/decisions/D017-engine-picks-t020.md`
- `origin/wbs/5.1-research:experiments/prototype_2/ARCHITECTURE.md` (§5, §6, §9, §18, §19)
