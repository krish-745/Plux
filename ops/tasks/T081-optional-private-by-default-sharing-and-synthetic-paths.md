---
id: T081
type: task
owner: null
status: superseded
superseded_by: [T178]
stream: 1
feeds: []
assigned_by: product-lead
links: [R-208, R-209, R-217]
updated: 2026-12-01
---
# T081: Optional private-by-default sharing and synthetic paths

> **Superseded on 2 Dec 2026 by [T178](T178-optional-sharing.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — Leads approve privacy, age/consent, aggregate floor and read-scope owner; synthetic-only first

**Rows:** R-208 R-209 R-217. **Owner:** UNASSIGNED until leads approve privacy, age/consent, minimum cohort size and responsible data path; product lead owns controls.
- Goal/boundary: learn from anonymous paths and study with consent, without ranking or exposing marks. Code scopes viewer pairs, expiry/revocation and aggregation; no messages, model or outside call. Use existing synthetic trajectories, not interviews.
- Paths/base: product-approved `frontend/*` and approved server adapter by stream 6/7; T055 and T084 privacy fixtures, no public share.
- Check S→F once approved: two paths same programme/goal from synthetic/anonymized data labelled; seed weekly aggregate exactly sums qualified proofs with no individual rank/small-group leak. Two opted-in synthetic students via code see only permitted streak/proof-days/shared pack; forged code, unrelated viewer and revoked link can't read old data or marks; no messaging surface. Until privacy floor approved, only synthetic e2e data, no rollout.
- Handoff: Privacy/UX. Consent and read-scope contract, possible DQ constraints. Fallback self-only synthetic trajectories and isolation fixture.
