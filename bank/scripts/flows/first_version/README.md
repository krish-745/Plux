# Founder Studio · First version

The student builds one working campus service and measures one thing, completed actions. The local visitor checks that a simulated student can understand the page, correct bad input, finish the action and log one completion. Passing demonstrates a working first version with an instrumented action. Market demand and actual users are outside this exercise.

[Briefs](../first_version_briefs.json) give the student a campus problem, the task and a single completion metric. Every brief links to the `first_version` card and Founder goal. The term-break ride-share is the default.

## Page and runner contract

[schema.json](schema.json) defines the version 1 JSON page contract. All copy is plain text. Render blocks with the application's components and keep form values and events in memory. There are no external requests, links, scripts or uploaded assets in the spec.

| Block | Render and behavior | Event tags |
| --- | --- | --- |
| `headline` | Page title. One per page. | Emit on initial view. |
| `value` | One line explaining the benefit. One per page. | — |
| `cta` | Button that opens the form. One per page. | Emit on click. |
| `form` | Inline form, initially hidden. One per page. | Emit on accepted submit. |
| `confirmation` | Replace the form with this message after an accepted submit. One per page. | Emit as the confirmation appears. |
| `list` | Optional static list of examples. At most one. | — |

- Render the initially visible blocks in their array order. The harness uses a four-row first viewport. A headline and list each use two rows, and the value line and CTA each use one. The form and confirmation use zero rows on the initial view. This is a block budget for the exercise. It does not inspect browser layout or text wrapping.
- Fields have a unique `name`, a visible `label`, a `type`, a `required` flag and an optional inline `error`. Trim input before checking it. Required fields reject empty values. Dates must be real calendar dates in `YYYY-MM-DD` format. Choices must be one of the field's `options`. Text accepts any nonempty text for required fields. Keep the form open and show the submitted field's error when validation fails.
- Each event-capable block has an optional `events` array. Append its tags in the given order on the action in the table. Failed submissions append nothing. The expected sequence is `page_view → cta_click → submit → done`. Attach one `done` tag, on confirmation.
- Briefs specify required field names and types, synthetic valid and invalid inputs, and acceptable opening phrases for confirmation. A message can consist of the phrase alone or continue after a period or exclamation point. The comparison ignores letter case, curly apostrophes and repeated whitespace. Ride-share accepts “Match found” or “We'll notify you.”

## Run the visitor

From the repo root:

```bash
uv run --project kb python bank/scripts/flows/first_version/harness.py bank/scripts/flows/first_version/fixtures/term_break_rides/reference.json
```

Use `--brief <id>` to run another brief. The output includes a reason and pass flag for each of six checks, the clean visit's event log and the percentage of checks passed. The visitor first checks the viewport and required fields, then tries one invalid value per required field using valid values for the others. It makes a clean valid submission and checks its confirmation, success count and funnel order. It scrolls to reach a below-fold CTA so the remaining checks still run. A blank or structurally invalid build scores zero. The process exits with status 0 on a full pass and 1 on a failing build.

Each fixture directory holds one passing reference and four single-fault pages. The fault pages omit one field error, duplicate `done`, move the CTA below the first viewport, or remove a required field.
