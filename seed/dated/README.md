# Public dated seed

This catalog contains public exam schedules and opportunities for planner and to-do consumers. It is maintained outside the sample CSV seed and requires no database migration or network fetch.

Use `seed.dated.loader.load_release_rows(as_of=...)` to get verified dates for eligibility matching. Use `schedule_for(row_id, as_of=...)` for a date lookup with a `not published` fallback. `load_review_rows()` includes withheld records for the review checklist.

- `status` records whether a source date is available. Human verification is recorded separately in `verified_by`.
- `date_kind` distinguishes event dates, application windows, and application deadlines. A deadline uses the same date for both bounds. A future window can be used for planning ahead, while `valid_to` is the last local calendar day the row may appear.
- `refresh_days` is the editorial recheck interval for the source. The release loader includes the last day of the interval and drops rows checked after the supplied date, rows past their end date, rows awaiting human verification, and demo rows.
- `eligibility` is a short source summary. Student-facing callers must apply their own eligibility checks before suggesting a row. Reviewers can follow `eligibility_url` when criteria are on a separate page.
- `goal_ids` lists related goals from `seed_data/kg/*/kg_goals.json`. The catalog includes Civil Services dates and postgraduate admissions and funding records. The checked-in graphs lack dedicated Civil Services and higher-studies goal IDs. Civil Services rows link to Quant for aptitude or optional statistics overlap, and graduate-study rows link to relevant subject goals. Consumers still need the student's intended exam or programme and its eligibility checks before suggesting a specific action.

See [REVIEW.md](REVIEW.md) to verify the source dates and eligibility.
