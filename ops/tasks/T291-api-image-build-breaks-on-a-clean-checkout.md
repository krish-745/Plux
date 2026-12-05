---
id: T291
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
links: [T288, T159, T157]
assigned_by: tech-pm
updated: 2026-12-05
---
# T291: `docker compose build api` fails on a clean checkout of v2-final (submission blocker)

**Why:** A fresh `git archive origin/v2-final` (tip dd157ed5, 5 Dec) run with `docker compose -f prototype/compose.yaml build api` fails: `failed to compute cache key ... not found` for 5 paths. Cause: `prototype/api/Dockerfile.dockerignore` is an allowlist (ignore all, then `!` re-includes) and does not re-include paths the Dockerfile COPYs (lines 29, 40, 42, 43, 44). The files are tracked; Docker never sees them. A judge's `docker compose up` would fail the same way.

**Fix (tested on a scratch copy, see note):** append to `prototype/api/Dockerfile.dockerignore`:
```
!bank/scripts/design_ranges/**
!bank/scripts/flows/first_version/**
!bank/scripts/flows/first_version_briefs.json
!bank/scripts/framing_cases/**
!seed/dated/**
```
Then check the image still stays under 5 GB and the other services (web, tts, voice) build the same way on a clean export.

**Done when:**
- `docker compose build` and `docker compose up` succeed from a clean `git archive` of the submission tip, with no arguments.
- A note names the commit and the build result.

**Deadline:** before the 22:00 window on 5 Dec; every end-term deliverable needs a working build.

**Note 2026-12-05 (tech-pm):** found by the end-term report helper, reproduced from a clean export. Fix verification result is added below when the rebuild finishes.

**Note 2026-12-05 (tech-pm), fix NOT yet verified:** the first clean build showed the 5 missing-path errors above. Re-runs with the patch stopped earlier, at step 7, on a local Docker snapshot error ("failed to stat active key ... snapshot not found", also after a build-cache prune), so this PC never reached the COPY steps. Please test the patch on a healthy Docker (ideally arm64).

**Note 2026-12-05 (tech-pm):** a second helper found a 6th path missing on v2-final bcd347c7: `seed/rules` (also COPYed, not in the allowlist). Add `!seed/rules/**` to the patch above. Note both helpers ran on the same PC whose Docker fails at step 3-7 with a snapshot error, so the patched build is still untested anywhere.

**Note 2026-12-05 (tech-pm), VERIFIED:** after a Docker Desktop restart, a helper built the api image from latest v2-final with the six allow lines applied locally (design_ranges, first_version, first_version_briefs.json, framing_cases, seed/dated, seed/rules): it builds. Without them it fails. Second finding: the built image lacks `seed/academic_calendar.csv` (the seed test needed it mounted): add it to the allowlist and the Dockerfile COPY too. In the container `test_seed_profiles` seed count 169 passes; the test then fails at its C026 /today "restart" key check, which is not profile code.
