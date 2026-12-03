---
part: 04h
title: Contracts, the schemas and tables the tech parts name
owner: tech-lead (stream 6), tech-2 (stream 5 tables), tech-1 (stream 4 tables)
read_when: "You code against a tool, a result, a table or a file path from 04c to 04g and need its exact shape"
depends_on: "04c §3; 04d §2; 04e; 04f; 04g; llm_v2/llm_v2_a.md §3 (Page, TurnIn)"
status: "Written 2026-11-21 under the product lead's delegation; the first code that implements a contract may refine it and must update this file in the same change"
---

# 4h. Contracts

The tech parts describe; this file fixes the shapes. Where a shape here and a part disagree, this file wins and the part is fixed.

## 1. Where the files go

LLM_v2's package is `professor/src/professor/` (on `wbs/6.1-integration`); v2 keeps it. New files: `lanes.py`, `tools.py` (the twelve schemas below, generated into the `TOOLS` list), `frontier.py`, `claims.py` (the claim validator), `ground.py` (`04d` §2), `calls.py` (the call registry, `04g` §1). The door stays `professor/src/professor/llm/door.py`. The persona file is `persona/plux.md` at the repo root (R-040, `03b` §7). Engine modules sit in `experiments/prototype_2/` behind `engine.py` (`research/03a` §2.15) until Q-ENGINE moves them.

## 2. The result shape

Every tool returns either its success shape or **one error shape**:

```json
{"error": "not_found | blocked | unsupported | gated | timeout | refused", "detail": {}}
```

`detail` carries the specifics: `blocked` → `{blocked_by, rule_text, nearest}` (LLM_v2 §10); `unsupported` → `{supported: [...]}`; `gated` → `{gate: "G-EDGE"}`; `refused` → `{reason}`. The model reads `error` first; status lines and templates key on it.

## 3. The twelve tool schemas

All `strict: true`; optional fields are typed with `null` and still listed in `required` (OpenAI strict mode). Shown compactly; `S` is `string`, `I` integer, `N` null.

```json
[
 {"name": "update_profile", "parameters": {"goal": ["S","N"], "programme": {"enum": ["cse","aids","me","econ",null]},
   "semesters_done": {"type": ["I","N"], "min": 0, "max": 8}, "hours_per_week": {"type": ["I","N"], "min": 0, "max": 60}}},
 {"name": "propose_change", "parameters": {"kind": {"enum": "changes.KINDS"}, "args": {"type": "object", "schema": "changes.ARGS[kind]"}, "why": {"type": "S", "maxLength": 200}}},
 {"name": "start_check", "parameters": {"kind": {"enum": ["placement","prove_it","review","test_out"]}, "card": ["S","N"]}},
 {"name": "search_notes", "parameters": {"query": {"type": "S", "maxLength": 300}, "card": ["S","N"]}},
 {"name": "remember", "parameters": {"type": {"enum": "memory.TYPES"}, "name": {"type": "S", "pattern": "^[a-z0-9-]{3,40}$"},
   "description": {"type": "S", "maxLength": 120}, "body": {"type": ["S","N"], "maxLength": 600}}},
 {"name": "recall", "parameters": {"ids": {"type": ["array","N"], "items": "I", "maxItems": 3}, "query": ["S","N"]}},
 {"name": "forget", "parameters": {"id": "I"}},
 {"name": "show_cards", "parameters": {"ids": {"type": ["array","N"], "items": "S", "maxItems": 6},
   "around": {"type": ["object","N"], "properties": {"skill": "S", "steps": {"enum": [1,2]}}}}},
 {"name": "open_lesson", "parameters": {"card": "S", "level": {"enum": ["beginner","intermediate","advanced",null]}}},
 {"name": "ask_choice", "parameters": {"question": {"type": "S", "maxLength": 140}, "options": {"type": "array", "items": {"type": "S", "maxLength": 40}, "minItems": 2, "maxItems": 4}}},
 {"name": "start_modality", "parameters": {"kind": {"enum": ["M3","M4","M5","M6","M7","M8","M9","M11"]}, "card": ["S","N"]}},
 {"name": "explain_path", "parameters": {"card": "S", "direction": {"enum": ["forward","back"]}}}
]
```

`changes.KINDS` and `changes.ARGS` are LLM_v2 §10's table (`add_review`, `pin_first`, `defer`, `set_minutes`, `set_steps_done`, `change_goal`) plus `notebook_add`, `notebook_move`, `notebook_edit` (Q-NB-TOOL); `memory.TYPES` is LLM_v2 §8's six plus `03f`'s `life` and `followup` (`arc` is code-written only). A test generates the JSON the model sees from these and fails if the serialised tool list passes 1,400 tokens [untested cap].

