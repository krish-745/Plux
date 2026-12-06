# Coded interviews: what changes in the survey and end-term reports (for the product lead)

Data: `ops/insights/interviews-coded-30.json` (30 interviews, coded fields only, no names or quotes).
Status: **verified**. All 30 are real students; tech lead, product lead and tech-pm confirmed it. The interviews were run by tech-pm on the v2 demo (v2-final).

## Numbers from the file (my coding; check the judgement calls: I-11 days, I-05 follow-up, "partial")
- Plan dropped: 14 yes, 7 partial, 6 no, 3 had no plan. So 21 of 30 dropped or cut a plan.
- Timed practice: 18 yes, 1 partial, 11 no.
- Top themes: plan_disruption 21, timed_practice 17, competing_goals 13, active_recall 13, practice_avoidance 9, late_start 8, foundation_gap 7.
- Money spent on materials: see `spent_inr` (most under Rs 1,000; two over Rs 1,000).

## Where it changes things
- Survey summary: the interview side-notes ("9 of 10 dropped something, 10 of 30 changed goal, 0 of 7 took a mock") use the old counts. Goal change is not coded in the new file, so keep the old "10 of 30" only if it still comes from `docs/prd_v2/research/01_users_psychology.md`.
- End-term report: the evidence-to-decision table and the decision table quote the same old interview counts.
- Data quality report: only if it quotes interview counts.

## Prompt to give an agent
"Read `ops/insights/interviews-coded-30.json` and `ops/handoffs/2026-12-06-interviews-coded-for-reports.md`. All 30 records are verified real, so use all 30. In `report-src/survey16-2col.tex` and `report-src/sections-creative/` (end-term report), replace every interview count that conflicts with the new file, keep survey counts out of 92 untouched, and say 'of N interviews' with the real N. Do not add quotes, names or institute details. Rebuild with tectonic, check page count and gaps, run `scripts/anonymity-check.sh`, and add a one-line note on the ticket."
