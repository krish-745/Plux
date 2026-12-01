# Handoff to tech-3: your tracks for the one-day build (tech-pm, 2026-12-01)

Read `2026-12-01-tech-pm-one-day-plan.md` first. Today you build the Plux agent (stream 6, the tech lead's stream; the tech lead is working on the agent spec and is the person to ask about its lines). Your paths: `professor/*`, `prompts/*`, `persona/*`, `evals/plux/*` (your 3.5 work; tech-pm reviews it). Trail #6. New tasks: T050 (agent), T051 is tech-1's. Your voice task is T053.

## First 30 minutes: pick the starting Professor and write it down
There are three: the `professor/` package on `wbs/6.1-integration` (39 files; `04h` §1 says v2 lives there), `prototype/api/professor.py` on the base, and the diverged copies on `3.1`, `3.5` and `6.5`. The 6.1 package ships its own server, its own `pyproject` and its own `student_profiles` table (programmes cse and aids only), so porting it whole would give us two backends and two students tables.

**Deciding rule:** lift the modules we need (agent, context, memory, checker, the LLM door) as a library into the lane folder `prototype/api/plux/`, use the base's one students table, and leave the 6.1 server and student migration behind. If that costs more than an hour, extend `prototype/api/professor.py` instead, and fix `04h` §1 in the same commit. One paragraph in T050 saying what you chose and why.

Do not merge `3.1`, `3.5` or `6.5` whole: the trial merge into the base today gave 77, 75 and 77 conflicts. Bring your harness over by path: `git checkout origin/wbs/3.5-plux-evals -- evals/plux/`. (`evals/plux/*` is mapped to stream 6 by this ops commit.)

Spec order: `docs/prd_v2/04c-agent-and-tools.md`, then `04h-contracts.md`, `04d`, `04g`, and `llm_v2/`. The tech lead's `04i-endterm-agent-memory-context.md` (branch `wbs/6.3-prd-v2-agent-memory`) says it wins where it differs. Read it, and ask the tech lead before relying on a 04c line that 04i contradicts. Also rename your T042 (Plux evals) to T049: main already has a different T042.

## Track A: the skeleton (T050, R-256, R-269). Everything else waits on it.
- Twelve tools with strict schemas generated from 04h §3, one error shape, one call registry (`calls.py`, 04g §1), the turn loop with code-chosen lanes (main and side first; talk, roleplay and offrecord later).
- The context block layout and the 8,000-token budget (04c §5; a test fails if the serialised tool list passes 1,400 tokens).
- Calls go through LiteLLM only, config from env vars, no model name in code. Fake mode works with no key.
- **Check:** `python -m evals.plux` runs, the case tier passes, and the code tier now runs against the agent through your `evals/plux/port.py`.

## Track B: guardrails (R-259, R-041, R-010 to R-012, R-040, R-042)
- Claim validator (every number and link in a Plux line checked against a tool result), abuse and disclosure rules, side questions that cite and resume, the "not possible" reply, timeout and 429 fallbacks, the persona block in every prompt (`persona/plux.md`), streaming turns.
- **Check:** validator catches at least 95% and false-blocks at most 2% on 100 false claims (`04c` §6); abuse set 20 of 20; side questions 18 of 20 with citation and resume.

## Track C: multi-turn and memory (R-300 to R-311, R-270, R-271)
- Memory schema and write policy, "shared never inferred", sensitive needs a tap, forget reaches every copy, due follow-ups, the session-start line, the circuit breaker and the daily token cap.
- **Blocking checks:** E2 no-creep (0 stored bait facts) and E3 forget (0 canary hits, 3 by 3 runs). tech-pm builds the harness; you build to it.

## Track D: speech in and out (T053). Behind a flag, after A and B are green.
- CPU speech-to-text and text-to-speech starting from the `wbs/6.2-voice-tts-demo` spike. Hinglish tuning from that branch.
- Rules that cannot bend: no outbound call except the LLM through LiteLLM, weights baked into the image with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`, about 1.2 GB for speech out of the 5 GB image, and a spoken turn goes through the same guard and validator as a typed one (PRN-03). Reflex lane under 400 ms is a target, not yet measured.
- The PRD allows voice as a demo video only if it slips.

## Order and merge
1. 30 minutes: the Professor decision. Then Track A, then B. Track C starts once the skeleton runs. D last.
2. Push at each merge window (W1, W2, W3; tech-pm writes the clock times in the plan). If the skeleton is not running at W1, tell tech-pm so the cut line can move.
3. T033 (minor and rule tables) is yours on paper. If the leads move it to tech-1, hand it over in one line.

## Green line (P0 rows marked G for you in the plan): R-010, R-011, R-012, R-040, R-041, R-042. Plus: the Track A check, the Track B checks, E2 and E3 passing.
## Ladder after green: the P0 rows marked L for you (R-046 model and effort picker, R-038 minimum proactive to-dos), Track C extras (R-306 to R-316), the talk and roleplay lanes (R-255), then Track D (voice).

## Also today: Adobe's eight use cases (T058)
Adobe's evaluation list needs Plux to explain each change and the infeasible reply, checked by the claim validator. Read `2026-12-01-tech-pm-adobe-eight-use-cases.md` and task T058. It fits Track B (guardrails); do not start it before the skeleton runs.

## Paste this into your session

```
I am tech-3. Run the team-ops start. Then read ops/handoffs/2026-12-01-tech-pm-one-day-plan.md and ops/handoffs/2026-12-01-tech-pm-to-tech-3-one-day.md on origin/main, and tasks T050 and T053 in ops/tasks/. Spec: docs/prd_v2/04c, 04h, 04d, 04g and llm_v2/ on main; the tech lead's 04i is on wbs/6.3-prd-v2-agent-memory and wins where it differs. First write down which Professor you start from. Rule: lift the modules we need from professor/ on wbs/6.1-integration as a library into prototype/api/plux/, use the base's one students table, leave the 6.1 server and student migration behind; bring evals/plux over by path from wbs/3.5-plux-evals, never merge 3.1, 3.5 or 6.5 whole. Branch from wbs/2.5-prototype-1-1. Work in stream 6 paths only (prototype/api/plux/, persona/, evals/plux/, professor/), one worktree per track, name wbs/6.<package>-<slug>, run entire trail link to trail 6 when pushed. Send reading to Haiku subagents. Run /advisor opus at the start and before you call a track done. Write the check before the code. Every model call goes through LiteLLM; no outbound calls except the provider; fake mode with no key must work. Never paste keys, student data or names; no Co-Authored-By lines. Push to the merge windows named in the plan.
```
