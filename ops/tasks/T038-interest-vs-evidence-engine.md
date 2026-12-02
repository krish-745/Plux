---
id: T038
type: task
owner: tech-2
status: superseded
superseded_by: [T139]
stream: 5
feeds: [1, 6]
assigned_by: product-lead
links: [R-340, R-341, R-342, R-343, IVE-01]
updated: 2026-12-01
---
# T038: Interest vs evidence in the engine

> **Superseded on 2 Dec 2026 by [T139](T139-interest-versus-evidence.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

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

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T037](T037-profiles-multi-semester.md) frozen twins and [T052](T052-wire-the-engine-in-shadow.md) decision seam

**Keep interest and evidence separate**

**Rows:** R-340 R-341 R-342 R-343. **Owner:** tech-2; product lead owns thresholds, wording and override UX; tech lead owns agent wiring.
- Goal/boundary: four cases, two-week probe and informed override without merging interest, evidence or eligibility. Reuse dated IVE decision, T037 twins and 162-profile artifact; no implicit threshold change by model.
- Paths/base: stream 5 `engine/*`, `experiments/*` or agreed engine lane; T052 and T056 inputs. Reuse T065 display contract; separate unavailable evidence from weakness without adopting a fifth case without lead approval.
- Check S→F: run the eight one-lever twins 3/3 and JDG-16, log prediction before each result, freeze bands before a sprint, no opportunity or a style-only edit must not count as failed proof. Override preserves the selected goal and names hours and displaced work; hard eligibility doesn't move. Price thresholds not in dated policy stay blocked with product lead.
- Handoff: Adaptation. Code outputs phase/evidence/case, outcome and cost examples for the selected UI. Fallback: pin comparison fixtures before thresholds are settled.
