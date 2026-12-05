# Profiles facts (from orch-profiles, 5 Dec; source branch origin/wbs/7.1-endterm-profiles)
- All 154 synthetic. 144 base from seeded scripts in evals/students (generate.py, cohort150.py, edge.py), "truth first": hidden mastery/aptitude per skill -> visible grades, CGPA, claims, diagnostics.
- Survey and interviews shaped quotas and patterns only; nothing copied.
- Mix: S 63 (60 generated + 3 PS examples), N 8 hand-defined personas, C 40 cohort-generated, T 21 twin pairs (one lever differs), E 12 edge (T185), + C145-C154 edge adds.
- Validator data/tools/validate_profiles.py: ids, synthetic flag, ranges, every course code in KB (271), anonymity regex. 154 -> 0 errors, 332 warnings (ungraded courses by design).
- Goals (144): sde 39, ai_engineer 17, higher_studies 16, civil_services 13, startup 12, designer 11, finance_consulting 10, quant 10, product_role 8, undecided 3, data_analytics 2, robotics_hardware 1, medical_pg 1, none 1.
- Edge tags (data/profile_edge_tags.csv): 24 interest-vs-evidence, 18 near-cutoff, 8 backlog, 10 goal-change.
- DRIFT: out-of-programme count is 54 here vs 52 in the earlier note. TODO confirm before quoting. Pattern counts are from the README, not re-verified.
