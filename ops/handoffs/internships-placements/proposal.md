# Internships in Plux: proposal (6 Dec 2026)
**In plain words:** we have 52 India-only internship rows for 6 goals (founder 17, software 13, AI 12, higher studies 8, designer 7, quant 6), each with a source link and an "as of" date, plus a thin 34-row hiring calendar (mostly flagged inferred). They ship as a static seed. Plux shows a student a card on Today when a row matches their goal and the calendar month says applications are open. The student accepts (becomes a to-do) or declines. Quant, designer and gate_cs are thin; refresh before relying on them. LinkedIn, Glassdoor and Naukri were not used (terms).

## Where it fits
- Seed: `seed/dated/` next to `opportunities.jsonl`. Reuse `goal_ids`, `source_url`, `last_checked`, `refresh_days`, `eligibility`, `verified_by`.
- Loader gap: published rows need both `valid_from`/`valid_to`. Postings have no dates. Proposed: set `valid_to` = as_of + refresh_days (D4); no loader change.
- Fields to add: company, role, city, mode, stipend_text, skills, apply_url.
- Eligibility: match year/branch/CGPA from the student profile; postings with no stated rule show "check the posting".
- Skills: map posting skills to KG skill ids with a lookup file (D5).
- Calendar: `hiring_calendar.csv` (company, month, goal, type, source, licence, inferred). A rule reads it: "goal X, month M → card".

## Flow (Today to-dos route, Notebook/Plan)
seed -> loader -> goal + eligibility + month match -> Today change-card -> accepted card becomes a plan item with apply link.
Needs: one API route `GET /opportunities?goal=&as_of=`, a card in Today, and an "as of" label.

## Tests
Loader accepts rows; expired rows drop; dedupe works; unknown skills don't crash; no row without source_url/as_of; egress test: no outbound calls.

## Open decisions
D3-D8 in decisions.md.
