# Copy waiting for a pass

Done 2026-12-02: AG Tool copy's pass (`docs/drafts/tool-copy.md`) is applied to `prototype/web/lib/tool-copy.ts`, all 12 changes, accepted by the human. The tables below show the first drafts.

Every student-facing line on the LLM v2 tool screens is a first draft. An Antigravity tab reviews them the same way
`docs/drafts/engine-copy.md` was done. The strings live in one file, `prototype/web/lib/tool-copy.ts`, under
`TOOL_COPY.<group>.<key>`. A `{x}` in a line is filled in by code.

## Check screen (`check`, the start_check screen at /s/{sid}/check/{id})

| Key | Draft |
| --- | --- |
| loading | Getting your check ready |
| kind.placement | Where you stand |
| kind.prove_it | Prove it |
| kind.review | Quick review |
| kind.test_out | Test out |
| intro | {One question / n questions} on {topic}. Answer them in one go; you'll see how you did at the end. |
| start | Start |
| of | Question {i} of {n} |
| next / skip / back | Next / Skip / Back |
| finish | Finish ({done} of {n} answered) |
| grading | Checking your answers… |
| score | All {n} right. / {right} of {n} right. |
| counted | Your plan now knows how this went. / None of these could be marked, so nothing changed. |
| unmarked | Couldn't be marked |
| answer | Answer |
| solution | How it works |
| done | Back to today |
| answeredAlready | You've already answered this check. |
| empty | This check has no questions. |

## Forget card (`forget`, in the dock)

| Key | Draft |
| --- | --- |
| title | Forget this? |
| yes / no | Forget it / Keep it |
| working | Forgetting… |
| done | Forgotten. Out of every chat, summary and plan. |
| kept | Kept. |
| gone | That's already gone. |
| failed | That didn't work. Try again. |

The memory's own text comes from the server's `confirm` line ("Forget this? {description}"), in `forget.py`.

## Cards and map (`cards`, `map`, `proof`, in the dock)

| Key | Draft |
| --- | --- |
| cards.title | Your cards (screen readers only) |
| cards.practise | Practise |
| map.title | Around {skill} |
| map.before | Feeds this one |
| map.after | Leans on this one |
| map.none | Nothing here |
| map.step2 | Two steps away |
| map.more | and {n} more |
| map.hedge | These links come from the syllabus and haven't been checked by a person yet. |
| proof.* | Proven / Shaky / In progress / Not started (the frontier's words; keep them in step with context.proof_word) |

## Lesson card and screen (`lesson`, /s/{sid}/lesson/{card})

| Key | Draft |
| --- | --- |
| card | Lesson |
| open | Open the lesson |
| level.* | Beginner / Intermediate / Advanced |
| goal | By the end |
| steps | The plan |
| check | To finish |
| notBuilt | The board lesson isn't ready yet. Plux will walk you through it in the chat for now. |
| askInChat | Teach me in the chat (also sent to Plux as "Teach me in the chat: {skill}") |
| lost | This lesson isn't open any more. Ask Plux to open it again. |
| backToday | Back to today |

The goal, steps and check are Plux's own words from the tool call, so they aren't copy. They should go through the
sentence checks when Claude-A wires the tool; nothing checks them yet.

## Modality card (`modality`, in the dock)

| Key | Draft |
| --- | --- |
| card | A way to prove it |
| minutes | About {m} min |
| focus | What it covers |
| rubric | What counts |
| start | Start |
| notBuilt | This one isn't ready yet. |
| instead | Do a quick check instead |
| insteadAsk | Can I do a quick check on this instead? (sent to Plux) |

The modality names ("Voice mock interview", "Spot the AI's mistake" and the rest) are in `start_modality.py` `NAMES`
and need the same pass.
