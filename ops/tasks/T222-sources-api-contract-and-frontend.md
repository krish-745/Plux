---
id: T222
type: task
owner: product-lead
status: open
stream: 1
approver: product-lead
links: [T216, T218, T219, T221]
assigned_by: product-lead
updated: 2026-12-03
---
# T222: Frontend reads the sources contract (learn this, citations, Quant formats)

Run by: general_orch

**Why:** the backend defines the contract and the frontend adapts. Codex never writes `frontend/`.

**Backend contract (stream 4/5/6 builds it, documented in OpenAPI on the integration branch):**
- `GET /api/items/{item_id}/teaching-sources` → `[{source_id, title, provenance, confidence, page, url, licence}]` (T216)
- `GET /api/skills/{skill_id}/passages` → cited chunks with provenance (T212, T221)
- Quant formats: M4 GRE quant mock, M21 Arena sprint pool, M20 and M22 Studio tasks (T218)
- To-do rows carry `source_id`, page range or segment (T219)

**Do (stream 1, product lead with Claude):** show "learn this" after a mock and in Arena, citations with page and licence in Plux and Notebook, and the Quant formats on /mvp, once the routes exist on the integration branch.

**Done when:** each screen reads the routes above, with no route built to match a screen.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
