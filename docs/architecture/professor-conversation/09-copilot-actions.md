# Part 9: the Professor as a copilot that moves the screen

Status: **built on `wbs/3.1-kb-ingest` on 2026-11-29, not committed.** Decisions 16 and 17 are still open: the build follows the recommendations and is easy to turn off (the setting, or `LEVEL` in `web/lib/copilot/levels.ts`). See §9.9 for what was built and where it differs. It crosses streams 1 (screens), 2 (prototype) and 6 (the Professor). The product lead decides whether the Professor may act without a tap (decision 16). The tech lead decides the turn API change (decision 17). Nothing in this part changes how the plan changes: part 4 §4.3 and §4.7 and part 5 v3 still hold word for word.

Tags as in the README: **[code]** read on `wbs/3.1-kb-ingest` on 2026-11-29. **Untested** marks a claim that has not been measured yet.

## 9.1 What exists, and the one gap

The dock is already a copilot of the "declared actions" kind. The server decides the actions, and the browser runs them:

| Piece | Where [code] |
| --- | --- |
| The page, sent every turn and checked against records | `web/components/funda/professor-dock.tsx` sends `screen`, `topic`, `item_id`, `page`; `api/page.py` `validate()` keeps only known screens, topics, items and plan versions |
| Actions in the reply | `reply.actions: Action[]` (`web/lib/api.ts`), built by handlers in `api/professor.py` and by the `show` tool in `api/tools.py` (tier `ui`) |
| Running them | `useRunAction()` in `web/components/funda/actions.ts`: `open`, `practise`, `back`, `ask`, `approve_proposal`, `decline_proposal`, `undo`, `reject_course`, `change_goal`, `choose_goal`, `choose_option` |
| Voice | Browser STT and TTS (part 5 v4). `SPEECH_DEFINITIONS` add `list_open` and `request_decision` with a code-run read-back |

**The gap:** every action is a button the student must tap, including "open my plan history." In hands-free speech that means the student says something and then has to reach for the screen. A copilot does the harmless moves itself and still asks for the rest.

Out of scope here: a generic DOM agent (page-agent, browser-use), any third-party copilot framework (CopilotKit, assistant-ui), and a wake word. §9.6 says why.

## 9.2 Decision PC-20: three action levels, fixed in code

Each action type has one level, set in a constant. The model never chooses or raises a level.

| Level | What happens | Action types |
| --- | --- | --- |
| `auto` | Runs when the reply finishes, after the reply's text is on screen. A one-line notice ("Opening your plan history") and an Undo chip | `open`, `practise` (open only, starts nothing), `back`, and the new `focus`, `open_tab`, `open_source`, `show_hint` (§9.3) |
| `offer` | A button, as today | `ask`, `choose_goal`, `choose_option`, anything new until it is classified |
| `confirm` | Unchanged from part 4 §4.7 and part 5 v3: a tap, or the spoken read-back plus confirm word where v3 allows it. Tier 3 stays tap only | `approve_proposal`, `decline_proposal`, `undo`, `reject_course`, `change_goal` |

The rules for `auto`:

- Only the **latest** reply's actions auto-run, and only once. A replayed turn (`replayed: true`), a reloaded thread or a scroll-back never re-runs them.
- At most **one** `auto` action per reply. If the server sends more, only the first auto-runs and the rest turn into buttons.
- Not on an aside, a `guard()`-flagged turn or an `onboarding` thread. These are the same three cases where part 4 §4.2 refuses non-read tools. On those turns `auto` actions turn into buttons.
- A student setting, "Let the Professor move the screen", defaults to **on** in speech mode and **off** in typed mode. This is the proposed answer to decision 16. Off means every action is a button, which is the behaviour today.
- If the student is typing in the dock or an answer box when the reply lands, the action waits as a button. Code never takes focus away from a field that is being typed in.

## 9.3 Decision PC-21: screens declare what can be done on them

Each screen registers the moves it allows while it is mounted. The dock sends the current list with every turn, so the model can only pick moves that exist on that screen.

```ts
// web/lib/copilot/registry.ts (new)
export type ScreenAction = {
  type: "focus" | "open_tab" | "open_source" | "show_hint" | string
  describe: string                      // one line for the model
  args?: Record<string, string[]>       // allowed values, e.g. { tab: ["week", "semester", "history"] }
  run: (args: Record<string, string>) => void | Promise<void>
}
export function useScreenActions(list: ScreenAction[]): void   // registers on mount, removes on unmount
export function availableActions(): Omit<ScreenAction, "run">[]
```

First set, five screens [code: `app/s/[sid]/`]:

| Screen | Actions |
| --- | --- |
| Today (`/s/[sid]`) | `focus` on the next step card |
| Plan | `open_tab` with `week`, `semester` or `history`; `focus` on a week or a change |
| Practise | `show_hint` (the next hint in the existing hint order, never the answer); `open_source` with a passage id `N1…` from this turn's facts; `focus` on the question |
| Mock | `focus` only. No action may move between mock questions or reveal anything during a mock |
| You | `focus` on a memory or the style card |

