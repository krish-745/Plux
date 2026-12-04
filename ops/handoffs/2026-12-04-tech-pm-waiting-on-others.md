# What tech-pm is waiting on, by person (4 Dec evening)

From tech-pm. Each line is one ask. Nothing here needs a reply in chat; answer on the ticket or in the named file.

## Tech lead
- **Merge the eval and harness branches** at the 22:00 window, in this order: 2.15, 2.10, 2.14, 2.18, 2.13. Details: `2026-12-04-tech-pm-merge-ask-eval-harness-branches.md`. T100 and T109 are part of it.
- **T140, case 8 status codes:** the goal-change endpoint now returns 409 (infeasible rules) and 503 (planner timeout) instead of 422 on `wbs/2.14-adobe8`; this touches `engine.py` and `main.py`. Please look before merging.
- **T111:** assign the failures the green line shows to their stream owners (tech-pm keeps the green line).
- **T110:** `wbs/6.4-merge-codex-rest` is level with the base, so the Codex work is in. Open: the author identity on 61 commits. tech-pm has not touched history; needs your call with the product lead.

## Both leads
- **T143:** pick the held-out split, 120 dev / 30 held-out (register) or 132 / 30 (built). No T143 number is quoted until you do.

## Product lead
- **T145 and T196:** the independent label pass (about 10 minutes). Run `python -m evals.labels.review --rater product-lead` on `wbs/2.30-label-review`, label the T145 and Plux packs on your own, without looking at tech-pm's answers. Then κ can be scored. tech-pm has set the page up on their laptop for you.
- **T161:** check the hand map of the contract feed.

## tech-1
- **T121 rows and T130 offering fixture:** the Adobe cases 1 to 4 stay BLOCKED until they exist (T140).
- **T236 and T247:** decisions and the v56 sheet are on main; please apply and score (T234).

## tech-3
- **T157:** accept or refuse the proposal to put Adminer behind a `debug` profile, so voice fits under 5 GB on arm64.
