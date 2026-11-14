# 2026-11-14 tech-pm: AI-native blueprint

## What changed
- Wrote `docs/blueprint/ai-native-blueprint.md`: a first-principles proposal for
  how Funda uses LiteLLM and agentic patterns. Limits come only from the PS and
  the Adobe doubt-session notes. It is a proposal, not agreed.
- It is not committed, by request. It sits untracked on tech-pm's laptop on
  `wbs/2.2-harness`. Ask tech-pm for the file.

## Half-done
- The blueprint needs a read by both leads before it goes anywhere (it touches
  streams other than tech-pm's).
- Not checked: LiteLLM 1.108.1 against the 2026 security advisories. No version
  is recommended for pinning yet.
- The file is 35 KB; the size check warns above 20 KB.
- Earlier uncommitted work in `evals/` on that branch was not touched this session.

## Do first next time
1. Leads read section 1 (position), 2.2 (where the PS and the doubt notes
   disagree) and 8 (build order), then say what to turn into tasks.
2. Check the LiteLLM pin against the advisory page.
3. Raise the open questions in section 10 with Adobe, embeddings and
   LLM-in-grading first.

## Feeds
- Backend / gateway: two LiteLLM clients to merge; LiteLLM makes outbound calls
  of its own that are not all switched off (blueprint 5.4).
- KB: in-process fastembed may not fit PS section 5 (blueprint 5.3).
- Frontend: screens become cards the chat can place (blueprint 4.5).
- Evals: six proposed checks (blueprint 7).

## Check proposed
- Run the egress test once per provider family (OpenAI, Claude, Llama or Cohere
  model names) against a fake provider, so a new LiteLLM leak fails CI. Not yet
  filed as a task.
