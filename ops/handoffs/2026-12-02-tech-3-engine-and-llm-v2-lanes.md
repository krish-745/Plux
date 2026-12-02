# Handoff: tech-2's engine in the prototype, and the LLM v2 lanes (tech-3, 2026-12-02)

For any coding agent picking this up. Read this whole file first, then `CLAUDE.md` and `evals/llmv2/STYLE.md`
(how to talk to the human: plain spoken English, one decision at a time, the cost of each option and your pick).

The human decides everything about product, scope, merges and commits. Ask before every commit. No `Co-Authored-By`
lines. Never push or merge without a yes.

## What this work is

1. **Engine lane.** Tech-2's newer deterministic engine (branch `origin/wbs/5.1-research`, up to `967ccc89`) is
   ported into the app in `prototype/`: the `i502` rules, backlog recovery, prototype 2 (IRT ability + FSRS-6
   memory) as the default engine, its nightly learning jobs, the `start_check` tool, and new student copy.
2. **LLM v2 lanes.** The PRD v2 LLM spec (`docs/prd_v2/llm_v2/llm_v2_{a,b,c}.md` on `origin/main`), built as
   steps 1 to 13, plus the PRD's 12 agent tools (`docs/prd_v2/04c-agent-and-tools.md`, table near line 39).

Plans, for the full reasoning:
- Engine plan: `~/.claude/plans/okay-make-a-plan-merry-lake-of-3c40b060-0b3d-4993-a863-3828a0fb7066.md`
- LLM v2 plan and step texts: `~/.claude/plans/pasted-content-id-390a-answer-resilient-zebra-of-d33251ae-e6a3-4020-99c6-ebdeaf45850f.md`

## Where everything lives

| Lane | Agent and session | Checkout | Branch | State |
| --- | --- | --- | --- | --- |
| Engine | Claude, session `3c40b060-0b3d-4993-a863-3828a0fb7066` (cmux tab "integrate-tech-2-engine-prototype") | `.claude/worktrees/engine-t2` | `wbs/3.1-engine-t2` at `ced201d8` | Done and committed. **Not merged.** |
| Claude-A (LLM v2 lead) | Claude, session `d33251ae-e6a3-4020-99c6-ebdeaf45850f` (tab "Claude-A") | main checkout | `wbs/3.1-kb-ingest` at `6d6fefa9` | Steps 2 to 13 built; waiting on one decision, then the final eval |
| Claude-B | Claude, session `188f67b7-774b-45f5-a4d6-7e6c51928ff6` (tab "Claude-B") | `.claude/worktrees/llm-v2-b` | `wbs/3.1-llm-v2-b` at `b005a296` | Tool screens done; 2 commits **not merged** |
| AG Engine gold | Antigravity (tab "AG Engine gold") | main checkout, writes `evals/engine_p2/` only | none (untracked) | 25 draft rows, S18 fixed; waiting for the human to accept |
| AG Engine copy | Antigravity (tab "AG Engine copy") | main checkout | none | Done; its draft is applied (`docs/drafts/engine-copy.md`) |
| AG Review | Antigravity (tab "AG Review") | main checkout, writes `evals/llmv2/review/` | none | Done: review of the LLM v2 gold rows |

All tabs are in the cmux workspace "LLM Things" (`workspace:1000020000`). Other tabs there ("AG Fix", "AG Pushback",
"Open lesson and open modality", "Fronteir meaning in PRD v2", "PRD v2 ownership and status", "Plux agent W1
status") were opened by the human or Claude-A; check them with `cmux read-screen --surface <ref>` before assuming.

Resume a Claude lane in its own folder: `claude --resume <session id>` (Claude-A in the main checkout, Claude-B in
`.claude/worktrees/llm-v2-b`, the engine lane in `.claude/worktrees/engine-t2`). Open a tab:
`cmux new-surface --type terminal --workspace workspace:1000020000 --command <script>`, then
`cmux rename-tab --workspace workspace:1000020000 --surface <ref> -- "<name>"`.
Antigravity needs a model or it fails with "plan model not specified":
`agy --model gemini-4-neon-high --mode accept-edits --add-dir ~/.claude/skills/humanizer -i "<prompt>"`.
Approving another agent's permission prompts is the human's call, never yours.

## Engine lane: what's on `wbs/3.1-engine-t2`

Commits, oldest first: `8ec190c0` tech-2's engine port, `5e42809e` start_check, `fdd0c7fb` review-rule copy,
`ced201d8` prototype 2 default and CARD-09 hints.

- `experiments/prototype_1_3/`: 2.5's copy of prototype 1, plus tech-2's 5.1 commits since `28f3d3c`, merged three-way
  (i502 preset, per-course wheel-spin, compulsory courses survive a rejection, `x_l1_*.json`, backlog recovery,
  fuzz test). 269 engine tests pass.
- `experiments/prototype_2/` and `engine/{fsrs,personal,review,types}.py`: from 5.1, as they are.
- `prototype/api/mastery_p2.py`: the seam. Under `P1_BELIEF=p2` (now the default) prototype 2 fills mastery,
  Proven and due inside `P1Store._apply`, so live answers, replays, held answers and time-machine copies share one
  path; the SQLite evidence log stays the record. `card09()`: hinted passes never count toward proof. The
  "repeats add nothing" half is off (`P2_CARD09=hints,repeats` turns it on) because with today's question bank it
  cut proven topics from 44 to 3.
- `prototype/api/p2_jobs.py`: nightly calibrate, tune and prior fit as jobs rows; `GET /api/admin/engine`,
  `POST /api/admin/engine/relearn`. Live answers only go to `p2_answer_log`; a World reset clears it.
- `prototype/api/checks.py`: `start_check` (PRD tool 3) with 04e §7's question picker; `TOOL` and `run(ctx, args)`
  for `tools.py`; routes `GET/POST /api/students/{sid}/checks/{id}[/answers]`; table `p1_checks`.
- Defaults: `P1_PRESET=i502`, `P1_BELIEF=p2`; going back is one env setting (`P1_BELIEF=p1`, `P1_PRESET=d017`).
- Evidence: `evals/engine_p2/before_after.py` (63 simulated students x 60 days: old engine 30 proven, 8 wrong
  (27%); prototype 2 44 proven, 7 wrong (16%), 5 vs 22 proven topics planned again, 30 vs 22 stuck).
  `evals/engine_p2/scenarios.py` runs AG Engine gold's rows: 22 of 25 agree (S11 repeats is the known gap;
  S17 unsure; S18 was a row fix, rerun after the human accepts the rows).
