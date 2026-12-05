---
name: claudex-engineering
description: Engineering-first router for Claudex sessions in Funda. Use automatically for natural-language requests to plan migrations, debug failures, investigate root causes, review security, design verification, simplify code without behavior changes, assess architecture, improve performance, resolve integration issues, or implement and verify code. Do not use for visual or product-design work.
---

# Claudex engineering

Read `.claude/skills/engineering/SKILL.md` first. It remains the project’s primary engineering contract; this skill only routes the task to a focused procedure.

## Route once

Do not stack overlapping lifecycle routers.

- **Ambiguous or large request:** read `.claude/skills/sharpen/SKILL.md`, then produce the existing engineering five-line plan.
- **Bug or failing integration:** reproduce first, minimize the failing case, identify the violated invariant, then fix the root cause and rerun the narrow check plus the nearest regression suite.
- **Architecture or migration:** map ownership and boundaries, offer two viable shapes with costs, check blast radius, and escalate the decision as required by `/engineering`.
- **Security review:** invoke the built-in `security-review` skill when available; otherwise trace trust boundaries, untrusted inputs, secrets, authorization, egress, and failure modes manually.
- **Simplification:** invoke the built-in `simplify` skill when available; preserve behavior and verify with existing tests.
- **Performance:** establish a baseline, confirm the measured work actually runs, alternate baseline/candidate measurements, check correctness, and report uncertainty. Never claim a speedup from one noisy run.
- **Verification strategy:** start with deterministic checks, then integration tests, then evals. Define the failure each check catches and the evidence needed to trust it.
- **Merge conflict:** understand both intents before editing; resolve semantically, then run checks for both sides.
- **Research or domain modeling:** inspect existing code and docs before proposing abstractions. Keep one owner for each state transition and make invalid states difficult to represent.

## pstack ideas retained deliberately

The useful focused ideas are blast-radius analysis and benchmark discipline. The full pstack router, multi-model arena, autonomous shipping, and transcript automation are intentionally not installed because they overlap Funda’s workflow and widen permissions.

## Finish

Review the diff yourself, run the smallest meaningful checks, then the relevant broader check. Report what passed, what failed, and what was not run. Keep product and design decisions routed to their existing skills.
