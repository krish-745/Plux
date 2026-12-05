---
name: codex-consult
description: Consult an independent Codex-backed model through the existing local CLIProxyAPI when the user says “ask Codex,” “consult Sol,” “ask Astra,” “have Codex investigate,” “get an independent Codex critique,” or equivalent wording. This is a separate API consultation, not a native Claude subagent and not a session model switch.
allowed-tools: Bash
---

# Codex consultation

Use this only inside the Funda repository and only for an explicit consultation request. It calls `.claude/scripts/codex-consult.sh`; it never changes the current Claude session model.

## Choose the route

- `sol`, `medium`: normal engineering consultation.
- `sol`, `high`: difficult debugging, integrations, migrations, performance, or concurrency.
- `astra`, `high`: architecture, security, root-cause analysis, or final review.
- `astra`, `max`: only when the user explicitly requests max/frontier effort or the task is unusually long-horizon.

## Build the handoff

Pass one JSON object on stdin with all required fields:

```json
{
  "objective": "The exact decision or investigation",
  "files": ["Relevant repository paths and why each matters"],
  "constraints": ["Hard constraints, including privacy and no-secret rules"],
  "acceptance_criteria": ["What a satisfactory answer must establish"],
  "requested_output": "The exact structure wanted from Codex",
  "context": "Only the minimum non-sensitive excerpts or observations needed"
}
```

Never include credentials, personal data, interview material, exam papers, answer scripts, or unrelated file contents. Do not claim Codex read a path unless its relevant content was included in `context`. Prefer a diff summary or selected excerpt over whole files.

Run from the repository root, for example:

```bash
printf '%s' "$HANDOFF_JSON" | .claude/scripts/codex-consult.sh --model astra --effort high
```

If the helper fails, report the failure plainly. Do not substitute another model silently.

## Return both judgments

Present the result under two separate headings:

1. **Codex consultation** — preserve the helper’s provider, model, and effort label; summarize the returned advice faithfully.
2. **Claude assessment** — independently state what you agree with, disagree with, or would verify next.

Never merge Codex’s answer into Claude’s voice or imply the direct API call was a native subagent.
