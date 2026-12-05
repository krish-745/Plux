---
id: T289
type: task
owner: tech-pm
status: open
stream: 2
approver: tech-lead
links: [T185, T183, T196]
assigned_by: tech-pm
updated: 2026-12-05
---
# T289: synthetic cohort changes goals far less than the real survey

**Why:** The real survey (92 students, `evals/survey/real_vs_synthetic.py`) has about 53% who changed their goal once or more (49 of 92). The end-term profile export (169, `data/student_profiles.json` on `wbs/7.1-endterm-profiles`) has 23 (14%) with a goal history. The evaluated 144 had 10 (7%). The time-machine and Adapt checks lean on goal changes, so they see too few. The same comparison also shows the synthetic set skews to higher weekly hours and lower CGPA than the survey (see the same script). CSE share (about 42-46%) matches the survey (about 45%), so leave it.

**Do (after the 6 Dec 23:59 deadline, NOT before):**
1. In `evals/students/generate.py` and `cohort150.py`, raise the share with a goal history to the survey's range, as levers, and re-bless the hashes (`coverage.py` fixes 60, 64 and 12 profiles; `invariants/seal.py` and `metamorphic/run.py` read them).
2. Check hours per week and CGPA bands against the survey in the same pass.
3. Decide whether the R001-R031 transcript cohort (ordinance cases, own check, backlog cases) joins the export.
4. Re-run `check.py`, `check_cohort150.py`, `check_edge.py` and `coverage.py`; note the new counts here.

**Done when:** the goal-change share is within a few points of the survey, every evals/students check passes, and a note here lists the new counts and hashes.

**Not now:** it changes frozen profile bytes and hashes that evals already ran on. The end-term export carries 25 supplementary profiles (C145-C169, `source_set` in `data/profile_edge_tags.csv`) as a stopgap; they were not run through these evals.

**Note 2026-12-05 (orch-profiles, for tech-pm):** filed on t5m's yes. Evidence is in `data/student_profiles_dictionary.md` on `wbs/7.1-endterm-profiles`.