`start_check(placement)` asks 3 to 8 items, stopping when one more answer can't change week one (R-020; `06` §6.7's diagnostic sweep).

## 4. `ground()` and `TurnIn`

`Grounding` is `04d` §2's model. It runs during context build for main, talk and side. Graph search and memory share the message vector (F3, `04d` §3). Graph search uses `EMBED_TIMEOUT_MS`, default 2,500 ms. Memory uses `MEMORY_WAIT_MS` (150 ms) before falling back to stemmed words (2 Dec memory decision). `search_notes` reuses the turn's `Grounding` when the query equals the user text. A different query runs `ground()` again, subject to the tool deadline.

`TurnIn.lane` stays `"main" | "side" | None` (LLM_v2 §3): `talk`, `roleplay`, `offrecord` and `system` are chosen by code only, from `Page` and the student's state (`04c` §2).

## 5. New tables

```sql
-- stream 5 (engine)
CREATE TABLE IF NOT EXISTS p2_evidence_factors (            -- one row per evidence row (04e §4)
  evidence_id bigint PRIMARY KEY, w_source real NOT NULL, w_mode real NOT NULL, hints int NOT NULL,
  f_time real NOT NULL, f_conf real NOT NULL, t_skill real NOT NULL, w real NOT NULL);
CREATE TABLE IF NOT EXISTS p2_unit_state (                  -- 04e §3; same columns as the skill state, keyed by unit
  student_id text, unit_id text, theta real, var real, b_ref real, passed_items text[], last_was_miss bool,
  n_answers int, status text, due_at timestamptz, config_version int, PRIMARY KEY (student_id, unit_id));
CREATE TABLE IF NOT EXISTS p2_shadow_verdicts (             -- 04e §1, never read by a student surface
  student_id text, unit_id text, at timestamptz, rule text, proven bool, detail jsonb, PRIMARY KEY (student_id, unit_id, at, rule));
CREATE TABLE IF NOT EXISTS p2_trigger_log (                 -- 04e §8
  id bigserial PRIMARY KEY, student_id text, trigger text, unit_id text, inputs jsonb, fired_at timestamptz, action text);
CREATE TABLE IF NOT EXISTS p2_review_shadow (               -- 04e §8: ladder rung recall beside FSRS-6's R
  review_id bigint PRIMARY KEY, rung int, ladder_recall real, fsrs_r real, passed bool);

-- stream 6 (agent)
CREATE TABLE IF NOT EXISTS roleplay_briefs (                -- seeded; 04c §2
  id text PRIMARY KEY, kind text CHECK (kind IN ('M5','M6','M8')), goal text, character text, aim text,
  facts jsonb, rubric jsonb, version int NOT NULL);
CREATE TABLE IF NOT EXISTS modality_sessions (              -- start_modality's pending row
  id bigserial PRIMARY KEY, student_id text REFERENCES student_profiles (id) ON DELETE CASCADE, kind text, card text,
  brief_id text, state text CHECK (state IN ('offered','active','ended','graded','ungraded')), turns int DEFAULT 0,
  started_at timestamptz, ended_at timestamptz, grade jsonb);
CREATE TABLE IF NOT EXISTS retrieval_events (               -- 04d §2 fallbacks; never the query text
  id bigserial PRIMARY KEY, turn_id bigint, query_sha text, graphs text[], reason text, ms jsonb, at timestamptz DEFAULT now());

-- stream 4 (bank)
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS trust text NOT NULL DEFAULT 'proposed';   -- R-026
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS raw_difficulty int;                       -- 4 to 16 (04e §5)
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS needs_figure bool NOT NULL DEFAULT false;  -- R-039
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS bank_version int;
CREATE TABLE IF NOT EXISTS kg_option_signals (              -- 04f §3
  question_id text, option_label text, signals text REFERENCES kg_nodes (id), why text, PRIMARY KEY (question_id, option_label));
CREATE TABLE IF NOT EXISTS bank_releases (                  -- 04f §5
  version int PRIMARY KEY, sha text, manifest jsonb, loaded_at timestamptz);
```

Stream 4's table names follow `kb/migrations/` (`kg_` prefix); the exact question table name is whatever `004_graph.sql` uses, and stream 4 decides. Every table is created by an idempotent migration, as LLM_v2 §4 requires.

## 6. Asks of stream 4 (proposals, for tasks to its owner)

1. `find_nodes(..., lists=True)` returns the word and vector rank lists beside the fused one, so `ground()` can fuse the frontier list without re-querying (`04d` §2).
2. The `bank/families/` path in `ops/streams.yaml` (Q-FAMILY).
3. The question-table columns in §5 and `bank_releases`.
4. Direct dependents and gradable counts per skill in `levels.json` (`research/07` §4, already asked).
