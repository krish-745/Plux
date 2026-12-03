# Canvas range-check grading

The release-backed goal mock grades Canvas exports with DATA's [version-1 schema](../../../bank/scripts/design_ranges/schema.json), [task registry](../../../bank/scripts/design_ranges/tasks.json) and [deterministic checker](../../../bank/scripts/design_ranges/README.md). The mock grades the selected hygiene measurements and, when specified by DATA, checks reusable components. Free-form critique and aesthetic judgment stay in practice.

## Blueprint

Add a top-level `canvas_range_checks` field using the existing blueprint field wrapper. This example assigns five marks to one task and two to another. The actual marks are set in the blueprint for the assessment.

```json
{
  "canvas_range_checks": {
    "value": [
      {"id": "design_build_form", "marks": 5},
      {"id": "design_reusable_control", "marks": 2}
    ],
    "source": "docs/prd_v2/03g-studio-and-deep-goals.md",
    "chosen_because": "Assess the authored form and reusable control checks."
  }
}
```

Each task ID must be unique within the form and listed for that goal in DATA's registry. Each entry declares positive integer marks. The runner gets the task's brief, skills, selected checks, reusable flag and body-text requirement from the registry. An invalid blueprint returns HTTP 503 with `detail.code = "canvas_policy_invalid"`. An absent field or empty list keeps the authored sections. Publish a new bank release when changing the Designer blueprint or Canvas registry, since both files are inputs to the release SHA.

## Attempt API

Start the API with `FUNDA_CANVAS_GRADING=1` to serve the practical section and its submission route. The default is off. Current v54 blueprints have no Canvas section. A blueprint with tasks adds a section with modality `canvas_range_check`, sharing the attempt clock. While an attempt is in progress its `questions` array includes practical entries with format `canvas_range_check`, the task ID, title, brief, goal and skill IDs, and maximum marks.

`PUT /api/students/{sid}/mock/goals/{goal}/attempt/canvas/{qid}` takes the same `attempt_id` used by the other mock routes and a `response` value containing the version-1 export object unchanged. The client sends no selected checks, skill IDs or marks. This saves or replaces the task's response before the deadline. The attempt must be current and the task must appear in its practical section. A task outside the form returns HTTP 422. A stale or closed attempt returns HTTP 409. Use the existing attempt submit route to finish. The server also finalizes the attempt on its first action at or after expiry.

An empty, invalid or unanswered export earns zero and returns DATA's error receipts. Each practical task returns `score`, `passed`, `errors`, `checks`, `skill_ids`, `marks` and `max_marks` under `result.practical.tasks[task_id]`. Check receipts include DATA's measured values, ranges and sources. Measurements with paths use DATA's zero-based paths. The task earns its blueprint marks multiplied by DATA's integer percentage and divided by 100. The runner adds the exact sum to the other section scores. Earned marks use the mock's fraction-string format, such as `"33/10"`. Resubmitting a completed attempt returns its stored result.

## Evidence

A task that passes every selected check records `evidence_kind: "code_checked_hygiene"` for the task's registry skill IDs in the persisted goal-mock result, alongside the server-graded bank items. The release-backed mock result is the evidence record for this assessment. Live skill-belief and Advanced-band events retain their existing bank eligibility and Proven rules.
