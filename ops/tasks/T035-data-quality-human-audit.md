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
