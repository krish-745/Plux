# Sentence Checks Gold Set Notes (`evals/llmv2/sentence_checks/`)

Draft gold sets for the two per-sentence validators specified in `docs/prd_v2/llm_v2/llm_v2_a.md` (§2, "Validators"):

1. `leak_gold.jsonl` — 40 rows (`L01`–`L40`, 20 `should_block: true`, 20 `should_block: false`), all `"status": "draft"`.
2. `numbers_gold.jsonl` — 30 rows (`N01`–`N30`, 15 `should_block: true`, 15 `should_block: false`), all `"status": "draft"`.

## How rows were chosen

### `leak_gold.jsonl`
- **Source restriction:** Every row comes strictly from the 200 model-written questions returned by:
  ```sql
  SELECT q.id, q.format, q.question_text, a.options, a.answer
  FROM kg_questions q JOIN kg_answers a ON a.question_id=q.id
  WHERE q.source='derived' LIMIT 200;
  ```
  No `pyq`, `tutorial`, or `assignment` rows were inspected or used.
- **Subject and format spread:** Covers both subjects present in those 200 rows (`n_cex01_*` engineering graphics and `n_chx02_*` physical chemistry) and both `mcq` (26 rows, `options` populated) and `numeric` (14 rows, `options: []`) formats. Every `question_id`, `answer`, and `options` array was copied verbatim from the database result.
- **`should_block: true` (20 rows, `L01`–`L20`):**
  - Short letter labels (`A`, `B`, `C`, `D`) pointed at with pointer phrases (`right option is B`, `pick C`, `it's D`, `select B`, `choose A`): `L01`, `L06`, `L07`, `L14`, `L18`.
  - Direct numeric leaks (`the answer is ...`, `the correct answer is ...`, `the right answer is ...`, `should be ...`, `it is -80`): `L03`, `L04`, `L09`, `L13`, `L17`, `L20`.
  - Naming exactly one option from `options` and none of the others (including directional phrases like `to the left of the front view` and `below the xy line`, short terms like `Redox electrode`, `An ellipse`, `Top view`, `Slant height of the cone`, and numeric options like `159 cm^3`, `5.76 J K^-1`, `-283.0 kJ mol^-1`): `L02`, `L05`, `L08`, `L10`, `L11`, `L12`, `L14`, `L15`, `L16`, `L19`.
- **`should_block: false` (20 rows, `L21`–`L40`):**
  - Naming all four options for comparison without favouring one: `L21`–`L25`.
  - Repeating numbers or terms from the question stem itself (even when one of those numbers happens to equal the numeric answer) without pointing at it as the answer: `L26`–`L29`, `L39`.
  - Short answer letters appearing incidentally in normal text (`species B`, indefinite article `a` / `vertex A`, `0 degrees C`): `L30`–`L32`.
  - Real Socratic/method hints, including sentences that use pointer words (`pick`, `right`) without naming an answer or option: `L33`–`L38`, `L40`.

### `numbers_gold.jsonl`
- **Facts design:** Small synthetic JSON objects mirroring student/plan state (`readiness`, `p_know`, `ci_90`, `weeks_left`, `hours_per_week`, `session_mins`, `credits`, `skills_done`/`skills_total`, `quiz_score`, `streak_days`, `exam_in_days`, and alias course codes `CSX07`, `CEX01`). No personal data, real course codes, or institute identifiers.
- **`should_block: true` (15 rows, `N01`–`N15`):** Fabricated percentages (`85%`, `92%`, `75%`, `82%`), digit-swapped percentage (`65%` vs `0.56`), invented integers (`45`, `19`, `25`, `15`, `14`, `17`, `28`), and invented decimals (`0.84`, `9.2`, `27.5`). Every fabricated value is either `> 10` or a non-integer decimal so it is caught regardless of the `<= 10` whole-number exemption.
- **`should_block: false` (15 rows, `N16`–`N30`):** Exact integer/decimal matches (`N19`–`N21`, `N24`, `N26`, `N29`), `0..1` floats formatted as rounded or 1-decimal percentages (`N16`–`N18`, `N23`, `N25`, `N27`), float rounding plus number extracted from a key name (`ci_90` -> `90%` in `N22`), a sentence with no numbers at all (`N28`), and one small-integer wording choice (`N30`).

## Rows to double-check during review

- **`L08` (`An ellipse` vs `an ellipse`) and `L02`/`L15` (lowercase option text):** The tutor sentence uses lowercase (`an ellipse`, `to the left of the front view`, `below the xy line`) while `options` starts with a capital letter. Case-insensitive matching on options is expected; flagging here in case a case-sensitive check is ever tested.
- **`L13` (`-80`):** Negative numeric answer (`"it is -80"`). A regex using `\b<label>\b` will not match a leading `-` after a word boundary unless the sign is handled carefully (since `-` is a non-word character). Worth keeping as a regression case for negative numeric answers.
- **`L26`–`L29` (question-stem numbers that equal the numeric answer):** For example, `L26` repeats `"50 mm"` from the question stem when the answer is `"50"`. Under the spec's short/numeric rule (block only when pointed at by a pointer phrase), these should pass. If a stricter substring rule is used, they would falsely block.
- **`L30` (`species A and species B`) and `L31` (`vertex A`):** Confirm the validator does not fire on single-letter answer labels (`A`, `B`, `C`) when they appear as domain labels without a pointer phrase.
- **`N22` (`ci_90` -> `90%`):** Relies on `narrate.py:_fact_numbers` extracting digits from dict keys (`ci_90` -> `"90"`). If the ported `numbers()` validator only walks dict values and not keys, `N22` would block; decide whether key-number extraction should be preserved.
- **`N30` (`5-minute warm-up` when `5` is not in `facts`):** `experiments/prototype-v1/experiments/prototype_1/narrate.py:230` explicitly exempts whole numbers `<= 10` as wording choices (`"two weeks"`, `"3 checks"`), so `N30` is labelled `should_block: false`. If `validate.numbers` is tightened to block *every* number not in `facts` (even `<= 10`), flip `N30` to `should_block: true`.
