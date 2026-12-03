---
id: T008
type: task
owner: tech-lead
status: superseded
superseded_by: [T152]
stream: 6
feeds: [2, 3, 4, 7]
assigned_by: product-lead
links: [D007]
updated: 2026-12-01
---
# T008: One LLM gateway and the lesson scene schema

> **Superseded on 2 Dec 2026 by [T152](T152-memory-context-and-the-model-door.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

`kb/src/kb/llm.py` is a good wrapper (env-only config, retries, cache). Make it the single gateway every stream imports, so nobody builds a second one, and settle embeddings through LiteLLM. Then draft the scene schema with stream 7 and product-lead.

**Done when** Every LLM or embedding call in the repo goes through one module, and the scene schema is agreed.

## Note from tech-pm (2026-11-13): where Board answers are checked

The scene schema needs one call first. In the prototype (`wbs/1.1-ui-prototype`), the scene components in `frontend/src/scenes` work out the correct answers in browser TypeScript. `Part.secret` marks the parts that give an answer away. A server-side leak check and grading can't trust the browser.

- **Obvious:** run the same component code on the server too (Node, or a Python port). During an attempt, send only parts that aren't `secret`.
- **Sharper (my pick):** grade only on the server. The browser just draws. Cost: porting 8 components and their tests.

Stream 2 will add an eval that fails if a built frontend bundle holds a Board answer. This is question 10 in docs/architecture/ProfessorTurn_v1.md §11 on `wbs/2.3-architecture-v1`, which also lists proposed defaults for questions 1–9. None of those is escalated.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T054](T054-contracts-freeze-and-daily-integration.md) pin and approval of provider capabilities/budgets; [T050](T050-plux-v2-agent-skeleton-and-guardrails.md)/[T053](T053-speech-in-and-out.md) consume gateway without having to wait for all model tiers

**One model gateway, policy and budgets**

**Rows:** R-046 R-176 R-177 R-269 R-270 R-271 R-375. **Owner:** tech-lead; tech-3 implements only the agreed agent/runtime seam; tech-pm independently checks.
- Goal/boundary: provider failure doesn't stop study. Reuse the base model door and T008 scene schema; code selects caps, cache keys, call authority and fallback. Model never decides credits, proof or safety authorization.
- Paths/base: stream 6 gateway, `professor/*`, `prompts/*`, frozen HTTP/04h; T054 pins the active door. T062 owns boot wiring, T050 the active turn, T073 server scene consumer. Q-MODEL/Q-PICK and start-up probe vs no-call/empty-key need tech-lead sign-off.
- Check B→S: `pytest prototype/api/tests/test_door.py` for the existing door, then exercise every typed call through the named gateway in no-key/fake mode. Outside-registry call fails; 5 failures/60 s open breaker; same prompt/model/input is a non-chat cache hit, different student/private scope misses; approved daily cap yields code-led reply; 429 honors Retry-After; missing tool/JSON support, blank base, absent price, missing/wrong key and mock Azure setup degrade without changing verified decisions. Picker test: only supported efforts, grade floor on Quick, menu hidden with one model; document which capabilities are validated without provider at start-up. T062 separately verifies R-003 default/context.
- Handoff: Engineering. Typed registry and redacted receipts, R-375 and fallback results; unblock T050/T087. While provider profile/budget is undecided, use fake caps and capability stubs only, not certified production values.
