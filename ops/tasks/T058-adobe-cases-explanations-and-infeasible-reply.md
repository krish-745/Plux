---
id: T058
type: task
owner: tech-3
status: open
stream: 6
feeds: [2, 1, 5]
assigned_by: tech-pm
links: [T050, R-011, R-040, R-259, JDG-05, JDG-06, JDG-07, JDG-08, JDG-11, 04h]
updated: 2026-12-01
---
# T058: Plux explains each Adobe change and the infeasible reply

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
