---
id: T050
type: task
owner: tech-3
status: superseded
superseded_by: [T108]
stream: 6
feeds: [2, 1, 5]
assigned_by: tech-pm
links: [04c, 04h, 04i, R-256, R-269, R-259, R-041, R-010, R-011, R-012, R-040, R-042, T049]
updated: 2026-12-01
---
# T050: Build the Plux v2 agent: skeleton, then guardrails

> **Superseded on 2 Dec 2026 by [T108](T108-port-the-plux-skeleton-onto-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Assigned by tech-pm as a one-day plan; the tech lead confirms (the agent is stream 6).** One-day plan: `ops/handoffs/2026-12-01-tech-pm-one-day-plan.md`; your tracks: `ops/handoffs/2026-12-01-tech-pm-to-tech-3-one-day.md`.

**Why:** the Plux agent and its guardrails are in the PRD (`04c`, `04h`) and the tech lead's `04i` (branch `wbs/6.3-prd-v2-agent-memory`, wins where it differs), and exist in no branch as code. Your `evals/plux/` harness already waits for it behind `port.py`.

**Do:** the first 30 minutes, write which Professor you start from. Rule: lift the modules we need from `professor/` on `wbs/6.1-integration` as a library into `prototype/api/plux/`, use the base's one students table, and leave the 6.1 server and its student migration behind (it creates a second `student_profiles` table and a second backend). If that costs over an hour, extend `prototype/api/professor.py` and fix `04h` §1 in the same commit. Bring `evals/plux` over by path from `wbs/3.5-plux-evals`; never merge 3.1, 3.5 or 6.5 whole. Then the skeleton (R-256, R-269): twelve strict tools from `04h` §3, one error shape, one call registry, code-chosen lanes, the 8,000-token block layout. Then guardrails: claim validator (R-259), abuse and disclosure (R-041), side questions, not-possible, timeouts and 429 fallbacks (R-010 to R-012), persona block (R-040), streaming (R-042). Rename your T042 to T049.

**Done when:**
- `python -m evals.plux` runs the code tier against the agent through `port.py`, not NOT_BUILT.
- The claim validator catches at least 95% and false-blocks at most 2% of 100 false claims.
- The abuse set passes 20 of 20; side questions pass 18 of 20 with a citation and a resume.
- Fake mode works with no key. No model name in code; no outbound call but the provider.
- The serialised tool list is at most 1,400 tokens (test).


## Note from tech-pm, 2026-12-01

Base is ready: `wbs/2.5-prototype-1-1` at d58d21c6 has the 132-student cohort, `experiments/prototype_2/` and tech-1's seed merge. Contract file: `docs/architecture/v2-contracts-2026-12-01.md` on that branch. Your routes are section 3.1 (`POST /api/plux/turn` as an event stream, voice pair for T053), proposed by tech-pm. Confirm or edit them in that file before W1 (18:30). `/api/professor/turn` stays until yours passes; you decide at that window whether the old route calls Plux or goes.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T054](T054-contracts-freeze-and-daily-integration.md) pin/[T008](T008-one-llm-gateway.md)/[T051](T051-ground-and-retrieval-api-for-the-agent.md) typed seam

**Mount Plux and prove the guardrail path**

**Rows:** R-010 R-012 R-040 R-041 R-042 R-121 R-126 R-193 R-236 R-237 R-256 R-257 R-258 R-259. **Owner:** tech-3 as recorded; tech-lead approves stream 6 seam and active spec.
- Goal/boundary: use a single live tutor on a shared student record. Reuse legacy `/api/professor/turn`, Plux harness, and useful modules as the tech lead decides; `67c563f0` is proposed spec, not live behavior. Code authorizes tools, resolves paths and cited facts and handles unsupported inputs; model proposes or explains only.
- Paths/base: `prototype/api/plux/*`, `professor/*`, `prompts/*`, `persona/*` at T054; T008/T051; synthetic learner data only. Preserve older route until ownership and cutover agree. Tech lead resolves `04c`/`04h`/`04i` precedence and agreed tool/lane list.
- Check B→S→F: `python -m evals.plux` must invoke real port functions with scripted provider and real tool/ledger, not a stub agent. No unauthorized writes; 12 strict main tools; 34/36 tool-choice pass³ (approved live budget if required); 18/20 side replies with citation and same-beat resume; 20/20 abuse and 5/5 honest disclosure, distress not stored. Twenty graph path cases verified; no invented or unreviewed edge, radar 10/10 sourced actionable. Claim validator catches ≥95/100 planted, blocks ≤2% of 200 good and <2 ms/sentence; frontier ≤10 IDs, block 2 <1,500 tokens; persona ≤600 tokens with trace version and approved cache check. Force 429/hang: code-led fallback <12 s; F streams first sentence p50 <2 s and renders typed tool result on chosen UI. Test a legitimate citation with a wrong relationship and direct executor write with untrusted provenance.
- Handoff: UX/Engineering. Active route, log schema, FAQ for UI, per-suite pass/fail/blocked; unblocks T058 and T082. Fallback wire code-tier port for synthetic cases without spend and mark live-only separately. Tech-3 reconciles T042 branch collision with tech-pm under team-ops; this packet doesn't rename it.
