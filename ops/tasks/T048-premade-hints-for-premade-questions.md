---
id: T048
type: task
owner: tech-1
status: superseded
superseded_by: [T125]
stream: 4
feeds: [5, 2, 1]
assigned_by: tech-pm
links: [T047, PRN-06, R-034, ENG-03, QB-02, ECO-03]
updated: 2026-12-01
---
# T048: Pre-made hints for the pre-made questions in the knowledge graph

> **Superseded on 2 Dec 2026 by [T125](T125-bank-families-hints-and-calibration.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** the questions in the graph are pre-made and their answers are keyed. Their hints are not. PRD v2 says hints stay free on every card a goal needs (PRN-06, R-034, `03d` ECO-03: a nudge, a worked step and "just show me"), each hint rung lowers evidence strength (0.7 per rung, `04e` §4, built), and every hint rung used is logged (ENG-03). If a hint is made live by a model, it can be slow, can change between students, and can give the answer away. A hint stored with the question can be checked once and reused.

**Do:**
1. Define a hint ladder stored with each question: rung 1 a nudge, rung 2 a worked step, rung 3 "just show me" (the full worked answer). Follow R-034 for the three rungs.
2. Make them offline, at build time, and check them before release:
   - rungs 1 and 2 never state the key or name the right option; code checks this (key string, option letter or value not present);
   - the worked step must lead to the key: an independent solve that follows the step reaches the stored key;
   - for item families (T047), build hints from the family's own `distractors` field, where each wrong option has a reason and a prerequisite skill id. That gives rung 1 its target.
3. Store a hint version with each question and put it in the bank release, so replay uses the hints a student saw (T028).
4. If a question has no stored hints, the live Plux hint stays as the fallback. Never block a student for lack of a hint.
5. Go in this order: questions on the demo goals' topics first (R-027), then the rest.

**Done when:**
- Every machine-checked question on the demo goals' topics has three stored rungs.
- Planted-fault fixture: 10 hints that leak the key are all caught by the check (10 of 10).
- A sampled review by a person (the G8 sample) finds 3% or fewer bad hints.
- The event row logs the hint rungs used, and the evidence weight drops per rung as in `04e` §4.
- Hints stay free on goal cards: no hint costs points there (Q-HINT).

**Not in scope:** the grader for open answers, and live hints from Plux in conversation.

## Notes

- tech-1, 2026-12-01: two rungs (nudge, step) are stored per question in `kg_hints`; rung 3 is the stored solution. On `wbs/4.1-knowledge-graphs` at release v32 all 10,374 questions have the two rungs, and all 5,909 machine-checked ones also have a solution. The leak check catches 10 of 10 planted leaks (`kg/test_hint_check.py`); it skips single-digit numeric keys and unkeyed questions. The "worked step leads to the key" check is not built (it needs a model call). The prototype's hint endpoint does not read `kg_hints` yet.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T047](T047-build-item-families.md) item/hint contract

**Pre-made hints without proof or key leakage**

**Rows:** R-034. **Owner:** tech-1; product lead decides optional pricing in T078, tech lead approves live fallback.
- Goal/boundary: goal-needed hints free at every rung and tracked as assist. Reuse branch hint release and planted-fault check (`e2ee53fa`), verify exact three-rung expectation against shorter handoff notes. No proof from a hint.
- Paths/base: `bank/*`, `kg/*`, T047/T057; active endpoint and event consumed through T052. No copying restricted solution text to a provider.
- Check B→S: synthetic zero-points core card retrieves nudge, worked step and show-me with no deduction and labelled assistance; planted answer/rung leak fails, after viewing solution the same or exposed sibling cannot pass proof. Hash the hint payload in reproducible release; missing hint returns documented stock path.
- Handoff: Mastery. Rung/assist schema and leak report; fallback verified stock guidance with no trust upgrade.
