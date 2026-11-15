---
id: T027
type: task
owner: tech-pm
status: open
stream: 2
feeds: [1, 4, 5, 6, 7]
assigned_by: tech-pm
links: [T022, T023, T024, T025, T026]
updated: 2026-11-15
---
# T027: Review prototype 1 against the PS, requirement by requirement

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
