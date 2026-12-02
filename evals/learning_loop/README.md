# PRD v2 learner loop

This development eval runs the PostgreSQL-backed planner on named synthetic profiles. The replay takes learner state through a real proof attempt, goal switch, a 21-day study gap, and a 25% cut in available study time. It records the actual plan versions, evidence counts, eligible quiz pools, holds, and plan verifier results at each step. The two journeys use the same fixed inputs across candidate runs.

Use a disposable PostgreSQL instance and the same prototype dependencies and local graph support files as the metamorphic eval. Set `P1_TEST_DB_ADMIN` to its admin DSN and `P1_TEST_DB` to a dedicated name starting with `funda_test_`.

```sh
python -m evals.learning_loop.run --coverage --out /tmp/funda-learning-loop.json
pytest -q evals/tests/test_learning_loop.py
```

## Shipped-bank baseline

- S026 (CSE, AI to Software) had 20 eligible questions for graph terminology. The replay stopped after seven answers because its next block offered none of them.
- C001 (Mechanical, Software to AI) had zero eligible questions for area moment of inertia. The replay stopped before submitting an answer.
- Both goal switches and reduced-hour replans produced valid plans within budget. The 21-day clock advance exposed two stale held-prerequisite entries in S026's saved plan. The first genuine replan refreshed them. Time passing wrote no mastery evidence.
- Neither baseline journey reached its target proof. Skipping their failures would overstate proof or review coverage. The perfect-answer development replay measures reachability, and the PRD's proofs surviving review per active student-week requires learner evidence.

## All loaded skills

The combined planner graph contains 3,856 skills across CSE, AI and Data Science, Mechanical, and Economics. An eligible quiz is a quiz resource with a figure-free, trusted, gradable key. This inventory precedes learner-specific filtering for exposure, time, and scheduling.

| Scope | Skills | Zero mapped quiz | Mapped, zero eligible | Fewer than 3 eligible |
| --- | ---: | ---: | ---: | ---: |
| All loaded skills | 3,856 | 2,568 | 608 | 3,339 |
| AI and Data Science | 1,512 | 734 | 231 | 1,081 |
| CSE | 1,583 | 813 | 221 | 1,145 |
| Economics | 1,503 | 965 | 253 | 1,293 |
| Mechanical | 1,431 | 877 | 278 | 1,221 |

Programme rows overlap on shared skills. Of the 4,563 eligible skill-question pairs, 2,388 use generated questions. Reaching a three-quiz pool for every loaded skill would require filling 9,802 missing skill-question pairs. A pair is a mapping, and one question may cover more than one skill. The three-item cutoff measures inventory depth.

The diagnostic queue covers every loaded skill below this cutoff, including shared skills. The proposed sort combines direct downstream exposure and the strongest downstream goal weight, then prefers smaller pools when priorities tie. It is a planning heuristic for selecting generation experiments. The bank release pipeline and its admission gates determine what ships.
