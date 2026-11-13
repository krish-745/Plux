---
id: T008
type: task
owner: tech-lead
status: open
stream: 6
feeds: [2, 3, 4, 7]
assigned_by: product-lead
links: [D007]
updated: 2026-11-11
---
# T008: One LLM gateway and the lesson scene schema

`kb/src/kb/llm.py` is a good wrapper (env-only config, retries, cache). Make it the single gateway every stream imports, so nobody builds a second one, and settle embeddings through LiteLLM. Then draft the scene schema with stream 7 and product-lead.

**Done when** Every LLM or embedding call in the repo goes through one module, and the scene schema is agreed.

## Note from tech-pm (2026-11-13): where Board answers are checked

The scene schema needs one call first. In the prototype (`wbs/1.1-ui-prototype`), the scene components in `frontend/src/scenes` work out the correct answers in browser TypeScript. `Part.secret` marks the parts that give an answer away. A server-side leak check and grading can't trust the browser.

- **Obvious:** run the same component code on the server too (Node, or a Python port). During an attempt, send only parts that aren't `secret`.
- **Sharper (my pick):** grade only on the server. The browser just draws. Cost: porting 8 components and their tests.

Stream 2 will add an eval that fails if a built frontend bundle holds a Board answer. This is question 10 in `docs/architecture/ProfessorTurn_v1.md` §11 on `wbs/2.3-architecture-v1`, which also lists proposed defaults for questions 1–9. None of those is escalated.
