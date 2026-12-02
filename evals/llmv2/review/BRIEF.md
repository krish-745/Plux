# Brief: second-opinion review of the LLM v2 gold sets (for an Antigravity agent)

Before anything else, read `evals/llmv2/STYLE.md`: it says how to talk to the human.

Give this file to the agent as its task. It reads and writes review notes only. It never edits a gold file, code, or anything outside `evals/llmv2/review/`.

## Goal

Five gold files and one copy draft were written by other agents. Every row is a draft. A human will accept or fix them. Your job is to make that fast: read every row, check it against its source, and list only the rows you doubt, with a reason and a suggested fix. You never change a row yourself.

## Files

- **Write only:** `evals/llmv2/review/GOLD_REVIEW.md`.
- **Review:**
  - `evals/llmv2/sentence_checks/leak_gold.jsonl` and `numbers_gold.jsonl` (with `NOTES.md`)
  - `evals/llmv2/clarify_pushback/clarify_gold.jsonl` and `pushback_gold.jsonl` (with `NOTES.md`)
  - `evals/llmv2/graph_claims/claims_gold.jsonl` (with `NOTES.md`)
  - `docs/drafts/llm-v2-copy.md`
- **Read first, for the rules each file must follow:**
  - `docs/prd_v2/llm_v2/llm_v2_a.md`, section "Validators" (the leak and number rules)
  - `docs/prd_v2/04c-agent-and-tools.md` §3 (`ask_choice`, Disagreeing) and §6 (the claim validator)
  - `docs/prd_v2/03b-plux.md` (who Plux is)
  - `docs/anonymity.md`

## Data, to check rows against

The Postgres in `prototype/compose.yaml`: `localhost:5433`, database, user and password all `funda`.

```sql
-- a question's answer and options (leak rows)
SELECT q.id, q.source, q.question_text, a.options, a.answer FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id WHERE q.id = '<id>';
-- an edge (pushback prereq_skipped rows, claim rows)
SELECT * FROM kg_edges WHERE src = '<src>' AND dst = '<dst>';
-- names
SELECT id, name FROM kg_skills WHERE id = '<id>';  -- also kg_topics, kg_courses, kg_goals
```

## What to check

- **Leak rows.** Does `answer` match the database? Would a fair tutor sentence really give the answer away (block), or is it a real hint (pass)? Is `question_id` a `derived` question? Flag any that isn't.
- **Number rows.** Is every number in a "pass" sentence really in `facts`? Does every "block" sentence carry a number that isn't?
- **Clarify rows.** Is a "should ask" message really too vague to act on? Are `good_options` real choices, 2 to 4, short?
- **Pushback rows.** Does the setup really cause the named concern? Does every `prereq_skipped` row name a real `requires` edge? Are the "none" rows truly fine?
- **Claim rows.** Does `backed` agree with the database? Is the sentence something a tutor would actually say? Is a "harmless" row really not a claim?
- **Copy.** Does it follow 03b-plux.md and stay short and kind, with no guilt or shame words? Is the persona under 450 words?
- **Everywhere.** No names, roll numbers, institutes or personal details.

## Output format

`GOLD_REVIEW.md` has one section per file. Under each:
- a one-line verdict: how many rows were checked, how many are doubtful
- a table: `id | problem | suggested fix | how sure (high, medium, low)`

End with the five rows you'd fix first. Don't list rows that are fine.

## Rules

- Never edit a gold file, a copy file or code. Never change a row's `status`: only the human does that.
- Don't copy question text into the review. Name rows by id.
- Stop when `GOLD_REVIEW.md` is written.
