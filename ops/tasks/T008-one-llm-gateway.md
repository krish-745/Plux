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

`kb/src/kb/llm.py` is a good wrapper (env-only config, retries, cache). Make it the single gateway every stream imports, so nobody builds a second one, and settle D002's open item (embeddings through LiteLLM). Then draft the scene schema with stream 7 and product-lead.

**Done when** Every LLM or embedding call in the repo goes through one module, and the scene schema is agreed.
