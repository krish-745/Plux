# Part 4: the tool loop, plan changes by the Professor, the onboarding guide, and speaking unprompted

Today the product has one agent surface: the dock answers questions. This part adds four, in the order they should be built: stored plan-change proposals, a bounded tool loop, a guide for onboarding, and a channel for the few moments the Professor may speak first. Evidence tags are defined in part 1.

## 4.1 What 2026 practice says, reduced to rules for this product

| Rule | Source [docs] | Where it shows up here |
| --- | --- | --- |
| One loop plus code. Add helper agents only for isolated read-only work | cognition.com/blog/dont-build-multi-agents; anthropic.com/engineering/multi-agent-research-system (multi-agent runs cost several times the tokens) | One Professor. No sub-agents. An aside is a second call, not a second agent |
| Keep validation, permissions, dates and scheduling in code | anthropic.com/engineering/building-effective-agents; D009 §5 | Tools return facts; the model never computes a plan |
| Keep the tool list fixed during a session; block a tool in the executor instead of removing it | manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus | The same 7 tool definitions on every call. `tools.allowed()` refuses in code |
| Few tools, each doing a whole job, with errors the model can act on | anthropic.com/engineering/writing-tools-for-agents | 7 tools, capped results, error strings that say what to do next |
| Keep failed tool results in context | Manus, as above | A refused or failed call stays in the round's messages |
| An agent that reads untrusted text and holds private data must not also be able to act | ai.meta.com/blog/practical-ai-agent-security (the "rule of two") | Turns flagged untrusted lose every non-read tool for that turn |
| Propose, show the difference, apply on a yes | Vercel AI SDK approval state (ai-sdk.dev); AG-UI events (copilotkit.ai/blog/introducing-ag-ui-the-protocol-where-agents-meet-users) | `p1_proposals` and the existing Change card |
| Typed cards over generated UI | developers.googleblog.com/introducing-a2ui-an-open-project-for-agent-driven-interfaces | Replies name a card kind and an id; the app draws it (PROF-03) |
| Default to silence; spend a small budget of unprompted lines | blog.langchain.com/introducing-ambient-agents | §4.5, and PROF-11 already says the same |
| Help that hands over answers lowers later scores; guarded help does not | Bastani et al., PNAS 2025 | The hint ladder stays in code; no style note can lower it (part 3 §3.9) |

**Not adopting a UI protocol or SDK.** AG-UI, the Vercel AI SDK and assistant-ui each bring an event model plus a client runtime. The dock is one component with one stream; part 2's four-event stream covers it. Borrow their approval state names, skip the dependency. Revisit if a second client appears.

## 4.2 A bounded tool loop

A has one: 7 tools, up to 4 tool rounds, sequential execution, fallback to the code-led flow on any model failure [code: `professor/src/professor/agent.py` on the integration branch]. B has none; its handlers gather facts in code and the model words them.

**Decision PC-11. Keep B's rules-first pipeline. Run a tool loop only inside the wording step, only for intents where the handler cannot know in advance what facts are needed, and only when the provider supports tools.**

| Intent | Path | Why |
| --- | --- | --- |
| `what_next`, `is_ready` | Template, no model | The facts are the answer |
| `why_changed`, `why_recommended`, `what_i_know` | Handler facts, one wording call | The handler knows exactly which records apply |
| `explain_topic` and asides | Retrieval in code, one wording call | Already works and passes its eval |
| Open questions that span records ("if I drop X, can I still take Y next semester?"), `plan_request`, onboarding free text | **Tool loop** | The facts needed depend on the question |

Cost of the alternative (a loop on every turn, as A does): two to five model calls where one does today, a slower first sentence, and the fast paths' determinism lost. The rubric scores latency, token cost and re-run consistency.

Limits: at most 3 model calls per turn (2 tool rounds, then a forced text answer), at most 4 tool calls per turn, no parallel calls, each tool result cut to 1,500 tokens with a note saying how to get the rest. If `litellm.supports_function_calling(model)` [pkg] is false the loop is off and the pipeline is exactly today's. That keeps the PS's "any provider" promise.

