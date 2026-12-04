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
