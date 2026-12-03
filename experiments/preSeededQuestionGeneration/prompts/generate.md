<task role="item writer">
Write {n} new practice items for this skill, covering the exact slots listed below.

Leaf skill id: {skill}
Skill: {skill_name}
Scope note: {scope_note}

Slots to fill:
{slots}

Requirements for every item:
- `skill` MUST equal `{skill}`.
- `level` MUST be one of `3, 5, 7, 10` matching the slot, and `target_band` MUST match (`3 -> easy`, `5/7 -> medium`, `10 -> hard`).
- For MCQ slots: `type` is `mcq_single` (or `mcq_multi` only if the slot specifies `mcq_multi` at level 7 or 10), `tf` is `false`, 4 options of similar length, every wrong option has a short concrete `misconception`.
- For Numeric slots: `type` is `numeric`, `options` is `[]`, `key.value` is a number, `key.unit` is a non-empty string (use `"count"`, `"index"`, `"elements"`, `"calls"`, etc. for dimensionless counts), `key.tolerance` is a non-negative number, and `check_expr` is a valid arithmetic expression using only numbers from the stem that evaluates to `key.value`.
- For True/False slots: `type` is `mcq_single`, `tf` is `true`, `options` has exactly 2 entries with `text` `"True"` and `"False"`, and the wrong option names a concrete misconception.
- `source_spans` MUST quote verbatim substrings from `[c1]`..`[c8]` in `<context>` with matching `chunk_id`.
- Make each item test a distinct fact, formula, edge case, or trace from the card.
- Every option object MUST use exact keys `{"text": "...", "is_key": true|false, "misconception": "..."}` (use `""` on correct options; NEVER use `correct` or `is_correct`).
- Every item MUST use exact top-level keys: `type`, `tf`, `skill`, `level`, `target_band`, `bloom`, `stem`, `options`, `key` (`{"value": null, "tolerance": null, "unit": null, "text": null}` for MCQ/T-F), `solution_steps`, `source_spans`, `check_expr`.

Return JSON: `{"items": [ ... ]}`.
</task>
