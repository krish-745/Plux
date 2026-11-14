| arm | runs | wall s / student-week | compose calls / run | plan versions / run | boundaries identical to (a) same-state | boundaries identical to (a) raw | proven | false<0.70 | false<0.80 | goal targets true>=0.70 | MAE after |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a | 15 | 54.35 | 383 | 149 | 105/105 | 105/105 | 33 | 0 | 18 | 160/12180 | 0.087 |
| b | 15 | 23.01 | 138 | 100 | 82/105 | 53/105 | 30 | 0 | 19 | 162/12180 | 0.088 |
| c | 15 | 7.28 | 8 | 8 | 105/105 | 105/105 | 33 | 0 | 18 | 160/12180 | 0.087 |

Per student/seed (a vs b vs c): proven / fp0.8 / goal>=0.7 / MAE / versions / boundaries same-state
- N01 s0: a: 3/2/21/0.077/v161/7of7 | b: 2/1/22/0.086/v101/5of7 | c: 3/2/21/0.077/v9/7of7
- N01 s1: a: 1/1/20/0.09/v146/7of7 | b: 1/1/20/0.09/v107/7of7 | c: 1/1/20/0.09/v8/7of7
- N01 s2: a: 3/1/23/0.077/v140/7of7 | b: 2/2/23/0.067/v104/3of7 | c: 3/1/23/0.077/v9/7of7
- S004 s0: a: 4/3/18/0.098/v177/7of7 | b: 4/4/21/0.096/v118/3of7 | c: 4/3/18/0.098/v8/7of7
- S004 s1: a: 3/1/17/0.072/v167/7of7 | b: 1/0/15/0.075/v111/5of7 | c: 3/1/17/0.072/v9/7of7
- S004 s2: a: 1/1/9/0.086/v149/7of7 | b: 1/1/9/0.084/v103/5of7 | c: 1/1/9/0.086/v7/7of7
- S013 s0: a: 5/2/0/0.056/v130/7of7 | b: 5/2/0/0.056/v86/7of7 | c: 5/2/0/0.056/v8/7of7
- S013 s1: a: 5/4/0/0.075/v119/7of7 | b: 5/4/0/0.075/v80/7of7 | c: 5/4/0/0.075/v7/7of7
- S013 s2: a: 4/1/0/0.06/v152/7of7 | b: 4/1/0/0.059/v88/6of7 | c: 4/1/0/0.06/v9/7of7
- S026 s0: a: 1/0/10/0.078/v83/7of7 | b: 1/0/9/0.086/v51/5of7 | c: 1/0/10/0.078/v9/7of7
- S026 s1: a: 0/0/10/0.054/v63/7of7 | b: 1/1/10/0.045/v40/6of7 | c: 0/0/10/0.054/v8/7of7
- S026 s2: a: 2/2/14/0.085/v84/7of7 | b: 2/2/15/0.07/v52/5of7 | c: 2/2/14/0.085/v9/7of7
- S028 s0: a: 0/0/5/0.129/v252/7of7 | b: 0/0/7/0.155/v169/5of7 | c: 0/0/5/0.129/v9/7of7
- S028 s1: a: 0/0/6/0.13/v210/7of7 | b: 0/0/4/0.135/v149/6of7 | c: 0/0/6/0.13/v8/7of7
- S028 s2: a: 1/0/7/0.144/v201/7of7 | b: 1/0/7/0.144/v142/7of7 | c: 1/0/7/0.144/v8/7of7

Worst arm-b boundaries:
  (8, 'N01', 2, '5', {'week_same': False, 'plan_same': False, 'topics_only_in_ref': 3, 'topics_only_in_arm': 5, 'blocks_changed': 0, 'topics': 14})
  (7, 'S004', 1, '6', {'week_same': False, 'plan_same': False, 'topics_only_in_ref': 2, 'topics_only_in_arm': 5, 'blocks_changed': 0, 'topics': 16})
  (5, 'S028', 0, '6', {'week_same': False, 'plan_same': False, 'topics_only_in_ref': 2, 'topics_only_in_arm': 2, 'blocks_changed': 1, 'topics': 22})
arm c mismatches: []
