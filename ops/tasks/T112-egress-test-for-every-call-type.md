---
id: T112
type: task
owner: tech-pm
status: done
stream: 2
approver: tech-lead
plan: [B-2e.2]
replaces: [T088]
assigned_by: product-lead
updated: 2026-12-04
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

**Note 2026-12-03 (tech-pm):** Part a is on `wbs/2.11-egress-and-pin`. Needs: (1) **tech lead**: bind address for the API port 8001 (`prototype/compose.yaml:85`) and web 3000 (`:113`), both on all interfaces now. This is part of Done-when. (2) **tech-3**: LiteLLM's `token_counter` fetches `openaipublic.blob.core.windows.net` on a cold cache (an outside host, PS §5). Set `TIKTOKEN_CACHE_DIR` and bake the encodings into the prototype image (Dockerfile, stream 7), plus an empty `LITELLM_TELEMETRY_GROUPS`. A strict xfail in `test_egress_modes.py` turns red once fixed; drop it then. (3) **tech-3**: root `Dockerfile`/`pyproject.toml` still say `litellm>=1.40` unhashed. Confirm the judged image is the prototype one.

**Note 2026-12-03 (tech-pm):** Part b on `wbs/2.19-egress-ui` (`node scripts/ui-egress.mjs`): a fake-mode browser journey plus all five Compose services. The services show 0 outside hosts. The browser shows 1: **`www.adminer.org`** (Adminer viewer's version check). **Tech-3 / tech lead**: disable it (an Adminer plugin or CSP `connect-src 'self'`), or keep the viewer out of the judged journey.

**Note 2026-12-03 (tech-3):** Stream-7 fixes on `wbs/7.2-egress-fixes` (bab69822): Adminer pinned with version-noverify (adminer.org gone); api and web bound to 127.0.0.1 (**tech lead**: confirm); tiktoken was no leak, since litellm 1.109.1 bundles the encodings (xfail now a plain test, proved with `--network none`); capture stops dropping packets; the journey adds an Adminer edit and admin pages. Live audit: 5 services, 0 outside hosts. The browser line shows only branded Chrome's own Google hosts, because the headless shell won't unpack on that Mac. Root Dockerfile is unused by the judged stack: keep it out of the zip.

**Note 2026-12-04 (tech-pm), status → doing:** Parts a and b are built (`wbs/2.11-egress-and-pin`, `wbs/2.19-egress-ui`). tech-3's fixes are on `wbs/7.2-egress-fixes`. **Review asked of the tech lead:** confirm the API and web bind to 127.0.0.1, then merge.

4 Dec: the egress fixes landed on the base (merge f8b82610): Adminer's version check is off and it's pinned by digest, api and web bind to 127.0.0.1, the token count is proven offline in the image, and the UI egress audit covers an Adminer edit and the admin pages.
