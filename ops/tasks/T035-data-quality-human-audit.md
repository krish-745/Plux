---
id: T035
type: task
owner: product-lead
status: open
stream: 1
feeds: [2, 4]
assigned_by: product-lead
links: [R-348, DQ-06, DQ-07, T034, T033]
updated: 2026-11-29
---
# T035: Human-verified sample for the data quality report

**Why:** the data quality report (`06` §6.10) reports accuracy from a sample a person checked, with confidence intervals. We have never checked any of it by hand.

**Do:**
- Label about 150 stratified edges (course→skill, goal→skill) plus the 35 frozen skills, from the sheet T034's sampler produces.
- Check every `rule` value (about 30) against its quoted clause (T033). All of them, not a sample.

**Done when:**
- The labels are saved where the sampler reads them.
- The report shows DQ-06 at 100% verified and DQ-07 with a Wilson 95% interval.
- DQ-08's κ is computed.

Due before the submission push (6 Dec).

## PRD v2 delivery check

**Human rule census and edge labelling**

**Rows:** R-348. **Owner:** product-lead; tech-pm samples and records aggregates, tech-1/3 supply candidates.
- Goal/boundary: distinguish source correctness from automated agreement; draw and score by code, reviewers independently check clauses and edges. Reuse T035's sampling plan, not model-only audits.
- Paths/base: T035's approved label and report paths; inputs T033/T034 exact release seed; no identifiable student data or raw material in chat.
- Check H→S: run DQ-06 census (all hard values checked) and script the DQ-07 stratified ≈150 edges plus anchors. Report Wilson lower bound ≥0.85 for edges, DQ-08 κ ≥0.6 for tagger; an intentionally bad edge/rule and missing label don't become passes. Keep source-role provenance of labels.
- Handoff: Data. Masked records/aggregate report to T037; fallback lock strata and dual-review instructions before private inputs arrive.

## v34 reviewer handoff

The candidate has 150 sampled links and zero labels from either reviewer. The frozen-card input lacked graph IDs, so the sampler emitted zero frozen-card rows. Match the frozen card IDs to their graph evidence with T034 and check the sample lists those cards before review. Preserve the existing stratification and record the candidate SHA, primary and independent secondary labels, Wilson interval, tagger agreement and quoted rule evidence. The release-specific item review in T057 measures wrong keys, ambiguity and missing context.
