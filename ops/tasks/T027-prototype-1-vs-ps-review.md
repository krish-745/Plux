---
id: T027
type: task
owner: tech-pm
status: superseded
superseded_by: []
stream: 2
feeds: [1, 4, 5, 6, 7]
assigned_by: tech-pm
links: [T022, T023, T024, T025, T026]
updated: 2026-11-16
---
# T027: Review prototype 1 against the PS, requirement by requirement

> **Retired on 2 Dec 2026.** Kept for history; the PRD v2 ticket set (T100+) and the tech lead's plan on the base replace it.

**What:** run prototype 1 yourself and check it against what `docs/PS.md` asks of the final product. For each requirement, decide by using the app, the API, the database and the repo: is it **met**, **partly met** or **not met**, and what is the evidence.

Scope, in order:
1. **Section 6, deliverable 1 (working prototype):** single-command start, image size, `.env.example` with the tested model, no secrets, seed data as plain files, reset, admin page or API to view and edit profiles, scores and course data, bundled database viewer, edits reprocessed, no other network calls, README, demo video.
2. **Journey (section 6):** Assess, Personalise, Learn, Practise, Adapt, Demonstrate Mastery, for two or three dissimilar goals.
3. **Section 2.2 to 2.5:** profile and evidence reliability, constraints and plan validity, nothing already mastered, active practice, continuous assessment signals, goal change, interest versus evidence, "completed" versus "proficient", explanations, multi-turn chat, side questions, memory across sessions.
4. **Section 5:** LiteLLM only, env vars, LLM versus code split, context per call.
5. **Section 7:** the seven rubric rows, using `docs/ps-checklist.md` for the small asks. Include latency, cost, timeouts and rate limits, off-topic and injection handling, re-run consistency.
6. **Section 4:** profile coverage (the prototype shows 3 students; the PS asks for 50 to 100 or more).

**Output:** one file, `ops/insights/I-5xx-prototype-1-vs-ps.md`, with a table: PS line | requirement | status (met, partly, not met) | what you saw (the exact call, screen or file) | gap and who owns the fix (stream). Then a short ranked list of the gaps that cost the most rubric marks, each with a proposed task. List cuts with their cost; do not cut anything silently. Hand tasks to owners through task files (D007), not by editing their paths.

**Rules for the review:** check by doing, not by reading the docs. Where you could not test something, mark it "not tested" and say why. Back up or reset the prototype state first (`sh prototype/up.sh reset`), since goal changes and the Professor chat change the three demo students.

**Done when** the insight file is on main and the product lead and tech lead have each read it.

## Notes

- 2026-11-15 (tech-pm): self-assigned, authority from both leads. Do after T023.
- 2026-11-16 (tech-pm): split into three passes by who can check.
  - **Part 1, agent checks alone:** `docker compose up` from clean, amd64, no GPU, images under 5 GB, `.env.example` vars, no secrets in images or history, env var switches the model, seed files loaded at start, reset restores, admin API edits profile, score and course, Adminer, edit triggers reprocessing, egress shows only the provider, all LLM calls through LiteLLM, README run steps and data guide, video 3 to 5 min, profile count, every plan passes the verifier, re-run gives the same plan, latency and timeouts.
  - **Part 2, agent gathers evidence, tech-pm confirms:** the six journey steps for 2 to 3 dissimilar goals, sensible adaptation, mastered not re-taught and completed vs proficient on screen, interest vs evidence and goal change, explanation quality, multi-turn chat, side questions and memory, off-topic and injection replies, cost per session, LLM vs code split and context per call, video covers the journey, product screens (incl. phone width), data and KB write-up, technical write-up.
  - **Part 3, people judge (open items for the leads):** student feel, demo persuasiveness, survey truth and summary (no agent reads raw responses), institute data accuracy, product rationale, design choices, rubric judgement rows, trust in explanations.
  - Next: back up and reset demo state, run Part 1 and collect Part 2 evidence in the same pass.
- 2026-11-16 (tech-pm): Part 1 and most of Part 2 done in `ops/insights/I-503-prototype-1-vs-ps.md` (54 checks: 28 Yes, 15 Partly, 8 No). Open: browser pass (B3, B6), gap tasks to owners, both leads read it.