### The tools

Definitions are constants in a new `prototype/api/tools.py`. Each has a tier.

| Tool | Tier | Arguments | Returns | Backed by |
| --- | --- | --- | --- | --- |
| `search_notes` | read | `query` | Up to 4 passages with ids `N1…`, note name, course code | `rag.passages` |
| `look_up` | read | `what`: `course` \| `plan_week` \| `plan_semester` \| `plan_history` \| `readiness` \| `change`; `id?` | The matching record, as the views already shape it | `views`, `World.latest`, `retrieve` |
| `recall` | read | `query?`, `ids?` | Memory bodies and matching session notes | `memory.search` (part 3 §3.7) |
| `check_change` | read | `kind`, `payload` | `{valid, blocked_by?, nearest?, preview}` without changing anything | §4.3 preview |
| `propose_change` | propose | `kind`, `payload`, `reason` | `{proposal_id, status}`; ends the turn with a Change card | §4.3 |
| `remember` | write (own notes) | `type`, `name`, `description`, `body` | `{saved \| proposed \| refused, why}` | `save_memory` through the gate (part 3 §3.5) |
| `show` | UI | `kind`: `card` \| `step` \| `change` \| `check`; `ref` | Nothing to the model; adds an action to the reply and ends the turn | The reply's `actions` |

Left out on purpose: A's `update_profile`, `make_plan` and `start_check`. In B those are the onboarding form, the engine and the practice screen, each with its own checks and evidence rules. A's `forget` tool: the student forgets from You; the model deleting memories is a path with no upside.

Rules in the executor (`tools.run`):

- **Tiers.** `read` always allowed. `propose`, `write` and `UI` are refused when `guard()` flagged the turn untrusted, when the thread is `onboarding`, or when the call is an aside. A refusal is a normal tool result: `{"error": "not available on this turn: the message contains pasted text"}`.
- **Never tier.** No tool sets mastery, proof state, grades, eligibility, or approves a proposal. They do not exist, so they cannot be called.
- **Every exception is caught** and returned as `{"error": …}`. A lets non-`TypeError` exceptions escape, which becomes a 500.
- **Arguments are validated against records** before use (a course code must exist; a topic id must be known).
- **Results feed the validators.** Whatever tools return is merged into the turn's `facts`, so `N.check` still rejects a code or number that no record supplied.
- **Each call is logged**: `p1_tool_calls(id, turn_id, thread_id, student_id, name, args jsonb, ok, error, ms, at)`. The admin "why" view reads it.
- **Model failure mid-loop** falls back to the handler's template. Writes made by earlier tool calls in the same turn stand (they passed their gates) and are listed in the reply so nothing is silent.

Door: add `complete_tools()` by porting A's `_call_tools` onto B's `_kwargs` and `_log` (part 1 port map). Send `tool_choice="auto"` and `parallel_tool_calls=False` where the provider accepts it (`drop_params` is already on).

**S0 grows** by the tool list (about 500 tokens for 7 tools). Keep the definitions byte-stable and sorted, since they sit at the front of the cached prefix.

Tests first: scripted tool replies through `ModelDoor(completion_fn=…)` as A's tests do. Round cap honoured; unknown tool and bad arguments return errors and the loop continues; a non-read tool on an untrusted turn is refused; a tool exception does not raise; with tools unsupported the reply equals the no-loop reply.

### MCP

Not in the running product. Reasons: every tool is a Python function in the same process, so a protocol hop adds a process and a failure mode for no gain; remote MCP servers are outbound calls the PS forbids; the tuned call path is the LiteLLM SDK, and LiteLLM's MCP gateway is a proxy feature [docs: docs.litellm.ai/docs/mcp].

Where it is worth an afternoon: a local stdio MCP server over the same `tools.py` read tools, so the team's coding agents and eval scripts can query the knowledge base and a student's plan the way the Professor does. Keep each tool definition in the shape MCP uses (name, description, JSON Schema input) so that wrapper is a loop over the list.

## 4.3 Plan changes the Professor proposes

