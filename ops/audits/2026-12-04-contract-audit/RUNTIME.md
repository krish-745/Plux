# Runtime proof: PARTIAL (journey 1 only)

Target: `frontend/` on `origin/wbs/3.14-integration`, one backend (LLM_FAKE=1) and one dev server. The helper ran out of time and was stopped, so this is **not** the full three-journey proof.

| Journey | State | Evidence |
|---|---|---|
| J1 onboarding | Partial: run once (plus one explore pass), landed on the consent step | `screenshots/J1-run1-*.png`, `har-summary.json` |
| J2 Today, notebook line, reload | Not run | n/a |
| J3 You/memory, Talk, plan edit | Not run | n/a |

What J1 showed:
- 4 backend calls in the run: `GET /api/onboarding/options`, `POST /api/onboarding`, 2 x `PATCH /api/onboarding/{draft_id}`. All 200. No 4xx or 5xx.
- Failed requests were calls to a dev widget on `localhost:4747` (not running here), not the backend.
- The explore pass made only the `options` call. This matches the static finding that the real `#welcome` screen (`base/OnboardingScreen.tsx`) imports no API and only `/riffs/onboarding/v4` saves.
- Not run twice with identical results, so the reproducibility check is open.

The raw HAR files (about 110 MB) are not in git. Rerun to regenerate: start the backend and `frontend/` from the 3.14 tree, then drive the journeys listed in `WIRED-314.md`.

## Retry on 5 Dec: setup worked, run INVALID

A second attempt got the stack up (node_modules reinstalled offline, `next dev` on port 5247, backend on 8010 from a cloned seeded database in about 20 s) but started the **wrong backend app**: `app.main:app`, which serves only `/health`. Every `/api` call returned 404, so its journey results are not used and its HAR and screenshots are not in git.

To redo it correctly:
1. Backend: `LLM_FAKE=1 uvicorn prototype.api.main:app --port 8010` (the real API is `prototype/api/main.py`; port 8000 is held by Docker here). Clone a seeded database as the template: seeding an empty one takes about 10 minutes.
2. Frontend: `next dev`, open it as `http://localhost:...` (Next dev blocks `127.0.0.1` and the page stays blank), with the `/api` rewrite pointing at 8010.
3. Run J1, J2, J3 twice and compare.

One thing the invalid run still showed, because it does not depend on the backend: a notebook line added on `/riffs/notebook/v1` survived a reload by sitting in browser storage (`riff-notebook-v1`), as the static reading said. Pages also show sample data silently when the API fails.
