---
id: T282
type: task
owner: tech-lead
status: open
stream: 6
approver: product-lead
plan: []
links: []
assigned_by: product-lead
updated: 2026-12-05
---
# T282: Plux's generated lines follow the copy-voice bar

**Why:** the frontend's fixed strings are being audited against the `copy-voice` skill, the house bar measured on Duolingo's in-app copy (`frontend/copy-audit/TODO.md` on `wbs/1.11-prd-v2-build`). Most of what a student reads from Plux, though, comes from the model at runtime: dock replies, Board reactions, plan-change notes and voice turns (`/api/professor/turn`). If the agent doesn't write to the same bar, the screens and Plux will sound like two different products.

**The bar** (don't restate it, load it): `.claude/skills/copy-voice/SKILL.md`, plus `docs/prd_v2/research/05b_copy_voice.md` §8.2 (tone by moment) and §8.4 (rules). In short: tiny and literal, the student's own numbers, fact, rule, verb, at most two clauses, and every line ends on a next move. No guilt, no fake urgency, no "Oops", no "Shall I", no em dashes. "Check" means a quiz. Plux is "it", and says "I" only for a change the student didn't ask for.

## Do

1. Put the bar into the agent's system prompt (stream 6, `professor/*` and `prompts/*`, or wherever the turn prompt is built today, such as `prototype/api/context.py`). Point the prompt at the rules and add a few examples from the skill's deck. Don't paste the whole doc.
2. Tell the model the moment for each turn (celebration, miss, plan, error and so on, per §8.2), so tone and length follow it.
3. Run every generated Plux line through `scripts/copy-lint.py` (it imports as a module: `check(item)` returns errors and warnings). A line that fails gets one retry, then falls back to a fixed template. This runs on our side with no extra outbound call (PS §5).

## Done when

- An eval in `evals/` replays at least 30 professor turns across the moments with `LLM_FAKE=1` and a real model. Every reply passes `copy-lint`, with zero errors.
- A blind `fresh-eyes` score (the skill's Score section) on 20 real-model replies averages 10 or more out of 12, with no 0 on Tone fit or Honest.
- The eval runs in CI next to `evals/voice`.

## Known gap to fix first

`copy-lint` bans "I" and "me" in every button. That's wrong for the reply chips a student taps ("Just show me", "I'm ready"). The frontend audit hit this repeatedly. If the agent generates suggested replies, add a `student` moment to the lint that allows first person, and ask the product lead to confirm.
