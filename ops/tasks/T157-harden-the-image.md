---
id: T157
type: task
owner: tech-pm
status: doing
stream: 2
plan: [B-3.1, B-3.2, B-3.3]
replaces: [T017]
assigned_by: product-lead
updated: 2026-12-04
---
# T157: Harden the image: clean clone, both architectures, pinned LiteLLM

**Why:** PLAN B-3.1 to B-3.3. The organisers settled the cap on 2 Dec (`docs/organiser-answers.md`): total image size under 5 GB, with seed data and volumes extra (around 2 GB, a soft limit). Judging runs on linux/arm64 with 8 cores and 32 GB, no GPU.

**Do:**
1. Clean clone on a second machine: `docker compose up`, timed; total `docker images`; the web image builds (fix onnxruntime).
2. amd64 and arm64 builds.
3. Pin LiteLLM by hash and check `requirements.lock`.
4. Tracing is off in the submitted build (old T017).
5. Record the sum of every service image, the Postgres and viewer images included, with seed data and volumes listed separately. Time the first `docker compose up` on arm64 ("a few minutes") and confirm no service needs a GPU.

**Done when:**
- Every service image together is under 5 GB; seed data and volumes are recorded against the 2 GB soft limit; arm64 and amd64 start; no GPU; the build fails on a changed wheel.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T017 (kept for history, marked superseded).

**Note 2026-12-03 (tech-pm):** Measured on `wbs/2.12-harden-image`: default set (API, web, Postgres, Adminer) **3.84 GB amd64 / 3.92 GB arm64**, under 5 GB. With the opt-in Indus voice image, **6.57 / 6.51 GB**, over the cap. Seed and volumes 0.98 GB (under 2 GB). Both architectures build and start, with no GPU. Needs: **tech lead**: is voice in the submitted set? If yes, it must shrink by about 1.6 GB. **Tech-3**: the first `compose up --wait` fails because the API healthcheck has a 3 s timeout while the probe takes about 3.9 s, and API startup is about 98 s on amd64 and 845 s on emulated arm64. Raise the timeout and start_period. Also review the web Dockerfile change (`--onnxruntime-node-install-cuda=skip`).

**Note 2026-12-03 (tech-pm):** Voice at 1.1 GB (tech-3's plan) is still over the cap on **arm64**, the judges' platform: 3.92 + 1.1 = **5.02 GB**. Proposed on `wbs/2.12-harden-image` (tech-3 to accept): Adminer behind a `debug` profile (−0.17 GB, which also fixes the www.adminer.org egress) and the API healthcheck at timeout 10 s / start_period 180 s. That gives 4.85 GB, only 0.15 GB of headroom. **Product lead** (web is the frontend stream): the web image is 1.56 GB. Next.js `output: 'standalone'` on a slim multi-stage Node base usually gets it to about 0.3 GB, about 1 GB of margin. **Tech lead / organisers**: is the 5 GB cap decimal GB (what docker reports) or GiB?

**Note 2026-12-03 (product lead):** the slimmer web image (Next.js standalone) is postponed to the late phase, when the frontend is done and the branches are merging. The rest of T157 goes ahead.

**Note 2026-12-04 (tech-pm), status → doing:** `wbs/2.12-harden-image`: default image 3.92 GB on arm64. **Review asked of tech-3:** accept the proposed trim (Adminer behind a `debug` profile), so that voice fits under 5 GB.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** Left: accept the Adminer-behind-debug trim so voice fits under 5 GB on arm64. Waits on: tech-3 (web image slimming postponed by product lead).
