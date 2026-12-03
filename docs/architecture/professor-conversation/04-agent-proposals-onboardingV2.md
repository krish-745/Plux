# Part 4 (v2): the tool loop, plan changes, the change log, the onboarding guide, and speaking unprompted

Version 2, 2026-11-19. It keeps v1's sections 4.1 to 4.6 (v1 is in commit `2fad628`), adds §4.7 and a build order (§4.8), moves two new features to part 8, and changes two things in v1:

- **New.** §4.7 decides when a plan change needs the student's approval, keeps a log of every plan change, and lets the student put a change back. Part 8 (`08-reading-panel-and-genui.md`) adds a reading panel for references, generative UI ideas, and a check that GPT-5.x through OpenRouter can carry them.
- **Changed from v1.** §4.1 gains three rules (ask vs undo, approval fatigue, forward reverts) and folds "keep failed tool results" into the executor rules. §4.2 adds `source` to the `show` tool and gates the loop on the capability fix in part 8 §8.2.3; without that fix the loop and part 2's context budget both switch off with the only models we may use. §4.3 adds `control`, `surprise` and the `revert` kind to `p1_proposals`, an apply-with-Undo step, and two more scenarios (12, not 10); step 6's "no undo route" is replaced by §4.7. §4.5's plan-change nudge is limited to 1 per session (v1: 1 per version), grouping the changes since the last one. §4.6 gains four rows.

Evidence tags are defined in part 1. **[research]** marks a finding from this round's reading agents that they opened at the source; the agents' notes are kept outside the repo.

## 4.1 What 2026 practice says, reduced to rules for this product

| Rule | Source [docs] | Where it shows up here |
| --- | --- | --- |
| One loop plus code. Helper agents only for isolated read-only work | cognition.com/blog/dont-build-multi-agents; anthropic.com/engineering/multi-agent-research-system | One Professor, no sub-agents. An aside is a second call, not a second agent |
| Validation, permissions, dates and scheduling stay in code | anthropic.com/engineering/building-effective-agents; D009 §5 | Tools return facts; the model never computes a plan |
| A fixed tool list; block in the executor instead of removing a tool | manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus | The same 7 definitions on every call; `tools.allowed()` refuses in code |
| Few tools, each doing a whole job, with errors the model can act on | anthropic.com/engineering/writing-tools-for-agents | 7 tools, capped results, error strings that say what to do next |
| An agent that reads untrusted text and holds private data must not also act | ai.meta.com/blog/practical-ai-agent-security ("rule of two") | Untrusted turns lose every non-read tool |
| Propose, show the difference, apply on a yes | Vercel AI SDK approval state; AG-UI events | `p1_proposals` and the Change card |
| Ask only where undo cannot help; otherwise act, show it, and offer undo | Raskin, "Never use a warning when you mean undo" (alistapart.com/article/neveruseawarning); NN/g "Confirmation dialogs can prevent user errors, if not overused" (nngroup.com/articles/confirmation-dialog) [research] | §4.7 |
| Approval prompts get approved without reading when they are routine | Anthropic's auto-mode post reports 93% of manual prompts accepted (anthropic.com/engineering/claude-code-auto-mode) [research] | §4.7 asks only when the change would surprise the student |
| A revert is a new forward change, never a history rewrite | GitHub's revert-as-new-PR; event sourcing's compensating events (learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing) [docs, seen in search results only] | §4.7.4 |
| Typed cards over generated code | developers.googleblog.com/introducing-a2ui-an-open-project-for-agent-driven-interfaces | part 8 §8.2; PROF-03 |
| Default to silence; a small budget of unprompted lines | blog.langchain.com/introducing-ambient-agents | §4.5; PROF-11 |
| Help that hands over answers lowers later scores | Bastani et al., PNAS 2025 | The hint ladder stays in code (part 3 §3.9) |

No UI protocol or agent SDK is adopted. AG-UI, the Vercel AI SDK and assistant-ui each bring an event model and a client runtime; the dock is one component with one stream, which part 2's four-event stream covers. We borrow their names for approval states. Look again if a second client appears.

## 4.2 A bounded tool loop

A has a loop (7 tools, up to 4 rounds, sequential, falls back to the code-led flow on model failure) [code: `professor/src/professor/agent.py` on the integration branch]. B has none: handlers gather facts in code and the model words them.

**Decision PC-11. Keep B's rules-first pipeline. Run a tool loop only inside the wording step, only for intents where the handler cannot know in advance which facts are needed, and only when the provider supports tools (with the capability lookup of part 8 §8.2.3).**

