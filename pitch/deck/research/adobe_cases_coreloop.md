# Adobe's 8 cases on the new core loop (10 Dec run)

Demo code with default engine settings, AI model off, fresh database before each case. Three synthetic students:
N01 (Mechanical, software), C011 (Economics, quant), S037 (CS, founder). These replace the earlier contract numbers.

| Case | N01 | C011 | S037 |
|---|---|---|---|
| 1 Weekly hours 8→4 / 5→2 / 8→4 | 390→240 min, 62→38 items | 295→120 min, 56→22 | 480→240 min, 93→45 |
| 2 Open electives set to 0 | refused, 3 required | refused, 1 required | refused, 3 required |
| 3 CGPA across 7.5 | 7.4→7.6, courses unchanged | 7.91→7.3, standing updated | 6.94→7.6, standing only |
| 4 Course moved | MEX39 out, MEX40 in | HSX25 out, HSX26 in | CSX29 out, CSX30 in |
| 5 Wrong answers (core loop questions) | 12 wrong, not proven | 12 wrong, not proven | 12 wrong, not proven |
| 6 Right answers (core loop questions) | proven after 3 | proven after 6 | proven after 1 |
| 7 Goal change | weekly topics swap | sem 7 courses swap | sems 7 and 8 swap |
| 8 Compulsory course rejected | refused | refused | refused |

Totals: 18 edits applied (cases 1, 3-7), 6 refused (cases 2 and 8).

Also in case 2: setting extra-credit headroom to 0 was accepted. In case 8: a headroom of -5 and an offering in
semester 99 were refused too.

Open problem, not on the slides: after wrong answers the weekly plan did not change for N01 and C011, and the server
logged "cannot replace a newer weekly plan". Cause not confirmed.
