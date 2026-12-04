# Runtime proof run 3: environment recovered, backend module wrong, journeys NOT valid

Setup fixes worked: node_modules reinstalled offline (8 s); next dev (Turbopack, port 5247) 200 on first try; template clone funda_all_proof -> funda_runtime_proof OK; backend on 8010 started in ~20 s (LLM_FAKE=1).
Driver: Playwright (global 1.63, headless Chromium) because the Chrome extension was not connected. Use `localhost`, not 127.0.0.1: Next dev blocks 127.0.0.1 origins (allowedDevOrigins) and the page stays blank.

BLOCKER: `uvicorn app.main:app` (repo root) exposes only GET /health (openapi.json has 1 path). The frontend's API (/api/students/..., /api/onboarding) lives in a different app (next.config.ts comment says prototype/api, uvicorn). Every /api call from the UI therefore returned 404. Journeys below ran against that, so they show front-end behaviour with NO backend data only.

Run 1 observations (har-run1.json, screenshots/run1-*.png; HAR in har/run1.har):
- 404s: GET /api/onboarding/options, POST /api/onboarding, /api/students/S028/{today,nudges,proposals,options,memory,model(x2),plan/week,plan/semester,plan/past,plan-log}. Not meaningful as contract findings (backend was wrong app); S028 is a frontend default student id.
- Outside call: browser requests to http://localhost:4747/health and /sessions (Agentation feedback toolbar, dev tool) fail ERR_CONNECTION_REFUSED, console warning "Failed to initialize session". Not a backend path; dev-only overlay.
- J1 onboarding: FAIL (Send to /api/onboarding 404; page then showed a today-like shell for S028 with sample data).
- J2 today: FAIL to click card by my selector (timeout); page renders sample data (cards, "Plux changed 2 things") from fixtures, not the API.
- J2 notebook: line added, survives reload = yes (localStorage key riff-notebook-v1), as expected localStorage only.
- J3 you / plan: pages render sample data; pin/reject, settings and plan edits not driven (time box).
- Run 2: not done.
- GET /api/students was 404 (no student list), so J1 student check impossible.

Next step: find the right ASGI module (grep FastAPI( under prototype/) and rerun same setup; everything else is ready.
Cleanup: all processes killed, funda_runtime_proof dropped, no junction created (node_modules is a real install in funda-o-rt/frontend).