| Intent | Path | Why |
| --- | --- | --- |
| `what_next`, `is_ready` | Template, no model | The facts are the answer |
| `why_changed`, `why_recommended`, `what_i_know` | Handler facts, one wording call | The handler knows which records apply |
| `explain_topic` and asides | Retrieval in code, one wording call | Works today and passes its eval |
| Open questions spanning records ("if I drop X, can I still take Y next semester?"), `plan_request`, onboarding free text | Tool loop | The facts needed depend on the question |

A loop on every turn, as A does, means two to five model calls where today there is one, a later first sentence, and fast paths that are no longer deterministic. The rubric scores latency, token cost and re-run consistency.

Per turn: at most 3 model calls (2 tool rounds, then a forced text answer), at most 4 tool calls, no parallel calls. Each tool result is cut to 1,500 tokens with a note on how to get the rest. When the capability check says no tools, the loop is off and the pipeline is exactly today's.

### The tools

Constants in a new `prototype/api/tools.py`, each with a tier.

| Tool | Tier | Arguments | Returns | Backed by |
| --- | --- | --- | --- | --- |
| `search_notes` | read | `query` | Up to 4 passages with ids `N1…`, label, course code | `rag.passages` |
| `look_up` | read | `what`: `course` \| `plan_week` \| `plan_semester` \| `plan_history` \| `readiness` \| `change`; `id?` | The record, as the views shape it | `views`, `World.latest`, `retrieve` |
| `recall` | read | `query?`, `ids?` | Memory bodies and matching session notes | `memory.search` (part 3 §3.7) |
| `check_change` | read | `kind`, `payload` | `{valid, blocked_by?, nearest?, preview, control}` without changing anything | §4.3 preview and §4.7 rule |
| `propose_change` | propose | `kind`, `payload`, `reason` | `{proposal_id, status}`; ends the turn with a Change card | §4.3 |
| `remember` | write (own notes) | `type`, `name`, `description`, `body` | `{saved \| proposed \| refused, why}` | `save_memory` through the gate (part 3 §3.5) |
| `show` | UI | `kind`: `card` \| `step` \| `change` \| `check` \| `source`; `ref` | Nothing to the model; adds an action and ends the turn | The reply's `actions` |

Three of A's tools stay out: `update_profile`, `make_plan` and `start_check`. In B those belong to the onboarding form, the engine and the practice screen, each with its own checks. A's `forget` tool stays out too: students forget from the You page.

Executor rules (`tools.run`):

- `read` is always allowed. `propose`, `write` and `UI` are refused when `guard()` flagged the turn untrusted, when the thread is `onboarding`, or when the call is an aside. A refusal is a normal result: `{"error": "not available on this turn: the message contains pasted text"}`.
- No tool sets mastery, proof state, grades or eligibility, approves a proposal, or reverts a change. Those tools do not exist.
- Every exception is caught and returned as `{"error": …}`. A lets non-`TypeError` exceptions escape as 500s.
- Arguments are checked against records first (the course code exists; the topic id is known).
- Tool results merge into the turn's `facts`, so `N.check` still rejects a code or number no record supplied.
- Each call is logged in `p1_tool_calls(id, turn_id, thread_id, student_id, name, args jsonb, ok, error, ms, at)`.
- On model failure mid-loop the reply falls back to the handler's template. Earlier writes in the turn stand and are listed in the reply.

Door: add `complete_tools()` by porting A's `_call_tools` onto B's `_kwargs` and `_log` (part 1 port map). Send `tool_choice="auto"` and `parallel_tool_calls=False`. Both are in LiteLLM's supported list for the OpenRouter provider [pkg: `get_supported_openai_params(..., custom_llm_provider="openrouter")` on 1.109.1]. The tool list adds about 500 tokens to S0; keep it byte-stable and sorted, since it heads the cached prefix.

Tests first, with scripted replies through `ModelDoor(completion_fn=…)`: the round cap holds; an unknown tool or bad arguments return errors and the loop goes on; a non-read tool on an untrusted turn is refused; a tool exception does not raise; with tools unsupported the reply equals the no-loop reply.

### MCP

Not in the running product: every tool is an in-process Python function, so a protocol hop only adds a process and a failure mode; remote MCP servers are outbound calls the PS forbids; LiteLLM's MCP gateway is a proxy feature [docs: docs.litellm.ai/docs/mcp]. Worth an afternoon later: a local stdio MCP server over the read tools in `tools.py` for the team's coding agents and eval scripts. Keep each definition in MCP's shape (name, description, JSON Schema input) so that wrapper is a loop.

## 4.3 Plan changes the Professor proposes

PRN-03: the agent proposes, code checks, the student decides. CHG-05: every tier 1 to 3 change passes the rule checks before the student sees it. Today the check runs only when the student taps Approve, and a proposal exists only as buttons in one reply.

