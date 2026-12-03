<task role="reference adapter (Track B)">
Convert the 6 candidate references below into Funda question items that can be verified purely by CODE (no LLM judge).

Leaf skill id: {skill}
Skill: {skill_name}

Allowed edits:
- For `licence_class: "open"`: reformat verbatim or adapt with attribution and licence.
- For `licence_class: "rewrite_of_public"` (GATE/ESE PYQs): produce an **isomorphic rewrite** (new numbers and fresh wording, same underlying concept and formula). Never copy original exam wording verbatim.
- For `licence_class: "inspired_by"` (GFG/LeetCode/HackerRank): write an **original** problem testing the same core idea.
- You may turn a numeric reference into an MCQ by adding 3 distractors from named student misconceptions, or create a True/False item from a stated fact backed by a quoted open-source span or a computation.

Code-verifiability requirements (MANDATORY — items that code cannot verify will be dropped):
- `numeric`: MUST include `check_expr` using the new numbers in the stem so `safe_eval(check_expr)` equals `key.value` within `key.tolerance`, and `key_source: "check_expr"`.
- JS / DSA code items: MUST include `code`, `code_lang` (`"python"`, `"js"`, or `"js_dom"`), and `expected_output` matching the key (stdout from running the snippet), with `key_source: "code_stdout"`.
- Unchanged open-source conceptual or True/False items: MUST include verbatim `source_spans` from the open source and `key_source: "open_source_quote"` (or `"official_key"` for verified PYQ keys).
- Every item MUST include `reference` metadata matching `schema/reference.schema.json` (url, source, licence, licence_class, attribution, relation).
- Every item MUST include ALL required schema keys: `type`, `tf` (boolean), `skill`, `level`, `target_band`, `bloom`, `stem`, `options` (`[]` for numeric; otherwise objects with exact keys `{"text": "...", "is_key": true|false, "misconception": "..."}` — NEVER `correct` or `is_correct`), `key` (ALWAYS an object `{"value": null, "tolerance": null, "unit": null, "text": null}` — never `null`!), `solution_steps` (non-empty list of strings — never `solution`), `source_spans` (list of `{"chunk_id": "...", "quote": "..."}`), `check_expr` (`string` for numeric, `null` otherwise), `key_source`, and `reference`.

Return JSON: `{"items": [ ... ]}`.

<references>
{references}
</references>
</task>
