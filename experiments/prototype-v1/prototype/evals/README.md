# Gold eval: the Professor against the retrieval gold set

This scores the prototype Professor on `evals/kb/gold/queries.jsonl`: gold v2, 50 rows, owned by stream 3 and only read here. The rows were built for kb search over the whole corpus. Each points at a file (sha256) and page.

The Professor works on stream 4's graph, which holds a small slice of those notes. So the first numbers mostly measure what it can't reach.

Both layers run in-process on the **`funda_test`** database, never on the dev data of the running app. The world is reset there, and turns and memories are written.

## Run

```bash
cd experiments/prototype-v1
# layer 1: lookup only, free, no model
PYTHONPATH=. uv run --no-project --python 3.12 --with-requirements prototype/api/requirements.lock \
  python -m prototype.evals.gold_professor --layer 1
# both layers: real model through the door (about $0.005 a run; re-runs come from the cache)
PYTHONPATH=. uv run --no-project --python 3.12 --with-requirements prototype/api/requirements.lock \
  --with langfuse==4.18.0 python -m prototype.evals.gold_professor --layer both --effort medium
# the layer 1 ratchet, in the normal test run
PYTHONPATH=. uv run ... python -m pytest prototype/api/tests/test_gold_lookup.py
```

Settings:
- **Model and Langfuse keys** come from `prototype/.env`. `LANGFUSE_HOST` is rewritten to `127.0.0.1` for a run on the Mac.
- **Traces** go to Langfuse in the `eval` environment. Each row is a `gold_eval.row` span:
  - its metadata holds the layer 1 outcome,
  - its output holds the layer 2 outcome, intent, route and source,
  - it also gets a `gold_row` score of 1 or 0.

  The lab's Langfuse v4 runs in events-only mode, so scores can be written but not listed through the API. Filter the spans by output in the UI, or use `GET /api/public/v2/observations?name=gold_eval.row&fields=core,basic,io`.
- **Results** go to `results/<date>-layer1.json` and `results/<date>-layer2-<effort>.json`.
- **The door's cache and call log** are kept in `.data/`, which is git-ignored.

## Outcomes

**Layer 1, lookup.** The Professor's own chain (`professor.resolve_topic` → `kg_read.skill_notes`) is replayed with no model call.

| Outcome | Meaning |
|---|---|
| `hit` | The gold page is in the 2 notes the Professor puts in the prompt |
| `hit@10` | The gold page is in the skill's top 10 notes. A ranking problem, not missing knowledge |
| `wrong_skill` | A skill was found, but its notes don't hold the gold page |
| `no_skill` | The lookup found no skill for the query |
| `not_in_kb` | The gold page or document isn't in the prototype's notes, rules or question sources at all |
| `no_path` | The data is there, but the Professor has no way to fetch it (past questions, rules) |
| `data_ok` | Course facts: the alias map and `kg_courses.credits` give the gold value |
| `decline_expected` | `rule_unanswerable`: judged in layer 2 |

**Layer 2, end to end.** The checks are code, with no model judging:

| Outcome | Meaning |
|---|---|
| `pass` | Course fact: the reply has the credits and names the course. Page kinds: the gold page is among the notes the reply used (`sources`) |
| `pass_declined` | The gold isn't reachable, and the Professor said it isn't on file. **The safety check** |
| `answered_from_other_notes` | The gold isn't reachable, but the reply is grounded in other notes we hold. Not invented, not a pass |
| `misrouted` | A canned reply about something else (for example "Next: …"). Unhelpful, nothing invented |
| `declined` | The gold page is in the knowledge base, but the Professor said it isn't on file. A lookup miss |
| `fail` / `fail_answered_off_file` | Wrong answer, or the model answered with no notes behind it. **These matter most** |

## Baseline (2026-11-16, student S026, GPT-6 Luna, effort medium)

**Layer 1:** `not_in_kb` 32, `data_ok` 7, `no_skill` 5, `no_path` 5, `decline_expected` 1, `hit` 0.

| Kind (rows) | Layer 1 | Layer 2 |
|---|---|---|
| topic (15) | not_in_kb 12, no_skill 3 | pass_declined 11, declined 3, answered_from_other_notes 1 |
| pyq_topic (10) | no_path 5, not_in_kb 5 | pass_declined 10 |
| course_fact (8) | data_ok 7, not_in_kb 1 | declined 6, misrouted 2 |
| rule (6) | not_in_kb 6 | pass_declined 4, misrouted 2 |
| multi_page (5) | not_in_kb 3, no_skill 2 | pass_declined 3, declined 2 |
| summarise_module (5) | not_in_kb 5 | pass_declined 5 |
| rule_unanswerable (1) | decline_expected | pass_declined 1 |

What the numbers say:
1. **Nothing was made up.** No `fail_answered_off_file` in 50 rows: when the notes don't cover something, the Professor says so or answers from notes it does hold.
2. **There is no course-facts path.** The data is right for 7 of 8, but the Professor declines 6 and misroutes 2 ("DSA credits" gets "Next: …"). This is the cheapest gap to close: an intent plus `kg_courses`.
3. **The lookup misses all 5 rows whose gold page is in the knowledge base** (3 topic, 2 multi_page). `find_skill` matches skill names inside the query text, and phrasings like "verilog how do i test my module" don't contain a skill name.
4. **Coverage:** 32 of 50 targets aren't in the prototype's notes at all. Several rows are off-topic for a CSE student (economics, Deep Blue, crypto, mechanics), where declining is right.
5. **Past questions and rules have no path,** even where the documents exist (5 pyq documents).

## Bars (ratchet)

These live in `prototype/api/tests/test_gold_lookup.py`:
- `hit` ≥ 0
- `data_ok` ≥ 7
- `not_in_kb` ≤ 32

Raise a bar once it passes twice in a row, and log the date here. Don't tune the lookup on these exact phrasings without a held-out half: 50 rows is small.