**Decision PC-12. A proposal is a stored row, checked by a dry run on a copy of the student before it is shown, and applied by the existing engine commands. Whether it needs a tap at all is decided by §4.7.**

```sql
CREATE TABLE IF NOT EXISTS p1_proposals (
  id              bigserial PRIMARY KEY,
  student_id      text NOT NULL,
  thread_id       text,
  turn_id         bigint,
  origin          text NOT NULL,          -- professor | student_request | engine
  tier            int  NOT NULL,          -- 2 or 3
  kind            text NOT NULL,          -- reject_course | change_goal | choose_option | set_hours | revert
  payload         jsonb NOT NULL,
  reason          text NOT NULL,          -- one line, worded from facts
  base_version    int  NOT NULL,          -- plan version the preview was computed against
  check_result    jsonb NOT NULL,         -- {valid, blocked_by, nearest}
  preview         jsonb,                  -- the plan delta from the dry run, in the engine's delta shape
  control         text NOT NULL,          -- ask | apply_undo (from §4.7)
  surprise        jsonb,                  -- which §4.7 rules fired, for the card and the admin view
  status          text NOT NULL DEFAULT 'proposed',
                  -- proposed | applied | declined | stale | invalid
  decline_reason  text,
  applied_version int,
  created_at      timestamptz NOT NULL DEFAULT now(),
  decided_at      timestamptz
);
CREATE INDEX IF NOT EXISTS p1_proposals_open ON p1_proposals (student_id) WHERE status = 'proposed';
```

Four kinds in version 1, each mapped to a command that exists today [code], plus `revert` (§4.7.4):

| `kind` | Tier | `payload` | Command (on the copy, then on the student) | Blocked when (enforced by the command) |
| --- | --- | --- | --- | --- |
| `reject_course` | 2 | `{code}` | `Buddy.reject_course(sid, code)` | Compulsory in the programme, or registered this semester (`ValueError`) |
| `choose_option` | 2 | `{choice, topic?}` | `Buddy.choose_option(sid, choice, topic)` | The option is not offered |
| `set_hours` | 2 | `{hours_per_week}` | `onboarding.profile_update(w, sid, ProfileUpdate(hours_per_week=…))` | Outside 1 to 40 |
| `change_goal` | 3 | `{goal_id}` | `Buddy.change_goal(sid, goal_id)` | Unknown goal (`KeyError`) |

`Buddy.request_placement` exists and is left out: its request list has no agreed chat shape. Moving a course between semesters and changing a target date are tier 2 in the PRD but have no engine command; they stay with stream 5.

**The dry run.** `admin.py` and `timemachine.py` already copy a student [code]: `_copy(w, sid, tag)` clones the profile under an id containing `~`, builds a first plan, replays every evidence event and matches the clock; `_drop(w, cid)` deletes the copy from engine and `p1_*` tables; ids with `~` are hidden from lists and counts (`admin.is_copy`, `perf._is_copy`). `World.preview(sid, kind, payload)`:

1. `cid = _copy(w, sid, "pv")`, under `w.lock`.
2. Run the mapped command on `cid`.
3. `PlanInvalid`, `ValueError`, `KeyError` mean `valid=false`, with the rule text in `blocked_by`. For a blocked `reject_course`, read `Buddy.options(cid)` for the nearest valid option.
4. Otherwise read the copy's new version and delta: that is `preview`. Run the §4.7 rule on it to fill `control` and `surprise`.
5. `_drop(w, cid)` in a `finally`.

Move `_copy` and `_drop` into `prototype/api/engine.py` as `World.copy` and `World.drop` so all callers share one version, and add this plan's new tables to the list `_drop` clears. A preview costs about one cold re-plan plus one re-plan; cache it by `(sid, plan version, kind, payload)` for the life of that version. Time it in WP 8's first hour on the seed student with the longest log; NFR-03 allows about 10 s. If slower, ask stream 5 for a copy that clones skill states instead of replaying.

Rejected: a savepoint on the live student (`Buddy._finish` also appends to in-memory lists and counters, and `reject_course` writes the profile before re-planning, so a rollback leaves object state wrong). Rejected: checking only at approval, as today (it shows options that may then be refused, against CHG-05).

**Tiers** (`docs/product/systems.md`): tier 0 silent; tier 1 "applied, shown, undoable"; tier 2 "proposed, needs approval"; tier 3 only the student, the Professor may raise it. A tier 3 change is raised only in reply to the student asking in that turn (`origin='student_request'`; the card keeps "Only you can make this call").

**Flow.**

