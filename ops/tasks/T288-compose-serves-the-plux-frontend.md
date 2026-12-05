---
id: T288
type: task
owner: tech-lead
status: open
stream: 6
approver: product-lead
links: [T159, T113, T162, T281]
assigned_by: tech-pm
updated: 2026-12-05
---
# T288: `docker compose up` serves the Plux front end (end-term blocker)

**Why:** The end-term is due 6 Dec 23:59 and judges run `docker compose up` (PS section 6). Checked 5 Dec on `origin/v2-final` (432525a2) and `wbs/3.14-integration` (5a84865f) by three end-term helpers: the root `docker-compose.yml` still says "prototype 1.1" and is named `funda-p1`; it includes `prototype/compose.yaml`, whose `web` service builds `prototype/web` (the old app), not `frontend/` (no Dockerfile or compose service for it); the api Dockerfile header says "Prototype 1 API"; 3.14's compose lacks 6.4's `tts` service. So no tip serves the v2 front end through compose. The README, demo and report all depend on this. [T159](T159-submit.md) already says the candidate must name which web app Compose serves.

**Do:**
1. Name the submission tip (v2-final, or 6.4 + the 25 routes only v2-final has: see the refreshed WIRED-314 report) and merge the latest 6.4 into it so `tts` is included.
2. Add a Dockerfile and compose service that builds `frontend/` (v2 riffs) and make it the web service; drop or demote `prototype/web`.
3. Replace the stale "prototype 1.1" wording and the `funda-p1` project name in the root compose, the api Dockerfile header and any README.
4. Say in a note here which web app Compose serves and its commit.

**Done when:**
- `docker compose up` at the repo root, no arguments, starts the Plux front end (frontend/) against the backend, with no "prototype 1/1.1" text in compose files or Dockerfile headers.
- A note names the tip and commit. The end-term README, demo and report can then cite it.

**Deadline:** before the 22:00 window on 5 Dec, so the demo can be recorded on it.

**Note 2026-12-05 (tech-pm):** filed after three helpers (README, demo, report) hit this independently; they leave a TODO until it lands.

**Note 2026-12-05 (tech-pm):** re-checked on v2-final eeb15e4e: still unchanged (web builds prototype/web, frontend/ has no Dockerfile, root compose says 1.1/funda-p1). Also: the end-term guidelines require linux/arm64 (8 cores, 32 GB, no GPU, images under 5 GB, seed data about 2 GB); PS 6.1 says amd64. Please check every base image has an arm64 build and the compose builds on arm64.
