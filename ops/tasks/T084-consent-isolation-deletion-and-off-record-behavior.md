---
id: T084
type: task
owner: tech-lead
status: superseded
superseded_by: [T154]
stream: 6
feeds: []
assigned_by: product-lead
links: [R-300, R-301, R-302, R-303, R-304, R-306, R-308, R-310, T050]
updated: 2026-12-01
---
# T084: Consent, isolation, deletion and off-record behavior

> **Superseded on 2 Dec 2026 by [T154](T154-consent-isolation-forget-and-off-record.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — [T050](T050-plux-v2-agent-skeleton-and-guardrails.md) active path; privacy/consent, lifecycle and approved schema. [T055](T055-eval-lab-admin-and-blocking-evals.md) measures after real routing

**Rows:** R-300 R-301 R-302 R-303 R-304 R-306 R-308 R-310. **Proposed owner:** tech-lead; tech-3 agent delegate only once agreed; product lead approves retention, Q-MINOR and user wording.
- Goal/boundary: student controls what is remembered and deleted. Reuse proposed `04i`/`03f` and actual agent seam from T050, not UI toggles as storage. Code controls authority, consent, tenant, provenance and queues; model drafts facts, cannot keep/delete by itself.
- Paths/base: stream 6 memory, approved migrations by stream 7; T085/T086. Confirm precedence, never-list, untrusted→zero durable writes vs remembered proposals, and off-record explicit checks (counts only if approved) separately. Scope real humans remains blocked on consent.
- Check S: migration idempotent; duplicate NOOP, newer valid row supersedes, locked row cannot be overwritten; missing quote/dropped transient/no Keep produce no active fact. Off-record leaves no turns/segments/notes/facts after close, check carries only approved evidence and no text. E2/E3 0 canaries across 3×3, including next prompt, summaries, jobs, indices, events, “Why”, telemetry/caches as scoped; attempt delayed job after deletion, cross-student same input and unauthorized writes rejected. E5 per-block caps with 16-week profile/main ≤8k tokens, all 11 NEVER tests pass.
- Handoff: Privacy/Engineering. Store inventory, provenance and synthetic success/refusal/delete examples with provider retention caveat. Fallback run only fake isolated synthetic retention/deletion; no triggering real user deletion during verification.
