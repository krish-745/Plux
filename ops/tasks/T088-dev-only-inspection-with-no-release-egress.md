---
id: T088
type: task
owner: null
status: superseded
superseded_by: [T112]
stream: 7
feeds: []
assigned_by: product-lead
links: [R-175, T018, T055]
updated: 2026-12-01
---
# T088: Dev-only inspection with no release egress

> **Superseded on 2 Dec 2026 by [T112](T112-egress-test-for-every-call-type.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — Tech lead approves dev-only interface/owner, [T018](T018-gold-sets-as-langfuse-runs.md) and [T055](T055-eval-lab-admin-and-blocking-evals.md) release-mode exclusion

**Rows:** R-175. **Owner:** UNASSIGNED for MCP runtime seam; tech-pm contributes T018 experiment outputs; tech lead approves local scope.
- Goal/boundary: repeat local dev eval inspection without shipping operator routes. Reuse T016/T017/T018 and approved D015. Code gates authorized dev config, no model necessary to create a disposable synthetic profile or read trace. No real credentials/traces outside private approved dev tooling.
- Paths/base: agent/runtime owner approved dev wrapper and Compose overlay, `evals/*` by tech-pm; no toggle default-on in T062; T055 guards network.
- Check B→F: with synthetic dev fixture, create profile, launch fake eval, read a redacted trace and per-suite results under approved dev service. With no keys/off and the submitted Compose confirm no MCP/tracing service or egress; forbidden mode/raw private trace must refuse. Optional actual tracing uses separately authorized config; don't claim live on fake.
- Handoff: Engineering. Isolated dev commands and release exclusion receipts. Fallback dev-client protocol against a fixture with no remote backend.
