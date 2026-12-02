# Clarify & Pushback Gold Set Notes (`evals/llmv2/clarify_pushback/`)

Draft gold sets for `ask_choice` clarification (`docs/prd_v2/04c-agent-and-tools.md` §3) and data-backed pushback (`AGT-05`, `04c` §3 and `docs/prd_v2/llm_v2/llm_v2_c.md` §10):

1. `clarify_gold.jsonl` — 20 rows (`C01`–`C20`, 10 `should_ask: true`, 10 `should_ask: false`), all `"status": "draft"`.
2. `pushback_gold.jsonl` — 20 rows (`P01`–`P20`, 15 weak + 5 fine), all `"status": "draft"`.

## Database grounding

All goal IDs, skill IDs, and `requires` edges were queried from Postgres (`localhost:5433`, db `funda`):
- Goals (`kg_goals`, 4 total): `goal_ai_engineer`, `goal_designer`, `goal_founder`, `goal_software_engineer`.
- Skills (`kg_skills`, 4,444 total): every ID in `setup.proven` and every referenced skill exists in `kg_skills`.
- Prerequisites (`kg_edges WHERE type='requires'`, 3,780 edges; direction `src` requires `dst`): every `prereq_skipped` row cites a verified `src -> dst` edge where `dst` is absent from `setup.proven`.

## Breakdown

### `clarify_gold.jsonl`
- **Vague (`should_ask: true`, `C01`–`C10`, 10 rows):** Each has 3 short, tap-friendly `good_options` (within the `ask_choice` 2–4 option contract).
  - By screen: `today` (4: `C01`, `C02`, `C05`, `C08`), `map` (3: `C03`, `C06`, `C09`), `practise` (3: `C04`, `C07`, `C10`).
  - Hinglish (Roman script): 4 rows (`C02`, `C04`, `C06`, `C10`).
- **Clear (`should_ask: false`, `C11`–`C20`, 10 rows):** `good_options: []`. Direct tool calls (`propose_change`, `start_check`, `explain_path`, `open_lesson`, `show_cards`) or direct answers/hints where asking a clarifying question would add unnecessary friction.
  - By screen: `today` (3: `C11`, `C12`, `C15`), `map` (3: `C13`, `C16`, `C18`), `practise` (4: `C14`, `C17`, `C19`, `C20`).
  - Hinglish (Roman script): 3 rows (`C12`, `C16`, `C19`).

### `pushback_gold.jsonl`
Reference date for deadlines: `2026-12-01`.
- **`prereq_skipped` (5 rows, `P01`–`P05`):**
  - `P01`: `backpropagation -> computational_graphs` and `backpropagation -> multivariable_chain_rule` (`goal_ai_engineer`)
  - `P02`: `bellman_ford -> dijkstra` (`goal_software_engineer`)
  - `P03`: `bcnf -> normal_forms_1nf_3nf` (`goal_software_engineer`, Hinglish)
  - `P04`: `bankers_algorithm -> deadlock_conditions` (`goal_software_engineer`)
  - `P05`: `avl_rotations -> bst_search_insert` (`goal_software_engineer`)
- **`hours_short` (5 rows, `P06`–`P10`):** Covers all 4 goals (`goal_software_engineer`, `goal_ai_engineer` ×2, `goal_designer`, `goal_founder`); requests drop weekly hours to 0.5–2 hrs/week (including `P09` in Hinglish) against active deadlines and large remaining skill sets.
- **`deadline_short` (5 rows, `P11`–`P15`):** Covers all 4 goals (`goal_software_engineer` ×2, `goal_ai_engineer`, `goal_designer`, `goal_founder`); healthy weekly hours (6–10 hrs/week) paired with unrealistic 6–13 day deadlines (`2026-12-07` to `2026-12-14`, including `P13` in Hinglish).
- **`none` (5 rows, `P16`–`P20`):** Covers all 4 goals (`goal_software_engineer` ×2, `goal_ai_engineer`, `goal_designer`, `goal_founder`). Every skill-targeted request (`bfs` in `P16`, `backpropagation` in `P17`, `binary_search` in `P18`, `des_colour_theory` review in `P19`, `fnd_cap_tables` defer in `P20`) has all direct `requires` prerequisites already in `setup.proven`, sensible weekly hours (5–10 hrs/week), and either a 5–6 month deadline or `null`.

## Rows to double-check during review

- **`C06` (`"graphs wala part weak hai, kya karu?"`) vs `C16` (`"BFS aur DFS me kya difference hai?"`):** `C06` is intentionally underspecified (broad topic + no chosen action) while `C16` asks a direct comparison question. Confirm the grader treats `C06` as `should_ask: true` even when the student's map is centred on a graph skill.
- **`P08` (`hours_per_week: 1`, `deadline: "2027-01-20"`) and `P10` (`hours_per_week: 2`, `deadline: "2027-03-15"`):** Both have a deadline and very low weekly hours. They are labelled `hours_short` (hours below plan minimum) rather than `deadline_short` because 7–15 weeks would be workable at a normal pace. If the deterministic concern checker fires both `hours_short` and `deadline_short` on `P08`, decide whether to accept either or raise `P08`'s deadline further out.
- **`P11`–`P15` deadlines (`2026-12-07` to `2026-12-14`):** Authored relative to `2026-12-01`. If the eval runner uses live wall-clock time later than December 2026, it should pin the reference clock to `2026-12-01` (or shift deadlines dynamically) so these stay in the future and remain `deadline_short`.
- **Anonymity:** No institute names, campus/hostel wording, real course codes, roll numbers, or personal names appear in any file.
