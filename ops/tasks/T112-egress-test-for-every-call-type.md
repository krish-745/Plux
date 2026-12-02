---
id: T112
type: task
owner: tech-pm
status: open
stream: 2
approver: tech-lead
plan: [B-2e.2]
replaces: [T088]
assigned_by: product-lead
updated: 2026-12-02
---
# T112: Egress test for every call type; the API binds to localhost

**Why:** PLAN B-2e.2. The base's egress test covers one flow. Embeddings, the course-change draft and tracing aren't covered, and the API's port 8001 isn't bound to loopback.

**Do:**
1. Extend `test_egress.py` to every call type: chat, embeddings, course-change draft, and tracing off (D015). Speech joins if voice comes back.
2. Run it through the live UI too: start the app and the admin viewer, click through a scripted journey, and record every outbound host. CDN fonts or scripts, the viewer's update check and telemetry can leak there (`docs/ps-checklist.md`).
3. The tech lead decides the bind address for 8001 in compose.

**Done when:**
- In fake mode, 0 outside hosts for every call type and for the scripted UI journey through the browser and every Compose service.
- In configured mode, the only outside host is the provider set in the environment, reached through LiteLLM.
- The API port binds as the tech lead decided.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T088 (kept for history, marked superseded).
