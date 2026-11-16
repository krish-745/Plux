# Handoff: tech-pm, 2026-11-16 (prototype 1.1)

**Changed**
- Branch wbs/2.5-prototype-1-1, pushed (renamed from wbs/2.5-prototype-2). What was planned as prototype 2.0 and 2.1 is now one release, prototype 1.1: onboarding, the check and evals (built), then retrieval and the graph from Postgres (next). Prototype 1.1's onboarding runs end to end on the website.
  - "I'm new" on the home page opens `/start`. It has 8 steps: consent, first name, semester (past cores pre-ticked), goal (plus a sharpen step when needed), what you know, an adaptive check, time, and voice. Then a reveal.
  - The check asks up to 8 questions over at most 4 subjects. Its answers are `diagnostic_quiz` evidence, which never proves a topic on its own.
  - New students are saved in Postgres and survive a restart. Reset removes them. The seed is all 63 synthetic students.
  - A grades-and-limits card on the Plan tab: a failed grade puts the course back into the plan.
  - Maths renders in questions with KaTeX, bundled with the app.
- Verified with a scripted browser walk at phone width in light mode and at desktop width in dark mode: no console errors, no sideways scroll. API tests: 37 pass, 1 skipped.
- Bugs found and fixed on the way:
  - the web proxy dropped PATCH, so no onboarding step could save;
  - the grades card bound every course to one key;
  - Prototype 1's top bar and Today card scrolled sideways on phones.
- One-command eval: `python -m evals.onboarding [--tests] [--upload]`, written to `evals/out/onboarding_results.json`.
  - E2 (every student gets a sound first plan) and E3 (contract tests) pass.
  - E1 fails the plan's bar of at least 20% lower error than no check.
  - A subjects × questions sweep over 63 students and 3 seeds gave a 1.5–4.1% gain; 4 subjects × 8 questions was best. The reasons are in `prototype/api/diagnostic.py`.

**Half-done**
- `evals/onboarding/__main__.py` has an uncommitted, untested edit: it seeds the draft ids so two eval runs ask the same questions. Today, two runs of the same setting differ by a few percent, which is the same size as the gain. Run it twice and compare, then commit.
- The Langfuse upload is not verified. Tailscale is logged out on this laptop, so the team server is unreachable. The SDK is installed only in the session venv; locally, use `pip install .[tracing]`.
- Not done yet:
  - the local `compose.langfuse.yaml` fallback;
  - the Adminer profile edit that should trigger a re-plan (pg_notify);
  - a fresh-clone Docker build;
  - real-student timing ("about 3 minutes" is still only a target);
  - tasks filed for W1, W5 and W6;
  - a trail finding for tech-2.

**First next time**
- Log in to Tailscale (`tailscale up`). Then confirm the eval repeats, commit it, and run `python -m evals.onboarding --tests --upload`. Check that Datasets → `onboarding-diagnostic` → Runs shows the run.
- Post to trail 5 for tech-2: the check barely moves belief (1–4%). The likely cause, not yet checked, is that 2–3 `diagnostic_quiz` answers have too little weight. The guessing floor and the claim-vs-cohort-mean prior are in the same note.

**Feeds:** 5 (diagnostic numbers and belief weight), 1 (onboarding screens to compare with `frontend/`), 7 (Docker image now ships the student profiles).

Commits on wbs/2.5-prototype-1-1: e8b125e4, 49ac72c0, 205e104c, 3b6e48e5, cb6a4c59 (rename).

Stream 4 check (16 Nov): nothing new on retrieval, RAG or recursive-SQL lookups is pushed on wbs/4.1. Its latest commits are ME questions and notes, and `check_papers.py`. The only recursive SQL is the older `kg_node_courses` view in `kb/migrations/004_graph.sql`.
