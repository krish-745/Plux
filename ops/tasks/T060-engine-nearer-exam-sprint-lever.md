---
id: T060
type: task
owner: tech-2
status: superseded
superseded_by: [T130]
stream: 5
feeds: [2]
assigned_by: tech-pm
links: [R-050, D009, T055]
updated: 2026-12-01
---
# T060: The engine gets a nearer-exam sprint lever

> **Superseded on 2 Dec 2026 by [T130](T130-adobe-levers-on-the-base-service-path.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

tech-pm's lever suite (R-050, `evals/metamorphic/`, on `wbs/2.5-prototype-1-1`) checks "a nearer exam → sprint" on all 132 dev students. The v1 engine has no exam date and no sprint, so the suite reports this lever as not implemented today.

**Do (smallest version):** add an exam date (or days to exam) to `StudentProfile` (`experiments/prototype_1/schemas.py`); add `Orchestrator.exam_near(sid, days)`, modelled on `reject_course`, that sets it and replans; when 10 days or fewer remain, the week is marked `sprint` with core cards only, as `evals/events.yaml` ADP case `exam_near` (`propose_sprint`) expects. In engine v2 (`prototype/api/engine2/`) if that is where it fits better.

**Done when:** `python -m evals --suite metamorphic` shows `nearer_exam` checked (not "not implemented") and passing on the dev students. The suite's checker turns on by itself once the hook exists.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — approved date window and [T055](T055-eval-lab-admin-and-blocking-evals.md) nearer-exam fixture

**Deliver the nearer-exam sprint lever through the active planner**

**Rows:** No primary R-row; supports R-050 in T055, with T066/T068 consuming the sprint. **Owner:** tech-2, recorded; tech lead signs active planner and date window policy.
- Goal/boundary: a known exam date reshapes the week before the exam, not a fictional deadline; code determines time and protected core, model names the trade-off.
- Paths/base: existing lever and `evals/events.yaml` relation at `38d630cd` as recorded; actual stream 5 planner in the T054-selected candidate, T056 typed readiness, calendar producer via T068. Don't build a competing sprint hook in T066.
- Check B→S: `python -m evals --suite metamorphic` reports nearer-exam actually checked on the agreed synthetic set (not skipped). At current example boundary 10 days, next week is a traceable core-only sprint; 11 days, no date, outdated exam and a nonbinding edit are controls. Read persisted plan after reload and verify hours, proofs and rules; no generic top-level PASS can hide a missing case. R-028 weak-mock trigger separate.
- Handoff: Adaptation. Recorded boundary semantics and receipt unlock T068/T066. Fallback wire the deterministic test protocol and mark real-date cases blocked until the owner and policy agree.