- Tests: on the branch, the old engine passes all 827 app tests; prototype 2 passes 825, and the one failure
  (strong beats struggling) passed once the repeats half was turned off (38 affected tests green). A full p2 run
  after `ced201d8` hasn't been done.

## What's left, in order

1. **Claude-A's open question** (its tab): do small numbers in Plux's replies need proof? Its pick: keep the
   exemption and list it as a known gap.
2. **Merge the engine branch** into `wbs/3.1-kb-ingest`, after Claude-A's current work is committed. Expect small
   conflicts in `prototype/api/config.py`, `prototype/compose.yaml` and `prototype/api/main.py`. Before merging,
   the main checkout's untracked `evals/engine_p2/scenarios.jsonl` and `NOTES.md` are AG's and identical in kind
   to the worktree copies; don't commit the worktree copies.
3. **Register `start_check`** in `tools.py` (Claude-A's file): one line with `checks.TOOL` and `checks.run`; ctx
   needs `.w` and `.sid`. Keep the tool list under 1,400 tokens (step 10's check).
4. **Merge Claude-B's two commits** (`3ce69ba5` check screen, `b005a296` tool cards and lesson screen).
5. **Copy pass** on Claude-B's new lines: open an Antigravity tab on `prototype/api/v2tools/COPY_TODO.md` (strings
   in `prototype/web/lib/tool-copy.ts`), same method as `docs/drafts/engine-copy.md`. Then apply after the human
   accepts.
6. **Full test run** on the merged branch: `P1_TEST_DB=funda_test_<name> PYTHONPATH=. uv run --no-project -p 3.12
   --with-requirements prototype/api/requirements.lock --with pytest python -m pytest prototype/api/tests`
   (about 45 minutes; use your own `P1_TEST_DB` so lanes don't collide), and `npx tsc --noEmit` in
   `prototype/web`.
7. **Final LLM v2 eval run** (Claude-A's last step): three passes, report pass rates, first-sentence latency and
   tokens per call type.
8. **Human decisions still open:** accept AG Engine gold's 25 rows; a handoff note to tech-2 (we wired prototype
   2 under prototype 1's loop, which their `experiments/prototype_2/ONBOARDING.md` §0 says they had pulled back
   from); optional tech-2 designs (adaptive question picking, a reserved revision share; the share needs the
   leads); the "back from a review" label on the You page (needs an API field).

## Gotchas that cost time

- **A dropped World switches forgetting off for the whole process.** Each World installs belief V7 with a generator
  context manager; when an old World is garbage-collected its cleanup restores the no-forgetting functions. Close
  the old World's `_stack` before swapping worlds (see `swap_back` in `prototype/api/tests/test_p2_seam.py`).
- **Prototype 2's mastery never falls with forgetting** (only its uncertainty and FSRS recall do). The strength bar
  uses `mastery_p2.faded()`, toward the same 0.30 floor as V7.
- **Proof depends on each topic's typical question difficulty** (`b_ref`, the median of its questions). The same
  answers can prove one topic and not another.
- **The `funda-p13` stack** (db on :5433) was stopped once mid-run by someone else. If tests fail with
  `AdminShutdown` or connection errors, check `docker ps` before reading the failures.
- **The main checkout has two files staged that no lane here staged:** `experiments/prototype_1/ordinance.py` and
  `rules.py`. Ask the human before committing in the main checkout.
- Memory notes for Claude sessions: this repo's folder under `~/.claude/projects/<repo>/memory/`
  (`tech2-engine-integration.md`, `claude-antigravity-split.md`, `spoken-humanized-replies.md`).
