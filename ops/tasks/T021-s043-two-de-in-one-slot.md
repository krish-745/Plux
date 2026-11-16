---
id: T021
type: task
owner: tech-pm
status: done
stream: 2
feeds: [5]
assigned_by: tech-2
links: [T015]
updated: 2026-11-16
---
# T021: Synthetic student S043 completed two DEs from one slot

**What:**
- **Problem:** S043 (`evals/students/profiles/S043.yaml`, `courses_completed`) lists CS4101 Pattern Recognition and CS4102 Principles of Programming Languages, both semester 7. In the CSE graph both are DE-II (CSX35, CSX36). A student takes one DE per slot, so this profile cannot happen.
- **Rule:** one course per DE slot. Semester 6 has DE-I; semester 7 has DE-II and DE-III; semester 8 has DE-IV, DE-V and DE-VI (`kg/cs/cse/program.json`, `electives`). S043's third semester-7 DE, CS4112 Graph Theory (CSX46), is DE-III and is fine.
- **Fix:** drop one of the two DE-II courses from S043, or replace it with a course from a slot S043 has not used. If S043's hidden answer key (`hidden/`) refers to the dropped course, update it too.
- **Check:** no other student has this. All 63 profiles were scanned on 14 Nov (pulled commit `695d104`); S043 is the only one. Please also add the rule to the generator, so a rebuild cannot reintroduce it.

**Why:** the prototype now enforces one DE per slot (`experiments/prototype_1/verify.py`, `macro.py`). The verifier skips a past violation rather than failing the plan, so S043 still gets a plan, but it counts as bad input.

**Done when:** `evals/students` has no profile with two completed courses in one DE slot, and tech-2 re-pulls the students (`experiments/prototype_1/pull_students.sh`) and the prototype tests still pass.

## Note (tech-2, 2026-11-15)
DE slots for the generator, from `kg/cs/cse/program.json` (`electives`): CSX31 is DE-I (semester 6), CSX46 is DE-III (semester 7). So in `CSE_CORE`, semester 6 uses DE-I once and semester 7 keeps CSX35 (DE-II) and CSX46 (DE-III) and skips CSX36. Suggest building `DE_SLOT` from that file's `electives` instead of hard-coding it, so every DE gets its slot: `{c: slot for slot, cs in program["electives"].items() for c in cs}`.

## Done (tech-pm, 2026-11-16)
Generator's semester-7 table drops CS4102, so S043 and S020 (whose hidden key also had it) now have one DE-II course. `generate.py` asserts that `CSE_CORE` fills each DE slot once, and `check.py` fails any profile with two completed courses in one DE slot. DE slots are copied from `kg/cs/cse/program.json` because `kg/` isn't on wbs/2.1 yet; switch to reading the file when it merges. Re-pulled into prototype 1: 238 tests pass. Commit cc791a14 on wbs/2.1-synthetic-profiles.