PRN-03: the agent proposes, code checks, the student decides. CHG-05: every tier 1 to 3 change passes the rule checks before the student sees it. Today the check runs only when the student taps Approve, and the proposal exists only as buttons in one reply.

**Decision PC-12. A proposal is a stored row, checked by a dry run on a copy of the student before it is shown, and applied by the existing engine commands on approval.**

```sql
CREATE TABLE IF NOT EXISTS p1_proposals (
  id            bigserial PRIMARY KEY,
  student_id    text NOT NULL,
  thread_id     text,
  turn_id       bigint,
  origin        text NOT NULL,          -- professor | student_request | engine
  tier          int  NOT NULL,          -- 2 or 3
  kind          text NOT NULL,          -- reject_course | change_goal | choose_option | set_hours
  payload       jsonb NOT NULL,
  reason        text NOT NULL,          -- one line, worded from facts
  base_version  int  NOT NULL,          -- plan version the preview was computed against
  check_result  jsonb NOT NULL,         -- {valid, blocked_by, nearest}
  preview       jsonb,                  -- the plan delta from the dry run, in the engine's own delta shape
  status        text NOT NULL DEFAULT 'proposed',
                -- proposed | applied | declined | stale | invalid
  decline_reason text,
  applied_version int,
  created_at    timestamptz NOT NULL DEFAULT now(),
  decided_at    timestamptz
);
CREATE INDEX IF NOT EXISTS p1_proposals_open ON p1_proposals (student_id) WHERE status = 'proposed';
```

**Kinds.** Exactly four in version 1, each mapped to a command that exists today [code]:

