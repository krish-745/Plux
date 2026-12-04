---
id: D023
type: decision
owner: tech-1
status: agreed
stream: 4
links: [T123, T196, T234, T247]
updated: 2026-12-04
---
# D023: Keep the full programme prerequisite sample for T234

**Decision, 2026-12-04:** Retain option A: sample direct `requires` edges from the whole programme graph, including shared-course skills. Do not stratify by ownership for this release.

**Why:** Shared courses are part of the programme graph and the existing gate samples its direct edges without filtering by owner. The bank v56 joint human review passes the existing 45/50 bar for both required programmes: Economics 50/50 and Mechanical 50/50. CSE and AI & DS also score 50/50. The labelled sample is `ops/handoffs/2026-12-04-tech-pm-t247-v56-g-edge-labels.csv`; its 200 row identities match the release-branch sample.

**Context:** Economics includes common CS, circuits and other courses through `kg/common` and its programme definition. A future ownership-stratified sampler would change the gate's sampling policy and requires a separate decision and agreement from the product lead and tech lead. Bank v56 is on `wbs/4.5-t234-eval-release` at `493f3d56`, not yet on main.
