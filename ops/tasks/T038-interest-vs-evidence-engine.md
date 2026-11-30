---
id: T038
type: task
owner: tech-2
status: open
stream: 5
feeds: [1, 6]
assigned_by: product-lead
links: [R-340, R-341, R-342, R-343, IVE-01]
updated: 2026-11-29
---
# T038: Interest vs evidence in the engine

**Why:** the PS asks how interest versus grades is weighed. The product lead approved a rule set (`02` §2.4b, IVE-01 to IVE-06): two signals, four cases, a probe sprint, and overrides with their cost. There is no weighted score.

**Do:**
1. Infer the interest phase from goal age and behaviour.
2. Assign one of the four cases, with thresholds swept on the cohort.
3. Choose the probe-sprint skills as the highest prerequisite weight per hour, 3 to 5 skills.
4. Set the outcome bands before the sprint: pass, staged goal or alternative.
5. Capture predictions before each check.
6. Log the cost of an override (hours, what it pushes out) for the change card.

The model only words the result; Plux's copy goes through `copy-voice`.

**Done when:** T037's IVE twins pass 3 of 3 runs, and JDG-16 passes live.
