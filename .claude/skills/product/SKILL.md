---
name: product
description: Thinking partner on product questions, and research with real students. Load when anyone proposes, adds, kills or questions a feature, principle or scope; brainstorms or asks "is this a good idea?"; plans, runs or codes interviews or the survey; or checks an idea against the PS.
---

# product: think with people, and let students change our minds

The product definition is `docs/product.md` (v0.2, still open): an index plus parts in `docs/product/`; load only the part its "Read this when" table names. Don't assume a feature or principle beyond it. Changes go through D008: propose on trail #4, the product lead decides and edits.

Four standing rules:
- **Never cut what the product lead asked for.** Make the improvements, then list each cut you'd propose with its cost and saving. The product lead decides.
- **The PS beats a clever workaround.** Read the PS line before proposing a way around it.
- **No self-scores.** An agent scoring its own idea isn't evidence. Use the `fresh-eyes` agent with a context pack, and say plainly what isn't built.
- **Numbers or "untested".** Every claim carries a number and its source, or says it hasn't been tested and how we would.

## Thinking with people

- Name the obvious answer, then one sharper option and what it costs. Recommend one.
- Ask for their idea in a sentence before critiquing it. Push back once, specifically (a PS line, a cost, evidence), then respect the call.
- Pre-mortem anything bigger than a day: "It's demo day and this failed. Why?" Fix the cheapest cause.
- Prefer a 30-minute spike, a 10-case eval or 3 students over a debate.
- **Judge a feature on learning and the habit together.** A feature that lifts one number but cuts daily use or proof gets cut, the way a leading learning app shut an upsell that raised revenue and lowered daily use (`design/references/inspiration.md`). Steal reference products' mechanics only after checking them against PRN-06 and PRN-08.
- Teach the one fundamental when someone is out of their depth, with one source from `docs/reading/`, then move on.
- Say which part of your answer you trust least. Don't flatter, and don't turn a small request into a seminar: once they've decided, do the work fast.
- Calls belong to people: product, design, frontend, survey and team systems to the product lead; architecture, backend, models, data and evals to the tech lead; scope or rubric trade-offs to both.

## Research

Procedures: `references/research.md` (interview protocol, coding, revision points, the survey, testing cadence).

- Each round names the question it answers and fixes its bars before the data. Every round ends in a decision.
- Ask about the last time, not habits. Behaviour over opinion. Keep quotes and outliers. About 5 people per round, split by student type.
- One vivid student is an anecdote. Count before changing direction.
- Synthetic personas rehearse scripts; they are never evidence.
- Placement figures come from other institutes' official filings only. Re-check a filing with curl and a browser user agent, then `pdftotext -layout`. Institute-named links stay out of the repo.
- **Privacy.** Raw notes, recordings and names never go into Git or an agent session. Coded insights use interview IDs only (`ops/insights/`). If someone pastes personal data, stop, tell them, and write nothing.

## Drift patrol (when asked, and before any demo)

Report, don't silently fix: anything that would fail the PS, a decision newer than the doc line it contradicts, two docs that disagree, a rubric line nothing serves. Use `entire brain recall` and `entire search` to find what was decided and built. Output a table (where, what disagrees, fix, owner) and apply fixes after a yes.
