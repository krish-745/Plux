---
id: T290
type: task
owner: tech-pm
status: open
stream: 6
approver: tech-lead
links: [T185, T289, R-373]
assigned_by: tech-pm
updated: 2026-12-05
---
# T290: Plux seeds the 169-profile JSON, so judges see the same profiles as the data file

**Why:** The end-term ZIP ships data/student_profiles.json (169 profiles, wbs/7.1-endterm-profiles). On origin/v2-final the app seeds only 132 profiles from the evals/students YAML, and test_seed_profiles.py pins that count. The 12 edge profiles (E001-E012) and the 25 supplementary profiles (C145-C169) never reach the admin page. The PS asks for seed data as plain CSV or JSON, loaded at startup, with an admin view and a reset.

**Do:**
1. Add seed_data/student_profiles.json and load it additively after the YAML (the 132 stay as they are; only missing ids are added). A bad extra profile is logged and listed, never fatal.
2. Update the pinned count in prototype/api/tests/test_seed_profiles.py (132 to 169) and any test that asserts it. **Tech lead: please confirm this count change** (it is your test).
3. Reset restores all 169.

**Done when:** a fresh start lists 169 profiles in admin, reset restores them, the seed tests pass, and a note here names the commit. **Remaining, not done:** browser check of the admin list, an edit re-planning a student, and reset, in the front end.

**Note 2026-12-05 (orch-profiles, for tech-pm):** build on branch wbs/7.4-endterm-profile-seed (cut from v2-final); not merged. Needs the tech lead's yes before it goes onto v2-final.

**Proposal for the tech lead (2026-12-05, orch-profiles):** please approve putting the profile seed on v2-final.
- **What:** one commit, `31fa2daf` on `wbs/7.4-endterm-profile-seed` (merged with v2-final bcd347c7 as `ec6c54e7`). It adds `seed_data/student_profiles.json` (169 profiles), an additive loader (`P1_EXTRA_PROFILES`; narrowed `P1_STUDENTS` stays narrow; a bad extra profile is logged, never fatal) and changes the pinned seed count in `test_seed_profiles.py` from 132 to 169.
- **Why:** the shipped image copies only `evals/students/profiles` and `named`, so without the JSON it seeds about 63 profiles, not 132. The submitted data file has 169.
- **Checked:** in the API image against a throwaway Postgres, the seed count of 169 (with C145 and E001) passes, and the app's own profile mapping reads all 169 with 0 errors. The same test then fails at a later check, C026 `/today` having a "restart" key. That check is outside this change; not yet run on plain v2-final to confirm.
- **Not checked:** browser admin list, an edit re-planning a student, reset.
- **To take it:** `git checkout v2-final && git cherry-pick 31fa2daf` (one file of code in `prototype/api/engine.py` and `config.py`, one test, one data file).
- **Separate blockers I found on v2-final, not part of this change:** `prototype/api/Dockerfile.dockerignore` omits `bank/scripts/flows`, `design_ranges`, `framing_cases`, `seed/dated`, `seed/rules`, so the API image does not build; and the image has no `seed/academic_calendar.csv`.
- **Not done:** nothing is on v2-final or main. main is not an ancestor of v2-final, so a push to main would carry its whole history.