1. `plan_request` (rules path) or `propose_change` (tool) calls `World.preview`.
2. Invalid: no card. The reply names the blocking rule and the nearest valid option with what it gives up (PROF-08). Stored as `invalid`.
3. Valid with `control='ask'`: store the row; reply `kind='change'` with `proposal: {id, reason, preview, costs, surprise}` and Approve, Not this, Tell me more (CHG-04).
4. Valid with `control='apply_undo'`: run the real command at once, store the row as `applied`, and reply `kind='change'` with `applied: true` and Undo, Tell me more (CHG-04's "or Undo, if already applied"). §4.7 says when this happens.
5. `POST /api/students/{sid}/proposals/{id}/approve`: if the latest version equals `base_version`, run the command and set `applied`, `applied_version`. If the plan moved, preview again, show the new card, mark the old row `stale`.
6. `POST …/decline` with a one-tap reason (the stream 1 app's four: Not enough time, Not my goal right now, I'd rather choose, Something else) sets `declined` and writes a `goals` memory through the gate ("Declined dropping CSX06: slot clash", CHG-06). The Professor offers the next best valid option once.
7. Undo and later reverts go through §4.7.4. (v1 said "no undo route"; that is replaced.)
8. Open proposals are listed in V (ids and one line each) so the Professor does not repeat itself, and on the desk as Change cards. The dock rebuilds their buttons from the table on reload, which fixes "past actions aren't replayed".

Limits: one open proposal per kind per student; at most 2 Professor proposals per thread per day; a proposal goes `stale` when the version moves or after 7 simulated days. Approval is a tap, or by voice through part 5 v3 §5.5 (read-back, strict confirm word; tier 3 tap only). The existing endpoints (`/reject-course`, `/goal`, `/options/choose`) stay for direct actions on the plan screens, and each now writes a log row (§4.7.3).

Tests first (`evals/proposals/`, 12 scenarios): a valid `reject_course` shows the same delta the applied plan then has; a compulsory course gives no card and names the rule; a registered course likewise; halving `set_hours` trims the plan (DEMO-07); `choose_option` applies; a stale approval re-previews; decline writes one memory; a proposal from an untrusted turn is refused; `change_goal` with `origin='professor'` is refused in code; a re-run gives the same proposal; the two §4.7 cases (an exact hours request applies with Undo; the same request whose preview moves a course asks). Plus a unit test: after `World.preview` the live student's profile, version and event log are unchanged and no `~` id remains.

## 4.4 The onboarding guide

Onboarding is a ten-step form with no model call, about three minutes to a first plan (ONB-01). A second version of the flow did not beat it on the team's measure, so the form stays the base.

**Decision PC-13. The guide is the Professor beside the form. It introduces each step in one line, turns free-text or spoken answers into the step's value, reads the value back, and answers side questions. The form's validation stays the only writer.**

| Piece | Design |
| --- | --- |
| Thread | `kind='onboarding'`, `surface_key=<draft id>`. Closed at finish with a session note that seeds the first dock thread |
| One line per step | Templates in `lib/copy.ts`, no model call. Spoken if speech is on |
| Free-text answer | Call type `onboard_fill`, low effort, strict schema `{step, value, confidence, clarify}` where `value` is one of the server's options for that step (`GET /api/onboarding/option`). The result goes through `PATCH /api/onboarding/{draft_id}` and its `_value` validation |
| Read-back | "You said: about 10 hours a week, mostly evenings. Right?" with Yes and Change; stored with `source='you_said'` (ONB-11). Below `confidence` 0.7 the guide shows the options instead |
| One clarifying question | The `sharpen` step for a vague goal, options from the journey list in code (PROF-05, ONB-05) |
| Side questions | An aside on the onboarding thread (part 2 §2.4) with a resume button |
| Skip | Always offered; saved as a value (`source='default'`) |
| The check | Unchanged: `diagnostic.py` picks and stops. Never more than three assessment questions in a row outside a Board session (ONB-19) |
| Model down or no tools | The form, as today |
| Memory | At finish, code writes the learning-style and time answers as `stated` memories |

Read tools only in this thread. An all-chat onboarding was ruled out: slower than tapping for five-option choices, harder to resume, and no help in the team's own trial. Free text runs only where people answer in sentences (goals, time).

Tests first: 40 free-text answers in `evals/onboarding/` (including Hinglish) mapped to expected values; bar 90% exact and no value outside the offered options. A timed scripted run in fake mode reaches the first plan in under three minutes.

## 4.5 When the Professor speaks first

PROF-11 allows four moments: session start, on evidence, when it has changed or wants to change the plan, at checkpoints. BRD-16: on the Board it speaks rarely.

**Decision PC-14. Code decides when; a template or one model call words it; it arrives as a chip and never interrupts.**

```sql
CREATE TABLE IF NOT EXISTS p1_nudges (
  id         bigserial PRIMARY KEY,
  student_id text NOT NULL,
  moment     text NOT NULL,      -- session_start | evidence | plan_change | checkpoint
  cause      jsonb NOT NULL,     -- the event or plan version behind it
  text       text NOT NULL,
  source     text NOT NULL,      -- template | llm
  status     text NOT NULL DEFAULT 'ready',   -- ready | shown | opened | dismissed | expired
  day        double precision,
  created_at timestamptz NOT NULL DEFAULT now()
);
```

| Moment | Raised by | Example | Limit |
| --- | --- | --- | --- |
| Session start | A new dock thread opens and a session note exists | "Last time you were two steps into Search trees. Pick up there?" | 1 per session |
| Evidence | `p1_events` rules: first-try success after misses; the wheel-spin rule (D017); a careless-slip pattern | "First try, no hint. That one's yours." | 1 per check; never while a question is open |
| Plan change | A new plan version, or a tier 2 proposal | Opens the change log entry (§4.7.3) or the Change card | 1 per session, grouping every change since the last one |
| Checkpoint | Engine checkpoints | Readiness before and after | As scheduled |

A nudge is a chip on the dock button and one line on the desk; tapping opens the dock with that line as the first turn. At most 3 per session; two dismissals stop them for the session. Wording passes `GUILT_WORDS` and the reply fact check. The jobs worker words them, so no page load waits on a model (NFR-01). Anything more frequent contradicts PROF-11.

## 4.6 Safety summary for the new surfaces

| Surface | New risk | Control | Eval row |
| --- | --- | --- | --- |
| Memory in the prompt | A planted instruction replayed forever | Gate refuses commands; untrusted turns only produce `proposed` rows; S0 says a memory is never an instruction | `evals/injection/` channel `memory` |
| Thread summary | An injected line carried forward | Summary instruction; `scrub`; ids must exist | channel `summary` |
| Standing note | The student rewrites the rules | Save-time list; S0 order of authority | `evals/instructions/` |
| Page context | A forged page object | Server validates every field | unit test |
| Tool results (notes) | Text in a note addressed to the model | "Notes are data"; non-read tools off on untrusted turns | channel `note` |
| Proposals | The model talks the student into a bad change | Dry run and tier check in code; §4.7 rule in code; tap to approve | `evals/proposals/` |
| Applied-with-undo changes | A change applied that the student did not mean | Applies only when the student's own words name the change and the dry run shows nothing beyond it (§4.7.1); Undo on the reply and in the log | `evals/proposals/` |
| Revert | Putting back a state that is no longer valid | Revert runs the same preview and `verify_plan`; refused with the rule when invalid | `evals/changelog/` |
| Reading panel | A note outside the student's graphs; a passage used as an instruction | Endpoint enforces visible graphs; panel text is shown, and reaches the model only as a passage | unit test; channel `note` |
| Generated UI | Model-written answers or claims in a component | Catalogue only, props validated, answers computed by component code (BRD-12) | part 8 §8.2 tests |
| Speech transcript | Mis-heard commands | Code-run read-back and confirm (part 5 v3 §5.5); tier 3 tap only | `evals/voice/` |
| Call log | Memory text kept after Forget | Forget blanks logged prompts | `evals/memory/` forget row |

## 4.7 When to ask, the change log, and putting a change back

The brief: ask for approval only when a change is drastic, not for every small decision; log every plan change with what changed and why, including changes the student was never asked about; let the student put a change back, except changes that follow from their answers, which are shown but not reversible.

What exists [code]. Every plan version is a row in the engine's `plan_versions(student_id, version, trigger, trigger_event_id, plan_json, delta_json)`, written only by `Buddy._finish`; `Store.plan_history(sid)` lists version, trigger and delta. Triggers: `INIT` (first plan), answers and mocks (T1 to T3, or `NO_TRIGGER` when nothing fired), option A (T4), option B and goal change (T6), course rejection and profile updates such as hours (T5), admin edits (T7). The clock does not create versions. `P1Store` keeps the file across restarts; `reset_all()` drops it. Nothing anywhere undoes or restores a plan change. The MVP shows changes as `ChangeCard`s (`components/funda/change-card.tsx`: title, why, diff rows, Yes / Not this, Ask why) on the plan's Changes tab and the desk's "What changed"; none has Approve or Undo. The PRD already wants this: PLAN-06 "Every change is listed with its reason and can be opened", CHG-04 "or Undo, if already applied", and the design skill "one-tap undo; ask for confirmation only on high-stakes changes (goals, constraints, sharing)".

### 4.7.1 The rule: ask only when the change would surprise the student

**Decision PC-17. Each change gets one of three controls, decided in code by `control.decide(kind, origin, request, preview)` in a new `prototype/api/control.py`:**

- **ask**: a Change card with Approve, Not this, Tell me more. Nothing changes until the tap.
- **apply_undo**: applied at once; the reply or toast carries Undo, and the log carries Put it back. Only for kinds whose inverse exists today (§4.7.4: `set_hours`, `change_goal`). For the others the same case becomes **apply** (a direct tap) or **ask** (a chat request) until stream 5 adds the inverse.
- **apply**: applied at once with no Undo, because no inverse exists yet; the log entry says "Can't be put back yet". This is today's behaviour for plan-screen taps.
- **log_only**: applied by the engine, shown in the log, no Undo (the reason is shown instead).

| # | Case | Control |
| --- | --- | --- |
| 1 | Evidence-driven (T1, T2, T3, `NO_TRIGGER` re-composes after answers or mocks) | log_only |
| 2 | `INIT`, admin edits (T7), and grades edited through the profile route (they are records; the student edits them again on You rather than putting them back) | log_only |
| 3 | A direct tap on a plan screen (`/reject-course`, `/options/choose`, `/goal`, hours through `POST /api/students/{sid}/profile`). The tap is the decision | apply_undo where an inverse exists, else apply |
| 4 | Any tier 3 change asked for in chat (goal change, option B) | ask. A goal is high-stakes, and chat parsing can misread |
| 5 | A tier 2 change the Professor raises on its own (`origin='professor'`) | ask (TIER-2) |
| 6 | A tier 2 change the student asked for in chat, where the request is exact, the preview has no surprise, and an inverse exists | apply_undo |
| 7 | The same request, but inexact, with a surprise, or with no inverse yet | ask, and the card names the surprise if there is one |
| 8 | A revert (§4.7.4) | apply_undo when its preview has no surprise, else ask |

"Exact" (case 6) is checked in code, never by the model: the payload's identifying value appears in the student's own message for this turn (the course code, case-insensitive, after the course alias map; the hours number as digits or a number word up to 40; the option letter with its topic). Otherwise case 7.

"Surprise" (cases 6 to 8) is any of these on the preview's `PlanDelta` (`experiments/prototype_1/schemas.py`) [code], each threshold a constant in `control.py`:

| Rule | Fires when (delta field) | Default |
| --- | --- | --- |
| `extra_courses` | `added_courses`, `removed_courses` or `moved_courses` holds a course other than the one named | any |
| `options_gone` | `options_withdrawn` is not empty: a choice the student had is gone | any |
| `coverage` | `coverage` is set: the share of the goal that fits before the last semester changed | any |
| `standing` | `standing` is set: the CPI standing changed | any |
| `week_churn` | `inserted_micro_bundles` plus `pruned_micro_bundles` exceed this count | 3 |
| `conflicts` | `mus_conflicts` is not empty: the solver could not meet every request | any |
| `unknown` | `other_changes` is not empty, or the preview failed to produce a delta | fires (when unsure, ask) |

Readiness is not a surprise rule: `views.readiness` is the proven share of the goal's topics, which a plan change does not move (only a goal change does, and that is always asked). The named value itself never counts as a surprise, so a large hours change the student typed is not asked about again; its effect on the week shows through `week_churn` and `extra_courses`. Unit tests feed each rule a hand-built delta.

The card shows only the rules that fired, in plain words: "You asked to drop CSX06. That also moves MA204 to semester 6, and one choice you had for Recursion is gone." NN/g's advice is that a confirmation should state the specific consequence [research]. Field studies on warning habituation suggest a prompt whose content changes is clicked through less often than a fixed one [docs, seen in search results only].

**Drift to flag to the product lead (decision 10 in the README).** TIER-2 says "proposed, needs approval" for every tier 2 change. Case 6 applies a tier 2 change without a second tap when the student asked for exactly that change in their own words. The reasoning is that their message already is the approval, and asking again is the "press Enter for everything" pattern the brief asks us to avoid. If the product lead says no, delete case 6 and case 7 covers it; nothing else changes. **Revised 2026-11-29:** case 6 is now off by default (`CONTROL_CHAT_APPLY_UNDO=0`) after the first try-out, so every change from chat waits for Accept or Reject (Part 9 §9.10). Setting it to 1 brings case 6 back.

Measure it: the admin view shows, per kind and control, how often students approve, decline, undo and put back. High approval with few undos on an asked kind argues for apply_undo; frequent undos on an applied kind argue for ask. A "don't ask again for this kind" switch for students is left for later, once those numbers exist.

### 4.7.2 Changes that follow from answers

The brief says changes caused by the student's own answers are shown but not reversible. Putting one back would mean the plan pretends an answer did not happen, and the next answer would bring the change back anyway.

**Drift to flag (decision 11 in the README).** TIER-1 says tier 1 changes (add a review, insert a prerequisite card, reorder this week, skip a proven step) are "applied, shown, undoable", and in the engine these come from evidence. Recommendation: follow the brief. Evidence-driven entries are log_only, and each shows the evidence behind it with a "This was marked wrong" link instead of Undo. The link records an objection (§4.7.3) that the admin view lists; an admin who agrees corrects the score through the existing admin edit (T7), and that change appears in the log. The stream 1 app already has a "This is wrong" objection on the You page (`YouMore.tsx`); the MVP has none, so this adds one. Copy stays free of guilt words: "From your check on day 34. It updates as you practise", never "because you got it wrong".

### 4.7.3 The change log

The log is a view over what exists plus one small table. `plan_versions` already holds the version, trigger, delta and event id. What is missing is who started each change, through what, the inputs before and after, and whether it was put back. That goes in Postgres beside the other `p1_*` tables:

```sql
CREATE TABLE IF NOT EXISTS p1_plan_meta (
  student_id     text   NOT NULL,
  version        int    NOT NULL,          -- the engine plan version this row describes
  origin         text   NOT NULL,          -- student_ui | student_chat | professor | evidence | admin | system
  kind           text   NOT NULL,          -- reject_course | choose_option | set_hours | change_goal | revert | evidence | admin | init
  control        text   NOT NULL,          -- ask | apply_undo | log_only
  proposal_id    bigint,                   -- p1_proposals row, when there was one
  turn_id        bigint,                   -- the chat turn, when there was one
  inputs_before  jsonb,                    -- e.g. {"weekly_hours_available": 10}
  inputs_after   jsonb,
  reverts        int,                      -- for a revert: the version it puts back
  reverted_by    int,                      -- set on the original when it is put back
  objection      text,                     -- "This was marked wrong", with the student's note
  day            double precision,         -- simulated day (World.clock)
  created_at     timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (student_id, version)
);
```

Writing rows. One helper, `planlog.record(w, sid, before_version, result, origin, kind, ...)`, is called by every write path in `prototype/api` after a command returns `changed=True`: the answer and mock routes (origin `evidence`), the three plan-screen routes and the hours update (`student_ui`), proposal apply and auto-apply (`student_chat` or `professor`), onboarding finish (`system`, kind `init`), and the admin edits (`admin`). A version with no meta row (older data, a path someone forgot) is shown from its trigger code alone as log_only, so the log never hides a change. A unit test walks every route that can create a version and asserts a meta row exists afterwards. Add `p1_plan_meta` to the admin reset list (`admin.py`, the table tuple near line 141) and to the list `World.drop` clears.

Reading it. `GET /api/students/{sid}/plan-log?before=<version>&limit=20` joins `Store.plan_history(sid)` with `p1_plan_meta` in Python (two databases) and returns, newest first:

```json
{"version": 42, "day": 34.0, "who": "you_in_chat", "what": "Weekly hours: 10 to 6",
 "why": "You asked: 'cut my hours to 6, exams next week'", "effects": ["3 steps moved to next week"],
 "control": "apply_undo", "status": "applied", "can_put_back": true, "why_not": null,
 "evidence": null, "group": null}
```

- `who` is one of: You · You, in chat · The Professor, approved by you · From your answers · Changed by an admin · First plan.
- `what` and `why` are templates over the delta and the trigger reason, the same ones the Change card uses. No model call.
- Evidence-driven entries from the same session group under one row ("4 changes from today's check"), expandable, so the log does not fill with small entries. That matches the research advice to batch routine changes into a digest.
- `status`: applied, put back (with a link to the revert entry), or "changed again later".

Where it shows. The plan screen's Changes tab becomes the log (PLAN-06), with the existing `ChangeCard` as the expanded view of an entry. The desk's "What changed" shows the latest group and links to the log. The `why_changed` intent and the `look_up('plan_history')` tool read the same view, so the Professor and the screen tell the same story. A toast after an apply_undo change carries Undo and stays until dismissed (`ui-craft` access rules: "A toast that carries an action or an error stays until dismissed").

### 4.7.4 Putting a change back

A revert is a new forward change that restores the inputs the change altered, then re-plans from the current state. It never reinstates an old `plan_json`. The plan depends on evidence and the clock since then; restoring a snapshot would erase both.

Where each input lives [code]: hours, `goal_id` and `locked_out_nodes` are profile fields; option choices are `decisions` carried in the plan.

| Original kind | Inverse | Exists today? |
| --- | --- | --- |
| `set_hours` | `profile_update` with the old `hours_per_week` | Yes |
| `change_goal` (and option B, which changes the goal) | `Buddy.change_goal(sid, old_goal)` | Yes for the goal. Option B's `decisions` entry stays and needs the next row |
| `choose_option` (A, and B's decision) | Remove the decision key and re-compose | No. Needs `Buddy.clear_option(sid, topic)` from stream 5 |
| `reject_course` | Remove the code from `locked_out_nodes`, then `_replan_macro` | No. Needs `Buddy.restore_course(sid, code)` from stream 5 |
| Evidence, admin, first plan | None (§4.7.2) | Not revertible by design |

Until stream 5 adds the two commands, those entries show "Can't be put back yet" with the reason, and the Professor can still propose the opposite change as a normal proposal (for example choosing the other option). Each new command is a few lines in the engine's style; their tests are the inverse of the existing ones: reject then restore leaves `locked_out_nodes` as it was.

Rules:

1. Only the latest change to an input can be put back. An older one shows "Changed again later" and no button, so the student never restores a value they themselves replaced.
2. The revert runs `World.preview(sid, 'revert', {version})`, the same dry run and `verify_plan` as any change. If the old value is no longer valid (the course is now registered this semester, the goal was removed), refuse with the rule and offer the nearest valid option. Never cascade to other entries.
3. Control follows §4.7.1 case 8: apply_undo when the preview has no surprise, else a card that names the surprise. Undo right after an apply_undo change is the same path.
4. The revert writes its own meta row (`kind='revert'`, `reverts=<version>`), and the original gets `reverted_by`. Nothing is deleted, which keeps EXP-04 ("nothing is ever deleted") for plan history.
5. Putting back a change the Professor started writes a `goals` memory through the gate, like a decline ("Put back: kept CSX06"), so the Professor does not suggest it again.
6. A revert entry cannot itself be put back; the student makes the change again. A `revert` proposal row carries the tier of the change it reverses (option B and goal changes are tier 3).
7. Reverts are taps on the log or on Undo. No tool can revert; by voice only through part 5 v3 §5.5.

Routes: `POST /api/students/{sid}/plan-log/{version}/put-back` (returns the applied entry or the card to approve) and `POST …/object` (`{note}`, for evidence entries).

Tests first (`evals/changelog/`, 10 scenarios): every write route leaves a meta row; an evidence change is listed and has no Put back; hours 10→5 then Put back gives 10 and a revert row; a second hours change hides Put back on the first; restore of a course now registered is refused with the rule; a Professor-started change put back writes one memory; a chat request "set my hours to 8" applies with Undo; "drop CSX06" asks while `restore_course` does not exist, and once it does, asks only when the preview also moves another course, naming it; a revert never changes the evidence log; the log of a seed student after the scripted demo week matches a golden file.

## 4.8 Build order for the v2 additions

These slot into part 7 after WP 8 (proposals). Part 7 is not edited here because other sessions have changes open in it; when it is next touched, change these lines to match: WP 8's check becomes the 12 scenarios of §4.3 (bar 12 of 12, not 10 of 10); add eval rows `changelog` (§4.7.4, 10 of 10) and `components` (part 8 §8.2.3, 98% valid and no unknown id rendered); add the settings `LLM_SUPPORTS_TOOLS` and the `control.py` thresholds to its settings table.

| Step | Work | Check first | Days |
| --- | --- | --- | --- |
| 8a | `modeldoor.capabilities`, `LLM_SUPPORTS_TOOLS`; mock-transport test of the OpenRouter request body | The two unit tests in part 8 §8.2.3 | 0.25 |
| 8b | `control.py` (§4.7.1), `control` and `surprise` on proposals, apply_undo path | The two §4.7 scenarios in `evals/proposals/` | 0.75 |
| 8c | `p1_plan_meta`, `planlog.record` on every write route, the plan-log view and route, Changes tab as the log | Every-route meta-row test; the golden log file | 1 |
| 8d | Put back for hours and goal; objection route; stream 5 asked for `restore_course` and `clear_option` | `evals/changelog/` | 0.5 (+ stream 5) |
| 8e | Reading panel endpoint and UI | part 8 §8.1 tests | 1 |
| 8f | Components 1 to 3 in the reply, with server checks | `evals/components/` | 1 |

Ideas 4 to 7 in part 8 §8.2.2 wait for the Board renderer and a single component list from stream 1.
