# Brief: apply the review's sure fixes, review the new pushback rows (for an Antigravity agent)

Before anything else, read `evals/llmv2/STYLE.md`: it says how to talk to the human.

Give this file to the agent as its task. It edits gold data and one copy draft, never code.

## Goal

`evals/llmv2/review/GOLD_REVIEW.md` lists the doubtful rows in the LLM v2 gold sets, each with a fix and how sure
the reviewer was. The human wants the sure ones applied, so they only skim what changed and decide the rest.

## Do

1. Apply every fix marked **high** in `GOLD_REVIEW.md`, editing the rows in place. Keep each row's `id` and
   `"status": "draft"`; add `"review": "fixed-high"` to each row you change.
   - Files you may edit: `evals/llmv2/sentence_checks/leak_gold.jsonl`, `numbers_gold.jsonl`,
     `evals/llmv2/clarify_pushback/clarify_gold.jsonl`, `evals/llmv2/graph_claims/claims_gold.jsonl`,
     `evals/llmv2/injection_more/rows.jsonl`, `docs/drafts/llm-v2-copy.md`.
   - Skip `evals/llmv2/clarify_pushback/pushback_gold.jsonl`. It's replaced by `evals/llmv2/pushback_v2/`.
   - Leave row `N30` as it is. The human decided to keep the rule that whole numbers up to 10 need no proof.
   - Where a high fix offers two choices, pick the one that keeps the row testing what its `why` says. Write
     which one you picked.
   - Check any id, edge or answer you change against Postgres (`localhost:5433`, db, user and password `funda`).
2. Review `evals/llmv2/pushback_v2/pushback_gold.jsonl` (20 new rows) the way `GOLD_REVIEW.md` reviewed the others:
   does each setup really cause its concern, is each `edge` a real `requires` edge whose `dst` is missing from
   `proven`, and do the "none" rows really have no concern? Don't edit those rows; list doubts only.
3. Write `evals/llmv2/review/CHANGES.md`, one page:
   - what you changed, by row id, one line each
   - the pushback_v2 doubts, as a table `id | problem | suggested fix | how sure`
   - everything still open from `GOLD_REVIEW.md` (medium and low), by id, one line each
   End with the three decisions the human most needs to make.

## Rules

- Never edit code, the review file itself or any file not listed above.
- No names or personal details. Don't copy question text into `CHANGES.md`: name rows by id.
- Stop when `CHANGES.md` is written.
