# Prototype 1.1: admin console done (tech-pm, 17 Nov)

## What changed (on `wbs/2.5-prototype-1-1`)
- The admin console has eleven pages in four groups: Look (Overview, Students and each student's page, Onboarding), Try (Time machine, Plan reacts, Situations), Measure (Checks, Cost and speed, Coverage), Change (Edit data, System).
- The student page has Journey, Onboarding (every option shown and the one picked), Behaviour, and Edit (profile, scores, the real clock).
- Edit data looks up a course or question and changes it. The students it touches are re-planned, and every edit is logged, Adminer ones included.
- Situations runs 8 of 10 presets; 2 need the behaviour simulator.
- Change cards show no engine terms now (`prototype/api/explain.py` `humanize`). **This is student-facing, so it needs the product lead's yes and a /humanizer pass.**
- Route timing names included routers (template from OpenAPI). Answer-submit p95 is 174 ms (bar ≤ 400).

## Checks
- 233 tests pass, plus `evals --quick` and `--suite cost_latency` (fake).
- Live: cost_latency `--live` PASS (5 real calls, $0.00064); injection `--live` 0 leaks out of 20; side_questions `--real` PASS (0 failures, $0.0033).

## Half-done / first next time
1. The fresh-clone check: no volume, no key, images under 5 GB, then `python -m evals` in full. It wasn't run because the machine was short of memory.
2. Guilt words ("slack", "weak", "lazy") turned up in 64 of 3,013 texts. Find the source and take it to the product lead.
3. Check the student app in the Next dev overlay for hydration warnings.
4. Delete the leftover worktree `.claude/worktrees/agent-a88f7afff34e9d7e5` by hand (permission denied).

Feeds: product (copy review), eval (cost_latency live numbers).
