# Contract gate (T111): keep scripts/contract-check.sh green in CI

Area: 10-contract-gate-t111. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 7 runtime-and-platform (tech-3); stream 2 truth (tech-pm).

`scripts/contract-check.sh` fails (exit 1) on: a new backend operation not in `raw/openapi.json`, a removed one, a frontend call whose path or method has no route, and a dynamic path not in `raw/contract-allow.json` (currently 1 entry). It needs fastapi>=0.110 (system 0.103 fails) and `LLM_FAKE=1`. Wire it into CI. Also make the persistence scenarios below pass or waive them with a reason, and re-run the endpoint proof after each route change. Scope today: `scripts/contract_check.py` scans `prototype/web` (app, lib, components) AND `frontend/src`, but it only recognises `api(`, `useApi(`, `post(`, `del(`, `put(`, `patch(` style helpers (plus two wrapper files in WRAP). The shipped target is `frontend/`, which makes 0 backend calls, so on `frontend/` the gate currently checks nothing; it is effectively guarding the reference UI `prototype/web`. Recommendation (not built): add a `--strict` mode that fails on every `frontend/` screen whose intended route (`raw/intended-wiring.json`) has no backend route in the OpenAPI, and switch it on when wiring starts. Label: intended (frontend/ not wired yet).

## Also

Persistence defects found (file each to the owner of the route):
- POST /api/students/{sid}/blocks/{topic}/answers (practice answers, evidence, replan): [A/edge] FAIL repeat does not double-count evidence :: status 200, rows 8->16
- POST /api/students/{sid}/threads, /api/threads/{tid}/close/compact, /asides/{turn}/save, ~: [A/db] FAIL 4000-char turn stored in full (API accepts 4000) :: stored length 1500; professor.MAX_IN clips input silently to 1500
- POST /api/students/{sid}/speech and /speech/spoken-upto (voice prefs and barge-in marker): [A/edge] FAIL unknown turn id: not reported ok when nothing was updated :: 200 {"ok":true}
- POST /api/students/{sid}/profile, /goal, /reject-course, plan-log put-back and object, cl~: [A/readback] FAIL a GET route returns the profile fields (grades/cgpa/headroom) :: no GET /profile; fields only visible through plan effects and plan-log
- POST /api/students/{sid}/profile, /goal, /reject-course, plan-log put-back and object, cl~: [A/edge] FAIL objection on non-existent version is rejected (no orphan row) :: status 200, orphan p1_plan_meta rows 1
- POST /api/students/{sid}/changes/{version}/feedback and /api/items/{id}/flag: [A/edge] FAIL flag by unknown student rejected (no orphan p1_flags row) :: status 200, orphan p1_flags rows 1
- POST /api/students/{sid}/sessions, /habits/opt-in, /outside/{skill}/check and /check/answ~: [A/edge] FAIL unknown student session rejected (no orphan row) :: status 200; orphan rows 1
- POST /api/students/{sid}/sessions, /habits/opt-in, /outside/{skill}/check and /check/answ~: [A/edge] FAIL unknown student opt-in rejected (no orphan p1_instructions row) :: status 200, orphan rows 1


Done when: `scripts/contract-check.sh` runs in CI on every push and blocks a merge on exit 1; the persistence failures above are fixed or waived in writing; the endpoint-proof and persistence-proof scripts rerun green on the new routes.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.