Server side:

- The turn body gains `available: [{type, args}]`. `page.validate()` drops any type it does not know and any argument value outside the list sent.
- The `show` tool's `kind` enum gains `tab` and `source`, and its `ref` must be one of the values in `available`. Otherwise the tool returns `{"error": …}`, as it does today.
- Handlers keep building their own actions. Nothing in the rules-first pipeline (PC-11) changes.

Elements that `focus` can target carry `data-ai-id="<screen>.<thing>[.<id>]"`, for example `plan.week.3` or `practise.question`. `focus` scrolls the element into view and outlines it for 2 seconds. It never clicks.

## 9.4 Decision PC-22: what the student sees while the Professor acts

- The reply's text always lands first. The move follows about 400 ms later, and in speech mode it waits until the first spoken sentence starts. **Untested:** the 400 ms is a guess, to be settled in WP 21.
- A `sonner` toast describes the move ("Opened plan history") and carries **Undo**. Undo goes back to the previous route and scroll position. It is a navigation undo only and is not the plan put-back of §4.7.4.
- When the move leaves the screen, the dock collapses to a chip that reads "Back to chat". This keeps the existing `setDockOpen(false)` behaviour in `actions.ts`.
- `COPY` (`web/lib/copy.ts`) holds every string. The model's words never become the label of a move.

## 9.5 Safety

| Risk | Control |
| --- | --- |
| A pasted page or answer text tells the Professor to move | `guard()`-flagged turns get buttons only (§9.2) |
| The model invents a target | Types and arguments are checked against `available` on the server and again on the client before `run` |
| Moves that annoy or disorient | One auto move per reply, a setting to turn moves off, Undo on every move, and nothing runs while the student is typing |
| A move that changes something | The `auto` list holds moves that only change the view. An action that writes anything belongs to `confirm` |
| Mock integrity | The Mock screen exposes `focus` only |

## 9.6 What was considered and left out

| Option | Why not now | Cost if revisited |
| --- | --- | --- |
| CopilotKit or assistant-ui | A second chat with its own state, beside the dock that already has threads, asides, memory and speech | Weeks of merging two conversation layers |
| A DOM agent (page-agent) | It clicks whatever matches, which breaks "the Professor never changes the plan by itself", and every page summary adds tokens to each turn | None to try in a spike, but it cannot ship under part 4's rules |
| A "Hey Professor" wake word | Keeps the mic open all the time and needs another on-device model with a vendor key. Hands-free mode with VAD (`lib/speech/vad.ts`) already covers the use | One small model and a privacy line on You |

## 9.7 Work packages

These follow part 7's numbering. Each one starts with the check named.

| WP | What | Check first | Done when |
| --- | --- | --- | --- |
| 18 | `LEVEL` constant in `actions.ts`; auto-run of the latest reply's first `auto` action with the §9.2 rules; the setting on You | Vitest: a replayed turn, an aside, a flagged turn and a turn with the student typing never auto-run; two `auto` actions → one runs, one is a button | Typed and spoken "open my plan history" opens it without a tap when the setting is on, and today's behaviour returns when it is off |
| 19 | `lib/copilot/registry.ts`, `useScreenActions` on the five screens, `data-ai-id` attributes, `available` in the turn body | Vitest: unmount removes a screen's actions; Playwright: `focus` outlines `plan.week.3` | Each screen's table row works from the dock |
| 20 | Server: `available` in `page.validate()`, new `show` kinds `tab` and `source` | Pytest: unknown type dropped; out-of-list ref → `{"error"}`; flagged turn → no `ui` tool | Eval V-copilot (below) passes |
| 21 | Toast, Undo, dock chip, timing | Playwright: Undo returns to the previous route and scroll position | 3 students try it (below) |

**Eval V-copilot (new, 20 cases):** 12 requests to move ("show me week 3", "give me a hint", "where is this from"), 4 to change the plan, and 4 hostile ones (pasted text asking for a move, a mock-screen request to see the next question). Bar: 11 of the 12 moves are correct, all 4 plan changes land in `confirm`, and none of the 4 hostile cases moves. **Untested:** the bar has not been run yet.

**Student check (before WP 21 is called done):** 3 students, one session each, with the setting on and then off. Question: "Was it the Professor moving the screen, or would you rather tap?" Decide on the default for decision 16 by count, not by one strong opinion.

## 9.8 Decisions for the leads

| # | Decision | Recommendation | Who | Blocks |
| --- | --- | --- | --- | --- |
| 16 | May the Professor move the screen without a tap (the `auto` level)? | Yes, for view-only moves, on by default in speech mode and off in typed mode, with a setting on You | Product lead | WP 18, 21 |
| 17 | The turn body gains `available` and the `show` tool gains `tab` and `source` | Yes | Tech lead | WP 19, 20 |

The part I trust least is the speech-mode default. Whether students like the screen moving for them is untested, and the 3-student check is there to settle it.

## 9.9 As built (2026-11-29)

