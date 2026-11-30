---
id: T042
type: task
owner: tech-3
status: in_progress
stream: 3
feeds: [2, 6]
assigned_by: tech-3
priority: high
links: [R-275, R-276, AGT-05, JDG-10, JDG-12, Q-TOOLS]
updated: 2026-11-30
---
# T042: Evals for the Plux v2 agent, before the agent

**Why:** `docs/prd_v2/04c-agent-and-tools.md` and the tech lead's `04i-endterm-agent-memory-context.md` (branch `wbs/6.3-prd-v2-agent-memory`, wins where they differ) define the v2 agent. We build it check-first, so the checks come first. The bars are in `docs/prd_v2/06-measures-and-evals.md` §6.9; don't restate them here.

**Where:** branch `wbs/3.5-plux-evals`, folder `evals/plux/`. The paths are stream 2's (`evals/*`) and the agent is stream 6's. This task tells both owners; tech-pm reviews the harness, and the tech lead confirms the bars and the tool list.

**Shape:** the suites call the agent only through `evals/plux/port.py`. Until v2 implements the port, the code and live tiers say NOT_BUILT; the case tier (the case files and their checker) runs now. No model spend: `--live` is built but not run until a budget is agreed.

**Done when:**
- `python -m evals.plux` runs: the case tier passes, the code and live tiers say NOT_BUILT, and it exits 0.
- `python -m evals.plux.check_cases` rejects a bad tool name, a bad lane and a fake graph id.
- The claim-validator cases score against a stub and print the catch and false-block rates.
- Case files exist for all ten suites and pass the checker. Suites whose rows need a person (tool choice, disagree, memory) start from a brief in `evals/plux/briefs/`.

**Open:**
- Q-TOOLS: is the main-lane list the twelve of `04c` §3? `evals/plux/spec.py` holds the list in one place.
- Role play and open-answer marking (`04i` §6) are left out until the tech lead says they stay in scope.
- The claim cases are generated from the graph seed. Sentences from real good replies should replace part of the 200 good rows once v2 replies exist.
