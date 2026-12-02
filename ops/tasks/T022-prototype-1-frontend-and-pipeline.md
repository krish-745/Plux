---
id: T022
type: task
owner: tech-pm
status: superseded
superseded_by: [T113]
stream: 2
feeds: [1, 5, 6, 7]
assigned_by: tech-2
links: [T020, D017, D009, T021]
updated: 2026-11-14
---
# T022: Prototype 1: a new front end on the updated pipeline, through the LLM wrapper

> **Superseded on 2 Dec 2026 by [T113](T113-land-the-frontend-on-main.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**What:** build prototype 1 end to end. A student opens a new front end, sees their semester plan and this week's plan, answers questions, and watches the plan change with a plain-words explanation.

- **Pipeline to use:** the updated `experiments/prototype_1` on `wbs/5.1-research` (commit `28f3d3c`). Read `experiments/prototype_1/PROTOTYPE_FULL.md` first: sections 17 to 21 say what is switchable, what was measured and what is not built. Run it with `--preset d017` (`settings.use("d017")`): the D017 proof rule, wheel-spin, the review ladder and one re-plan per block.
- **Front end:** a new one, written for this task. Do **not** reuse the front end that is already in the repo or on `wbs/1.1-ui-prototype`. Load the `design` and `ui-craft` skills before writing screens or copy.
- **Back end seam:** a thin API over `Buddy` (`orchestrator.py`): first plan, the week, "submit answers for one topic" (`process_events`), the explanation, the semester plan. Keep the pipeline's own code unchanged unless a test needs it; file a task to tech-2 for any change in `experiments/prototype_1`.
- **LLM:** every model call goes through the app's wrapper (`app/llm/client.py`, LiteLLM, env vars only). `experiments/prototype_1/llm_openrouter.py` was a stand-in for the 14 Nov runs; replace its use with the wrapper. Keep the explanation checks in `narrate.py` (course codes, topic ids, numbers) and the template fallback.
- **Scope of the demo:** CSE students only (the pipeline plans other branches with CSE rules, which is wrong). Three students, one simulated semester, as in the MVP definition (`docs/product.md` 10.2).

**Why:** the pipeline now runs end to end with a live model (3 students, 4 weeks, 224 explanations in about 4 minutes). Nothing a person can use sits on top of it yet, and the PS needs a working prototype (`docs/PS.md` section 6).

**Rules that bind (CLAUDE.md, PS section 5):**
- The only outbound call is the LLM provider through LiteLLM; a test must show it. Keys stay in `.env`, never committed, never pasted into a session.
- No student names, roll numbers or institute names in anything that ships; `scripts/anonymity-check.sh` must pass.
- Judge-facing copy gets a `/humanizer` pass.

**Streams touched (D007):** the front end is stream 1 (product-lead), `app/llm` is stream 6 (tech-lead), `app/*` is stream 7. Work on your own `wbs/` branch and tell those owners in a note on this task before you change their paths.

**Known gaps to design around, not hide:**
- The proof rule runs per topic, not per card as D017 measured. In 4 weeks only 1 of 138 assessed topics was proven. Show what the student sees honestly, and raise it with both leads.
- 932 of 1,587 topics have no question, so they cannot be checked or proven.
- 8 of 218 model explanations were rejected by the number check and fell back to the template; nobody has read all of them for tone.
- Only two of seven goals have topic maps.

**Done when:** one command starts the back end and the new front end. A person can pick a CSE student, see the plan, answer a week's questions, and see the next plan with its explanation. The explanations come through `app/llm`. `pytest experiments engine tests` passes except stream 4's three known graph failures, and the egress test and `scripts/anonymity-check.sh` pass. Write the run steps and a screenshot or short walk-through in `ops/insights/`.
