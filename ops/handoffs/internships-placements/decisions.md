# Decisions (internships)
| id | question | options | chosen | date |
|---|---|---|---|---|
| D1 | Which goals to cover | Top 9 by profiles / KG 6 only / Tech goals only | KG 6 only: goal_software_engineer, goal_ai_engineer, goal_quant, goal_founder, goal_designer, goal_gate_cs | 2026-12-06 |
| D2 | Helpers' network calls (GitHub licence GET, fetch_ats.py on public job boards) | Approve (1) read (2) first / approve both / refuse both | Approve both (script unread) | 2026-12-06 |
| D3 | Ambiguous "Remote" India rows (EQT x4 look US, Realm unclear) | pending | pending | |
| D2b | fetch_all_ats.py (same class as D2, read: GET only to public ATS APIs, writes raw_ats.json in scratchpad) | - | approved under D2 | 2026-12-06 |
| D4 | Rows without dates: loader rejects published rows without both dates. Options | (a) new internships.jsonl + loader branch for undated "rolling" rows, status=rolling / (b) put in opportunities.jsonl with valid_to = as_of+refresh_days (recommended: no loader change) / (c) new DB table | pending (front-end dev + tech lead) | |
| D5 | Skill-id mapping gap (76 unmapped skills) | lookup table skills_alias.csv (recommended) / LLM mapping at build time / ignore | pending | |
| D6 | Student notification | change-card on Today "Applications for <goal> open in <month>" accept/decline (recommended) / banner only / push | pending | |
| D7 | Freshness display | show "as of <date>" + hide after refresh_days (recommended) / show always | pending | |
| D8 | Dedupe key | company+role+city (recommended) / apply_url | pending | |
| D9 | 'One month most recent per 6th goal' read as: last-30-day openings for each of the 6 goals; 'yearly calendar of big companies' = named programmes by month | - | assumed, user to correct | 2026-12-06 |
| D10 | Scope: internships AND placements; 3rd-year portal = internships, 4th-year portal = placements (+PPO) | - | per user | 2026-12-06 |
| D11 | Where do internships/placements live (decided from origin/v2-final) | Postgres tables + alembic 0004 / static seed in seed/dated (recommended, matches v2-final) | seed/dated/*.jsonl, read by seed/dated/loader.py -> prototype/api/todo_seed.py -> to-dos route. No migration. Postgres 16+pgvector (alembic 0001-0003: goal, student, plan...) stays untouched; link by goal_ids only | 2026-12-06 |
