# Copy waiting for a pass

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