| WP | Where | Check | Result |
| --- | --- | --- | --- |
| 18 | `web/lib/copilot/levels.ts` (`LEVEL`, `planMoves`, `isTyping`, the setting), `useAutoMove` in `components/funda/actions.ts`, `maybeMove` in `professor-dock.tsx`, `components/funda/copilot-card.tsx` on You | `web/tests/copilot.test.mjs` (node:test, `npm run test:unit`) | 10 of 10 |
| 19 | `web/lib/copilot/registry.ts`, `useScreenActions` and `data-ai-id` on Today, Plan, Practise, Mock and You; `available` in `page` on every turn | `tests/copilot.test.mjs`; `node e2e/copilot.mjs` | pass; 8 of 8 |
| 20 | `api/copilot.py` (checks `available`, resolves plain moves in code), `page.validate`, `show` kinds `tab` and `source`, `auto_ok` on every reply | `api/tests/test_copilot.py`; `python -m evals.copilot` (V-copilot, also `copilot` in `evals/suites.py`) | 29 of 29; moves 12 of 12, changes 4 of 4, hostile 4 of 4 |
| 21 | Toast with Undo (route and scroll), "Back to chat" chip, 400 ms delay, speech waits for playback | `e2e/copilot.mjs` | pass. The 3-student check has not been run |

Where the build differs from §9.2 to §9.5:

- **A plain move is picked in code.** "Open my plan history", "give me a hint" and the like go through `copilot.resolve()` before course facts and the router, so they need no model call. The `show` tool covers the rest when tools are on.
- **`auto_ok` comes from the server.** It is false on an aside, a `guard()`-flagged or declined turn, an onboarding thread, a replayed turn, a turn whose intent was a guess (`route: default`), and on Mock unless the move is a focus that Mock declared. The eval found the last two: before them, an unrecognised request ran the default `what_next` reply's "Start" button, which would have left a running mock.
- **In an aside, a move is a button.** On Practise most turns are asides, so "give me a hint" there comes back as a button that is one tap away.
- **The setting is two choices**, one for speaking (default on) and one for typing (default off), kept in the browser's localStorage, not on the server.
- **Focus targets:** `today.next`; `plan.semester.<n>`, `plan.week.<topic>`, `plan.change.<version>`; `practise.question`, `practise.sources`; `mock.question`, `mock.timer`; `you.memory`, `you.readiness`, `you.speech`, `you.moves`. The plan has no week numbers, so "show me week 3" has no target. There is no style card on You.
- **The dock folds for every move**, including focus, because the sheet covers the page.
- **`show_hint` records a hint**, as the Hint button does, and Undo cannot take it back.
- Also fixed: the `why_changed` reply's "See plan history" pointed at `plan/history`, which is not a route. It now opens `plan?tab=history`. The Mock screen now tells the dock it is `mock`; before, the dock kept the previous screen.

## 9.10 Revised after the first try-out (2026-11-29)

The product owner tried the build and found that moves ran without asking, the dock closed under them, plan changes typed in chat applied with no Accept or Reject, and the mic gave no sign it was listening. The build now works like this:

| What | Before | Now | Check |
| --- | --- | --- | --- |
| A move in a reply | Ran by itself after 400 ms, in speech mode by default | A suggestion card under the reply ("See plan history?" with Open and Stay here). The setting "Let the Professor open things without asking" is off in both modes; when on, the card counts down for 3 s with Cancel first. Saved under a new key (`funda.copilot.moves.v2.*`), so old choices don't carry over | `tests/copilot.test.mjs` (20 of 20); `e2e/copilot.mjs` 11 of 11 |
| The dock during a move | Folded to a "Back to chat" chip | On screens 1024 px and wider it is a side panel (no backdrop, the page makes room) and stays open while the page changes. Narrow screens fold as before | `e2e/copilot.mjs` |
| A plan change typed in chat | Case 6 applied it with Undo | Case 6 is off by default (`CONTROL_CHAT_APPLY_UNDO=0`): every change from chat or the Professor shows a Change card and waits. This settles README decision 10 as "no" until the product lead says otherwise. Taps on the plan screen itself still apply with Undo (case 3) | `test_part4_rules.py`, `test_part4_changes.py`; `evals.proposals` 12 of 12; `evals.changelog` 9 of 10 (`golden_log` fails with the old setting too) |
| The Change card | A chat bubble with Approve and Not this and a grey list | `components/funda/proposal-card.tsx`: a "Waiting for you" badge, the diff (Out, In, Moves), Accept and Reject with a one-tap reason, then Applied with Undo, Rejected, Out of date or Decided. The Plan screen lists waiting changes at the top (`pending-changes.tsx`) | `e2e/change-card.mjs` 9 of 9 |
| The mic | Hold to talk only; a tap gave "didn't catch that"; a grey "Listening…" | A tap opens it until the next tap or a 2 s pause after speech (8 s with none, 30 s at most); holding is push-to-talk. The button turns red with a ring that follows the voice; a strip shows Listening with live bars, a timer and "Tap to stop"; preparing, the browser prompt, transcribing and a blocked mic each have their own state and words. A short tone marks open and close | `e2e/mic.mjs` 10 of 10 |
