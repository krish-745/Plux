# Handoff to tech1: internships + placements seed (from tech-pm, 6 Dec 2026)
Decision D11 (based on origin/v2-final): static seed in seed/dated/, no DB migration. Postgres/alembic untouched; link by goal_ids only.
Files (all in this folder): internships_india.jsonl (52), placements_india.jsonl (98), hiring_calendar.csv (34, internship), hiring_calendar_placement.csv (32), yearly_calendar.csv (36 named internship programmes), recent30.jsonl (8), sources.csv, decisions.md (D1-D11), proposal.md, overview.html.
To do: (1) map goals goal_software_engineer/ai_engineer/quant/founder/designer/gate_cs to the seed's goal_ids; (2) set valid_from=as_of, valid_to=as_of+refresh_days so loader accepts rows (D4); (3) add fields company, city, stipend_or_ctc_text, apply_url, target_year (3=internship, 4=placement); (4) skill-id lookup (D5); (5) dedupe company+role+city (D8); (6) loader tests.
Caveats: rows come from public ATS APIs and the internal postings CSV; programme months and licence verdicts NOT verified against sources; 13 internship rows match no goal; 5 'Remote' rows ambiguous (D3); designer placements thin (2).
No institute/member names inside; product name Plux.

**Added by tech-pm (anonymity):** `sources.csv`, the GATE rows of the calendars and a few lines of the seed files name specific IIT sites (a GATE portal and some institute pages). Strip or neutralise every named institute before any of this goes into a shipped seed folder: the guidelines penalise revealing an IIT name. Run `scripts/anonymity-check.sh` with the private-term list on the result.
