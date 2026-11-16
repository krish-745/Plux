---
type: handoff
date: 2026-11-16
handle: tech-pm
feeds: [5, 6, 1, 2]
links: [T027, D017, T020]
---
# Handoff: engine fishbone and the loop review (qb)

**What changed** (all on `wbs/2.4-prototype-v1`)
- Engine fishbone with a spoken meeting script, as HTML and PDF: `docs/architecture/engine-fishbone.html`, `docs/architecture/engine-fishbone.pdf` (94f2b015).
- Loop review, today vs proposed, for onboarding, personalisation, adaptation and mastery, in plain spoken English: `docs/architecture/qb.md` and `qb.pdf` (3e221839). It folds in the 16 Nov meeting notes, T020/D017 numbers and outside research. Proposals only.

**Half-done**
- Two sources in qb are missing and marked there: research on students drifting away and nudges (needed for the proposed T9), and the paper link for an ability step that shrinks as evidence grows.
- Drift to flag: the live trigger preset is still `baseline` while D017 (agreed 14 Nov) picked bar + Elo, wheel-spin and the review ladder (`experiments/prototype_1/settings.py`).
- The fishbone quotes "8% false-Proven" from the closed-loop real-data run; T020's simulated figure for the bar as built is 54% (sim-1). qb says which is which; the fishbone does not yet.
- Standup checks still failing from before: the decisions index is out of date, and overlap-check shows three branches that merged `wbs/6.1-integration`.

**Do first next time**
1. Turn qb section 8 (open questions by role) into tasks for streams 5 and 6, after the leads' yes.
2. Regenerate the decisions index on main (`scripts/decisions-index.sh`).
3. Fill the two missing sources in qb.

**Feeds**
- 5: switch to the D017 preset, a confidence-based ability step, personal pace instead of a slow penalty, graph read from Postgres.
- 6: runtime questions with difficulty tags and a repeat check.
- 1: mastery levels on screen, archiving topics already mastered.
- 2: new eval metrics and the retention-curve study.
