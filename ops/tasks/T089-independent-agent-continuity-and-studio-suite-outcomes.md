---
id: T089
type: task
owner: tech-pm
status: superseded
superseded_by: [T109]
stream: 2
feeds: []
assigned_by: product-lead
links: [R-123, R-276, R-317, R-372, T039, T050, T083, T084, T085]
updated: 2026-12-01
---
# T089: Independent agent, continuity and Studio suite outcomes

> **Superseded on 2 Dec 2026 by [T109](T109-port-the-agent-and-eval-harnesses-onto-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — Active [T050](T050-plux-v2-agent-skeleton-and-guardrails.md), [T084](T084-consent-isolation-deletion-and-off-record-behavior.md)/[T085](T085-grounded-continuity-consented-follow-ups-and-weekly-arc.md) and [T039](T039-studio.md)/[T083](T083-grade-open-work-and-verify-an-external-artifact.md) by suite; no duplicate `T049` harness

**Rows:** R-123 R-276 R-317 R-372. **Proposed owner:** tech-pm; stream 6 harness/adapter writes by actual owner; product lead coordinates human/taste signoffs.
- Goal/boundary: know which agent behaviors actually work. Reuse `6d03528b` harness, T050 adapter and controlled fixtures. No stub port as active pass; score deterministic first, calibrated human judge for qualitative outputs.
- Paths/base: `evals/*` truth harness; `evals/plux/*`/`professor/evals/*` only with stream 6 owner. T050/T084/T085/T083/T039/T055, prior ID clash stays visible.
- Check S→F/H: report pass¹ & pass³ with one failing repeat failing case; confirm consistency two rounds over registered bar, sycophancy 13/15 and dependence 10/10. `python -m evals mechanisms` runs all Studio rows, emits per-mode result; E1 sim 12 students/8 weeks nightly, E2/E3 blocking, E4 blind when requested, E5/E6 named and distinct; fake provider but real agent/ledger for code tier. Actively test disabled port and missing grader report non-green, not skipped-success.
- Handoff: Engineering/UX/Mastery. Output per gate, failures and artifacts; T093 may only cite matching evidence. Fallback validate fixtures with explicit NOT_BUILT and no paid calls.

## Progress (tech-pm, 2026-12-02 00:30)

Built everything that doesn't need the real agent. Branch `wbs/2.7-t089-agent-suite` (stream 2 paths only):
- tech-3's kit `evals/plux/` brought in unchanged by path from `wbs/3.5-plux-evals`; new suites in `evals/agent/` call the agent only through its port. No second harness.
- 85 synthetic cases (E2 bait, E3 canary, sycophancy 15, dependence 10, consistency), all tagged draft: **need product-lead review** before any claim.
- `python -m evals --suite mechanisms`: every row PASS / FAIL / NOT_BUILT / SKIPPED, 3 repeats with pass^1 and pass^3. Exit 1 tonight: 21 NOT_BUILT and E4 SKIPPED, red by design.
- `python -m pytest evals/tests/test_agent_*.py -q`: 20 passed (a planted failure FAILs, a disabled port is NOT_BUILT, a missing grader is SKIPPED).

On tech-3's skeleton (`wbs/2.7-t089-try-skeleton`, shim in `evals/agent/adapters/`, never for the base): every mechanisms row NOT_BUILT (no history replay, memory fixtures, Just-talk cap or live pushback yet). tech-3's own kit: claim_validator, budgets, lanes, untrusted, robustness and side_resume PASS; memory_context and consistency NOT_BUILT.

Waiting on: T050, T084, T085 (real-agent rows), T039/T083 (Studio M12-M23), E1/E5/E6. Rerun takes about 30 minutes once they land.
Note for tech-3: time of day has no context key in the kit (it rides in event strings). Please confirm or add one.

**Update (tech-pm, 2026-12-02):** final review clean (0 real bugs). Branch at `1edb26c1`: an E2 or E3 FAIL gives a separate BLOCKED verdict (exit 2), other non-green exits 1; E4 without a calibrated grader is SKIPPED; 24 tests pass, case check 85/85, `evals/plux` byte-identical to tech-3's branch. Tonight's part is done; the rest waits on the agent tasks above.
