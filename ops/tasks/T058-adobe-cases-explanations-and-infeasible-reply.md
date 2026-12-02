---
id: T058
type: task
owner: tech-3
status: superseded
superseded_by: [T140, T150]
stream: 6
feeds: [2, 1, 5]
assigned_by: tech-pm
links: [T050, R-011, R-040, R-259, JDG-05, JDG-06, JDG-07, JDG-08, JDG-11, 04h]
updated: 2026-12-01
---
# T058: Plux explains each Adobe change and the infeasible reply

> **Superseded on 2 Dec 2026 by [T140](T140-adobe-eight-case-suite-on-the-base.md), [T150](T150-plux-paths-tools-validator-ledger.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

Adobe's eight evaluation use cases are the evaluator's own list. The single table (case, JDG row, PRD rows, owners, what the plan must show) is `ops/handoffs/2026-12-01-tech-pm-adobe-eight-use-cases.md`; read it first and do not copy it here. Proposal for the leads to confirm.

**Why:** the evaluator sees the plan and the reason. Code decides the plan; Plux words it. For each case the reason must be right and checked.

**Do:**
1. For each of the eight cases, the change card and Plux's reply name the edit and its effect in plain words, using only numbers from a tool result (the claim validator, R-259, checks every number and rule).
2. Case 8: when the planner returns `blocked`, Plux names the rule and offers the nearest valid option, and says nothing the tool result does not carry. No invented rule, and no plan change.
3. Case 7: the goal change goes through `propose_change` with kind `change_goal`, checked by code, never by the model alone.
4. Plux says "I can't see that" when data is missing (cases 2 and 3 if T033's tables are absent), instead of guessing.

**Done when:**
- For each case, the test feeds the planner's result and the reply passes the claim validator with 0 numbers or rules not in the result.
- Case 8's reply names the rule and the nearest option from the `blocked` payload, and the plan is unchanged.
- The goal change in case 7 cannot be made by the model without the code check passing.
- Works in fake mode with no key.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T050](T050-plux-v2-agent-skeleton-and-guardrails.md) plus [T056](T056-adobe-cases-planner-and-engine-behaviour.md) decisions, [T033](T033-minors-rules-online-credit.md)/[T057](T057-adobe-cases-data-behind-the-plan.md) only for data-dependent facts

**Ground explanations in typed decisions**

**Rows:** R-011. **Owner:** tech-3 under stream 6 tech lead; tech-2 supplies decisions, product lead owns presentation.
- Goal/boundary: Plux names change, impact and valid alternative without reversing code or making up a rule. Reuse T050 claim gate and `04h` blocked shape; approved goal edit flows via `propose_change` with code and tapped acceptance.
- Paths/base: stream 6 agent path at T054, T056/T057 decisions, independent runner T059; no frontend edits. Confirm partial/missing/timeout wording and no history separately with both leads.
- Check S→F: each T059 fixture emits names and numbers supported by the actual decision and source; case 8 no invalid plan, names verified blocker/trade-off and independently checked nearest option if any. Missing clause/no key/429 returns typed fallback with no false claim. Plant correct number attached to wrong relationship and “eligible = seat guaranteed”; both rejected. Model proposing direct goal change may not persist anything without consent.
- Handoff: UX/Adaptation. Synthetic code-led and optional live explanation examples and validation receipt, unblocks T064. Fallback test immutable decision payload and no-plan words without model.
