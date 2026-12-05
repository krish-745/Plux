---
name: decide
description: Make a decision yourself, grounded in evidence. An Opus session runs 2-3 Haiku readers (PRD v2, other branches and tickets, the code), then decides and logs it. Use whenever work hits an open question, instead of escalating to a lead.
---

# Decide, grounded

An Opus session owns its decisions (product lead, 5 Dec). Don't hand a question to the tech lead or the product lead, and don't ask the person to pick. Ground the call, make it, log it, keep building.

## 1. Ground it (2-3 Haiku readers, in parallel)

Launch read-only subagents with `model: haiku` (Explore), one question each, each returning conclusions with `path:line` refs, ≤ 300 words:

1. **PRD v2:** what `docs/prd_v2/` (on `origin/main`) says about this; quote the rule and its ID. Include `10-decisions-and-questions.md` and `10b-*` overrides.
2. **Other branches and the team:** related work on other branches (`git for-each-ref --sort=-committerdate refs/remotes`), tickets in `ops/tasks/`, decisions in `ops/decisions/`, `ops/status.md`. Who already built or decided something close?
3. **The code:** what the code on the integration base does today (the base named in `ops/branches.md`). Optional when 1 and 2 settle it.

Recall first: `entire brain recall "<question>" --json`.

## 2. Decide

- An existing rule (PRD line, dated decision, tech lead's config like `04g` call types) wins: follow it.
- Where nothing decides it, pick the option the evidence favours, or the simpler one when it's even.
- Never contradict `docs/PS.md`. Never cut a feature the product lead asked for.

## 3. Log it

One line where the work lives: the build's `DECISIONS.md`, or a `ops/decisions/Dxxx-*.md` file for anything that outlives the build. Format: `decision | evidence refs | why`. When it changes a PRD line, note the PRD part to update.

## 4. Report

Tell the person what you decided in one or two plain sentences, with the evidence ref at the end. Don't ask them to confirm.
