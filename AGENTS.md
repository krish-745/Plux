<!-- entire-agent:begin -->
Read .entire/agent-guide.md for this repository's workflow, source inspection, and verification guidance.
@.entire/agent-guide.md
<!-- entire-agent:end -->

## Team rules (Codex reads this file, not CLAUDE.md)

- **No Docker while we build** (tech lead, 5 Dec): follow `docs/dev-setup.md`. Never run `docker`, `docker compose` or an image build unless the task says "image check" or "release". Local Postgres 16 + pgvector, your own test database, `LLM_FAKE=1`, at most 2 test files per run. Keep `prototype/api/Dockerfile`, `requirements.lock` and `compose.yaml` true; write "image not built" in the commit message when you can't check.
- **Read `CLAUDE.md` first.** Every rule there applies to you: streams, never-list, anonymity, handles only, no outbound calls besides the LLM through LiteLLM.
- **The target is PRD v2** (`docs/prd_v2/` on `origin/main`). Prototype 1.1 (`wbs/2.5-prototype-1-1`, `prototype/`) is frozen history. Read it to port logic; never build on it. Ignore any date, limit or plan you find only in old prototype docs or old tickets.
- **The base is named in `ops/branches.md` on `origin/main`** (the integration base plus every live branch per stream). Fetch first. Branch from that base, never from another agent's branch.
- **Branches are `wbs/<stream>.<package>-<slug>`** (D007), owned by the stream in `ops/streams.yaml`. Never name a branch `codex/...`. Run `scripts/base-check.sh` before your first commit and before every push. `scripts/install-hooks.sh` (once per clone) makes `git push` run it for you.
- **Tickets and decisions live on `origin/main`** (`ops/tasks/`, `ops/decisions/`, `docs/prd_v2/10-decisions-and-questions.md`). The tech lead's decisions win over any ticket line. Never invent a limit, a date or a decision. If a ticket and a decision disagree, flag it in your handoff and follow the decision.
- **Leave a handoff** in `ops/handoffs/` with the base SHA, branch, commits and what's unverified.

## Engineering in Codex

- Read `.claude/skills/engineering/SKILL.md` before planning, implementing, debugging, or reviewing engineering changes. Follow its references when they apply.
- Use native Codex subagents for independent exploration, test triage, implementation, and review. Keep one agent responsible for integrating changes and running focused verification.
- In a `cliproxy` session, use the native `luna` subagent for bounded research synthesis, repository reads, and second opinions. Give Luna the relevant files or source material and verify the findings in the main chat. In other sessions, use the existing native agents without assuming the Luna model is available.