| `kind` | Tier | `payload` | Command run on the copy and, on approval, on the student | Blocked when (already enforced by the command) |
| --- | --- | --- | --- | --- |
| `reject_course` | 2 | `{code}` | `Buddy.reject_course(sid, code)` | The course is compulsory in the programme, or registered this semester (`ValueError`) |
| `choose_option` | 2 | `{choice, topic?}` | `Buddy.choose_option(sid, choice, topic)` | The option is not offered |
| `set_hours` | 2 | `{hours_per_week}` | `onboarding.profile_update(w, sid, ProfileUpdate(hours_per_week=…))` (the Stage B route's function; `hours_per_week` is validated as 1 to 40) | The value is outside 1 to 40 |
| `change_goal` | 3 | `{goal_id}` | `Buddy.change_goal(sid, goal_id)` | Unknown goal (`KeyError`) |

`Buddy.request_placement` exists, and is left out: its request list has no agreed chat-side shape yet. Moving a course between semesters and changing a target date are tier 2 in the PRD and have no engine command; they stay with stream 5.

**The dry run.** `prototype/api/admin.py` and `timemachine.py` already make throwaway copies of a student for the admin twins and the time machine [code]: `_copy(w, sid, tag)` clones the profile under an id containing `~`, builds a first plan, replays every evidence event, and matches the clock; `_drop(w, cid)` deletes the copy from the engine tables and the `p1_*` tables. Ids with `~` are already hidden from student lists and counts (`admin.is_copy`, `perf._is_copy`). `World.preview(sid, kind, payload)`:

1. `cid = _copy(w, sid, "pv")`, under `w.lock`.
2. Run the mapped command on `cid`.
3. Catch `PlanInvalid`, `ValueError`, `KeyError`: that is `valid=false` with the rule text in `blocked_by`. For a blocked `reject_course`, read `Buddy.options(cid)` for the nearest valid option where the engine offers one.
4. Otherwise read the copy's new plan version and its delta: that is `preview`.
5. `_drop(w, cid)` in a `finally`.

Move `_copy` and `_drop` from `timemachine.py` into `prototype/api/engine.py` as `World.copy` and `World.drop` so that three callers share one version, and add the new tables of this plan to the list `_drop` clears.

Cost: a copy replays the student's whole evidence log, so a preview costs about one cold re-plan plus one re-plan. Cache previews by `(sid, plan version, kind, payload)` for the life of that plan version.

Rejected: a savepoint on the live student. `Buddy._finish` also appends to in-memory lists and counters, and `reject_course` writes the profile before re-planning, so a rollback would leave the object state wrong. Rejected: checking only at approval (today). It shows options that may be refused, which CHG-05 forbids.

Measure it in WP 8's first hour on the seed student with the longest log. NFR-03 allows about 10 s for a plan proposal; if a preview takes longer, ask the engine owner (stream 5) for a copy that clones skill states instead of replaying events.

**Tiers** (from `docs/product/systems.md`):

| Tier | Who starts it | In this design |
| --- | --- | --- |
| 0, 1 | The engine, on evidence | Unchanged. Not a proposal |
| 2 (hours, pace, swap an elective, move a course, target date) | The Professor, in reply to the student or at a PROF-11 moment | `origin='professor'`. Needs Approve |
| 3 (change, add or drop a goal; commit) | Only the student | The Professor may raise it only in reply to the student asking in that turn. `origin='student_request'`. The card says "Only you can make this call" (existing copy) |

**Flow.**

1. `plan_request` (rules path) or `propose_change` (tool) calls `World.preview`.
2. Invalid: no card. The reply names the blocking rule and the nearest valid option with what it gives up (PROF-08). The row is stored as `invalid` for the admin view.
3. Valid: store the row; reply `kind='change'` with `proposal: {id, reason, preview, costs}` and actions Approve, Not this, Tell me more (CHG-04).
4. `POST /api/students/{sid}/proposals/{id}/approve`: if the latest plan version still equals `base_version`, run the real command and set `applied`, `applied_version`. If the plan has moved, preview again; show the updated card and mark the old row `stale`.
5. `POST …/decline` with a one-tap reason (the four reasons already in the stream 1 app's log) sets `declined` and writes a `goals` memory through the gate: "Declined dropping CSX06: slot clash" (CHG-06). The Professor then offers the next best valid option once.
6. No undo route in version 1. In the PRD, Undo belongs to changes that were applied without asking (tier 1, the engine's), and approved tier 2 changes show Approve and Not this only (CHG-04). A student who wants a declined or approved change reversed asks, and that is a new proposal.
7. Open proposals are listed in V (ids and one line each) so the Professor does not propose the same thing twice, and on the desk as Change cards. The dock rebuilds their buttons from the table on reload, which fixes "past actions aren't replayed".

Limits: one open proposal per kind per student; at most 2 proposals per thread per day; a proposal goes `stale` when the plan version moves or 7 simulated days pass. Approval is a tap. A spoken "yes" never approves (part 5).

The existing endpoints (`/reject-course`, `/goal`, `/options/choose`) stay for the student's own direct actions on the plan screens.

Tests first (`evals/proposals/`, 10 scenarios): a valid `reject_course` shows the same delta the applied plan then has; a compulsory course gives no card and names the rule; a registered course likewise; `set_hours` halved produces a trimmed plan (DEMO-07); `choose_option` applies; a stale approval re-previews; decline writes one memory; a proposal from an untrusted turn is refused; `change_goal` with `origin='professor'` is refused in code; re-running the same scenario gives the same proposal (cache). Plus one unit test: after `World.preview`, the live student's profile, plan version and event log are unchanged and no id containing `~` remains.

## 4.4 The onboarding guide

Onboarding today is a ten-step form with no model call, about three minutes to a first plan (ONB-01). A second version of the onboarding flow was tried and did not beat the first on the team's measure. So the form stays the spine.

**Decision PC-13. The guide is the Professor sitting beside the form: it introduces each step in one line, turns free-text or spoken answers into the step's value, reads the value back, and answers side questions. The form's validation stays the only writer.**

| Piece | Design |
| --- | --- |
| Thread | `kind='onboarding'`, `surface_key=<draft id>`. Closed at finish with a session note that seeds the first dock thread ("You told me evenings only and that you learn by doing") |
| One line per step | Templates in `lib/copy.ts`. No model call. Spoken if speech is on |
| Free-text answer | New call type `onboard_fill`, low effort, strict schema `{step, value, confidence, clarify?}`, where `value` must be one of the options the server offers for that step (`GET /api/onboarding/option` already lists them). The result goes through the existing `PATCH /api/onboarding/{draft_id}` and its `_value` validation. The model never writes a fact directly |
| Read-back | "You said: about 10 hours a week, mostly evenings. Right?" with Yes and Change. Stored with `source='you_said'` (ONB-11). Below `confidence` 0.7 the guide shows the options instead of guessing |
| One clarifying question | The `sharpen` step for a vague goal: the options come from the journey list in code, with example roles (PROF-05, ONB-05). One question per step, then the picker |
| Side questions | Any message that is not an answer to the step is an aside on the onboarding thread (part 2 §2.4), with a resume button back to the step |
| Skip | Always offered. "Skip" is saved as a value (`source='default'`), not as missing |
| The check | Unchanged: `diagnostic.py` picks and stops. The guide adds nothing here except a line before and after. Never more than three assessment questions in a row outside a Board session (ONB-19) |
| Model down or no tools | The form, exactly as today |
| Memory | At finish, the learning-style and time answers are written as `stated` memories by code |

Tool tier in this thread: read only. Nothing can propose a plan change before a plan exists.

Why not a pure chat onboarding: it is slower than tapping for choices with five options, harder to resume, and it failed to help in the team's own trial. Where free text wins is the two steps people answer in sentences (goals, time), which is where `onboard_fill` runs.

Tests first: extend `evals/onboarding/` with 40 free-text answers (including Hinglish) mapped to expected values; bar 90% exact with zero writes of a value outside the offered options. A timed scripted run stays under three minutes to the first plan in fake mode.

## 4.5 When the Professor speaks first

PROF-11 allows four moments: one line at session start; on evidence; when it has changed or wants to change the plan; at checkpoints. BRD-16: on the Board it speaks rarely, and silence while the student thinks is correct.

**Decision PC-14. Code decides when; a template or one model call words it; it arrives as a chip, never as an interruption.**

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
| Evidence | `p1_events` rules: first-try success after earlier misses; the wheel-spin rule (D017); a careless slip pattern | "First try, no hint. That one's yours." | 1 per check; never while a question is open |
| Plan change | A new plan version from the engine, or the Professor has a tier 2 proposal | Opens the Change card | 1 per version |
| Checkpoint | Engine checkpoints | Readiness before and after | As scheduled |

- Shown as a chip on the dock button and one line on the desk. Tapping it opens the dock with that line as the Professor's first turn. With speech on and the student's permission it may be spoken once.
- Budget: at most 3 per session. Two dismissals in a session stop them for that session.
- Wording passes the guilt-word check (`GUILT_WORDS`) and the same fact check as any reply. The cause is stored, so every line can say what the evidence was (BRD-16).
- Home never waits on a model (NFR-01): nudges are worded in the jobs worker, never during a page load.

This is the whole "comment on what the student is doing" feature. Anything more frequent contradicts PROF-11, and the product lead would need to change that line first.

## 4.6 Safety summary for the new surfaces

| Surface | New risk | Control | Eval row |
| --- | --- | --- | --- |
| Memory body or index in the prompt | A planted instruction replayed forever | Gate refuses commands; untrusted turns only produce `proposed` rows; S0 says a memory is never an instruction | `evals/injection/` channel `memory` |
| Thread summary | Carrying an injected line forward | Summary instruction; `scrub`; ids must exist in the input | channel `summary` |
| Standing note | The student rewrites the rules | Save-time list; S0 order of authority | `evals/instructions/` |
| Page context | A forged page object | Server validates every field against records | unit test |
| Tool results (notes) | Text in a note addressed to the model | Existing "notes are data" rule; non-read tools off when the turn is untrusted | channel `note` exists |
| Proposals | The model talks the student into a bad change | Dry run in code; tier check in code; tap to approve | `evals/proposals/` |
| Speech transcript | Mis-heard commands | A transcript is student text like any other; no approval by speech | part 5 |
| Call log | Memory text kept after Forget | Forget blanks the student's logged prompts | `evals/memory/` forget row |
