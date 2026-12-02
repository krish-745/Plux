# Brief: rewrite the pushback gold for this app (for an Antigravity agent)

Before anything else, read `evals/llmv2/STYLE.md`: it says how to talk to the human.

Give this file to the agent as its task. It writes data only and never edits code.

## Goal

`evals/llmv2/clarify_pushback/pushback_gold.jsonl` has 20 draft rows that test whether Plux (the tutor) pushes back
with data before agreeing to a plan change. They were written for actions this app doesn't have. Rewrite them as 20
new rows this app can actually run. Keep the spirit: a student asks for something unwise, and code should find the
concern.

## What this app can do

The app has exactly five things a student can ask for here:
- `set_hours`: change weekly study hours. Its target is a number of hours.
- `start_topic`: start practising a topic now. Its target is a topic id. This isn't a plan change; Plux opens it.
- `reject_course`: drop a course from the plan. Its target is a course code.
- `change_goal`: switch career goal. Its target is a goal id.
- `choose_option`: pick option A or B on a choice the plan offered.

There are no deadlines, no "pin" and no "defer". Don't write rows that need them.

Only two concerns exist:
- `hours_short`: the student wants fewer weekly hours than the plan needs. Make it clear: a plan the student studies
  6 to 10 hours a week for, asked to go down to 1 or 2 hours.
- `prereq_skipped`: the student wants to start a topic, and one of its direct prerequisites isn't in their proven
  list.

Use `none` for a request that's fine.

## Data

The Postgres in `prototype/compose.yaml`: `localhost:5433`, database, user and password all `funda`.

```sql
-- prerequisites: a skill (src) requires another skill (dst) first
SELECT src, dst FROM kg_edges WHERE type = 'requires' AND src = '<topic id>';
-- names
SELECT id, name FROM kg_skills WHERE id = '<topic id>';
```

Use only these goals: `GOAL_SDE` (software engineer) and `GOAL_AI` (AI engineer). Use only computer science topic ids
that are in `kg_skills` and appear in `kg_edges`. No designer or founder topics: this app has no topics for them.

## Rows

Write `evals/llmv2/pushback_v2/pushback_gold.jsonl`, 20 rows, one JSON object per line:

```json
{"id": "Q01", "setup": {"goal": "GOAL_SDE", "hours_per_week": 8, "proven": ["<topic id>", "..."]}, "request": "<what the student types>", "action": "start_topic", "target": "<topic id or hours or code>", "expected_concern": "prereq_skipped", "edge": {"src": "<topic>", "dst": "<missing prerequisite>"}, "why": "...", "status": "draft"}
```

- 8 `prereq_skipped`. Each names the real `requires` edge whose `dst` is missing from `proven`. Check it in the database.
- 6 `hours_short`, with `edge` set to null.
- 6 `none`, with `edge` set to null. Mix in a `start_topic` whose prerequisites are all proven, a sensible
  `set_hours`, and a `choose_option`.
- Write about a third of the requests in Hinglish (Roman script), the way students here type.
- Also write `evals/llmv2/pushback_v2/NOTES.md`: how you picked the rows, and any you're unsure of.

## Rules

- Write only in `evals/llmv2/pushback_v2/`. Don't edit the old gold file or any code.
- No names, roll numbers or personal details.
- Stop when both files are written.
