# Plan: pre-seeded question bank, two tracks, run from a coding-agent CLI (Antigravity first)

Status: plan only. Written 2026-11-29 for `experiments/preSeededQuestionGeneration/`. The build is done later with Antigravity CLI; the plan stays agent-agnostic, so Claude Code or Codex can run it too.

## Context
`docs/architecture/question-generation/README.md` designs generate → code checks → blind solver → checklist judge → repair/escalate. It's built in `app/qgen/`, runs on one API model and stopped at a $4 key limit. This experiment builds a seed bank **without API keys**, using subscription CLIs, in two tracks:

- **Track A, generated + LLM judge:** the README's architecture, run by agent CLIs.
- **Track B, referenced (no LLM judge):** questions taken from public sources (GATE / UPSC ESE PYQs, GFG, LeetCode, HackerRank, NPTEL, OpenStax and similar), cited, and verified by **code**. An LLM is used only to reformat or adapt them.

Both tracks export in the format the Funda app already reads (section "Output format"). Nothing is integrated into the app or login now.

## Skills (12 leaf skills, from `kg/`)

| # | Area | Skill id | Name | Lane / source in KB |
| --- | --- | --- | --- | --- |
| 1 | DSA | `x_binary_search` | Binary search | external, `kg/cs/ext/courses/x_l1_dsa.json` |
| 2 | DSA | `x_binary_search_on_answer` | Binary search on answer | external, same |
| 3 | DSA | `x_quick_sort` | Quick sort | external, same |
| 4 | JS | `x_promises_async_await` | Promises/async-await (covers `fetch()`) | external, `x_l1_languages.json` |
| 5 | JS | `x_event_loop` | Event loop | external, same |
| 6 | JS | `x_dom_manipulation` | DOM manipulation | external, `x_l1_frontend.json` |
| 7 | JS | `x_javascript_and_dom_events` | Events | external, same |
| 8 | Maths | `matrix_operations` (multiplication only) | Matrix addition, multiplication and transpose | internal, `kg/common/common/courses/MAX01.json` |
| 9 | Mech | `truss_method_of_joints` | 2D trusses: method of joints | internal, `MEX04.json` |
| 10 | Mech | `normal_shear_stress` | Normal and shear stress | internal, `MEX04.json` |
| 11 | Mech | `dry_friction` | Static and kinetic dry friction | internal, `MEX04.json` |
| 12 | Mech | `area_moment_of_inertia` | Area moments of inertia, parallel-axis theorem | internal, `MEX04.json` |

The KB has no separate fetch leaf, so fetch questions go under #4. Spares: `x_http_https`, `stress_strain_relation`, `beams_frames_loading`.

## Grid and counts
- **Levels:** 3, 5, 7 and 10 (Funda's 1–10 scale). **3 questions per level per skill**, one of each type:
  1. **MCQ:** single-correct by default; multi-correct (`msq`) for about 1 in 4 MCQs, at level 7 or 10 only.
  2. **Numerical (subjective, one numeric answer):** value, unit and tolerance; `check_expr` is mandatory so code recomputes the key. For JS, "how many times does X log", "what is the length after…", "at what index…".
  3. **True/False:** an `mcq` with exactly 2 options ("True", "False"); the misconception named on the wrong one.
- **Per track:** 12 skills × 4 levels × 3 = **144 questions**. Both tracks together: **288**.
- **Level definitions** (`config/difficulty.md`), mapped onto the existing bands so `app/qgen` checks apply:
  - **3 (easy):** recall or a one-step use of one fact. Bloom: remember or understand.
  - **5 (medium):** 2 steps, a typical exercise. Bloom: apply.
  - **7 (medium-high):** 3+ steps, or a choice between similar cases, or a short code trace. Bloom: analyse.
  - **10 (hard):** an edge case, invariant, worst case, interleaved async ordering, or a combined loading case; GATE 2-mark or LeetCode-hard style. Bloom: evaluate.
- **Engine scale:** Funda maps difficulty as `round(1 + 9·d)` (`prototype/api/qgen_bank.py` `kg_row`), so the store holds d = (L−1)/9: level 3 → 0.222, 5 → 0.444, 7 → 0.667, 10 → 1.0. The level is only a prior; it gets calibrated later from real answers (README §2.2).

## Track A: generated, LLM as judge (the README's pipeline)

### Models per role
Every role is a line in `config/roles.json`: either a CLI command template, or `manual` (the agent opens a fresh chat or sub-task with the prompt file and saves the JSON reply). No model names go in code. The README's single-model rule (§2.4, §11) came from the PS runtime's one `LLM_MODEL`. An offline seed run isn't bound by it, so a **cross-family jury** is used, which is the survey's own fix for self-preference. This departure gets flagged in the experiment README.

| Role | Default (pick from the Antigravity model menu) | Notes |
| --- | --- | --- |
| Card writer | strongest model (Gemini Pro or Claude Opus) | once per skill |
| Generator | Claude Sonnet, or Gemini Flash if Sonnet is missing | 6 candidates per call (2 levels × 3 types) |
| Blind solver ×2 | Gemini Pro, options permuted | never sees the key, solution or misconceptions |
| Checklist judge ×2 | Gemini Pro + Claude (a different family from the generator), criteria permuted | evidence first, verdict after; a 3rd vote only on a split |
| Escalation | strongest model, high thinking, blind to earlier votes | only on a 2–1 split on a hard criterion |
| Repair | the generator model | once, soft criteria only; `skill_fit` is never repaired (§11) |

Rule for every role: **one fresh session per call**, no chat history, and only the prompt file as input. That keeps the roles independent and the token count small.

### Grounding: skill cards
`cards/<skill>.md` holds about 2,000 tokens in numbered chunks `[c1]…[c8]` (definitions, formulas, canonical code, common misconceptions). External skills draw on MDN, CLRS-style open notes or OpenStax. Internal skills (#8–12) may read `kg/common/common/notes`, which are `dev_only`: paraphrase them, never copy, and pass the `scripts/anonymity-check.sh` patterns. **A person approves all 12 cards before generation starts.** `source_spans` must quote the card, and code checks the quote (`quote_score` ≥ 0.9).

### Steps per skill
1. `plan`: write the slot list (skill × level × type × 1.5 candidates).
2. `gen`: 2 calls (levels 3+5, then 7+10), 6 candidates each.
3. `check` (code): schema, key count, true/false shape, options unique, no length cue, no leak, `check_expr` recomputes the key, quotes in the card, near-duplicate check (4-gram Jaccard), anonymity. The seeded shuffle is done by code.
4. `solve` ×2 blind: code compares with the key. Both miss → reject; one miss → a 3rd solve, majority decides.
5. `judge` ×2: 7 criteria from `app/qgen/schema.py` `CRITERIA`. Hard: grounded, distractors, solution. Soft: skill_fit, clear_stem, no_cue, band_fit. Code tallies, escalates or repairs.
6. `fill`: if a skill × level × type slot is empty, one more generation round (at most 2).
7. `export` + `report.md`: acceptance by stage, reasons, flip rate per criterion, solver agreement, calls.

## Track B: referenced questions, no LLM judge

### Sources and what the PS allows
PS §2 (line 45) says: "use only publicly available institute information, **openly licensed content**…". So sources fall into two groups:

| Source | Licence position | How we use it |
| --- | --- | --- |
| NPTEL / SWAYAM (CC BY-SA), OpenStax (CC BY), MIT OCW (CC BY-NC-SA), Open Data Structures (CC BY), MDN (CC BY-SA) | open | Verbatim or adapted text allowed, with attribution and licence on the item. **Preferred** |
| GATE PYQs (IITs), UPSC ESE PYQs | public, but not openly licensed | Link + exam/year/Q-no as `reference`; ship an **isomorphic rewrite** (new numbers and wording, same concept), not the original text. The official answer key backs the check |
| GFG, LeetCode, HackerRank | copyrighted; their ToS forbid scraping and republishing | Link only as "inspired by"; ship an **original** problem on the same idea. The agent reads pages by hand through its browser tool; no scraper is committed |

The NC question (README decision 1) and PYQ variants (decision 3) still need the product lead. The licence gate is config: `open` only, or `open` + `rewrite_of_public`. Default: both, marked per item, so the product lead can filter later.

Outbound calls happen **only at dev time, by the agent's browser or fetch tool**. No product code makes a network call (CLAUDE.md rule). Raw fetched text goes to `work/raw_refs/` (gitignored, never shipped).

### Pipeline (code is the judge)
1. **Find** (agent + web): for each skill × level, 4–5 candidate references. Record URL, source, exam/year/Q-no, licence, the source's difficulty label, and the official answer if there is one.
2. **Adapt** (LLM, one call per 6 items): convert to the Funda schema. Allowed edits: reformat; isomorphic rewrite with new numbers; turn a numeric into an MCQ by adding distractors from named misconceptions; true/false from a stated fact. It must output `check_expr` (numeric), `code` plus `expected_output` (JS/DSA traces), or `key_source` (where the key comes from).
3. **Verify (code only, no LLM):**
   - Numeric: `safe_eval(check_expr)` equals the key within tolerance. For a rewrite, the expression must use the new numbers from the stem.
   - Code items: run the snippet (`node` for JS with a fake DOM stub such as `linkedom` if needed; `python3` for DSA) in a temp dir with a timeout. Stdout must equal the key.
   - Unchanged PYQ: the key equals the official key.
   - MCQ: exactly one key (or ≥1 for msq), shape checks, no length cue, no leak, and duplicate check against Track A and Track B.
   - True/false: the statement is backed by a quoted span from an open source, or by a computation.
   - Licence present; attribution string built; anonymity patterns clean.
   - **Anything code can't verify** (a conceptual MCQ whose key isn't computable or official) is dropped from Track B or sent to Track A's judge. It is never shipped unchecked.
4. **Difficulty prior:** GATE 1-mark → 5, 2-mark → 7 or 10; LeetCode/GFG Easy → 3, Medium → 5–7, Hard → 10; ESE by marks. A person can override.
5. `export` + `report.md`, same as Track A, plus a licence table.

## Output format (both tracks; what Funda reads)
`out/questions.jsonl`: one row per question, shaped like a `question_candidates` row (`app/qgen/migrations/001_question_candidates.sql`), so a later loader can insert it and `qgen_bank.kg_row` serves it unchanged:

```
id            "qg_" + hash(type, stem, options, key)   (Track B: "qr_")
skill         leaf skill id                (table above)
band          easy | medium | hard         (level 3 → easy, 5/7 → medium, 10 → hard)
type          mcq_single | mcq_multi | numeric        (true/false = mcq_single with 2 options, plus item.tf = true)
lane          "bank"
status        verified (passed pipeline) | reviewed (a person read it)
difficulty    (level − 1) / 9
item {
  stem, code (optional snippet), options[{text, is_key, misconception}]  (code-shuffled),
  key {value, tolerance, unit, text}, solution_steps[], source_spans[{chunk_id, quote}],
  bloom, target_band, check_expr, level (1–10)
}
verdicts      Track A: every vote, split, escalation | Track B: {"code_verified": [...check names]}
solver        Track A: blind solves | Track B: {}
checked_answer
provenance {
  track: "A" | "B", tests: [skill], card_version | reference {url, source, exam, year, qno, licence,
  attribution, relation: verbatim | isomorphic_rewrite | inspired_by}, roles {role: cli + model},
  prompt_version, created_by_agent
}
usage         calls, tokens where the CLI reports them
created_at
```

Also `out/questions.csv` (flat, for reading) and `out/kg_rows.json` (the `kg_row` shape: `format` mcq/msq/numeric, `question_text`, `difficulty` 1–10, `options`, `answer`, `solution`, `source`).

## Folder layout
```
experiments/preSeededQuestionGeneration/
  PLAN.md                this plan
  README.md              how to run, decisions, results
  AGENTS.md              the protocol any agent follows (GEMINI.md / CLAUDE.md just point here)
  config/skills.json     the 12 skills with KB path, lane, type mix
  config/roles.json      role → CLI template or "manual", model, thinking level
  config/difficulty.md   levels 3/5/7/10
  config/sources.json    Track B allowed sources, licence class, difficulty mapping
  prompts/               static.md (from app/qgen/prompts/static.md + levels + true/false),
                         card.md, generate.md, solve.md, judge.md, repair.md, escalate.md,
                         find_refs.md, adapt.md
  schema/                item, solve, judge, reference JSON Schemas
  cards/                 12 skill cards (approved by a person)
  qgen_cli.py            stdlib orchestrator; imports app/qgen/checks.py with PYTHONPATH=.
  verify_code.py         Track B runners (safe_eval, node, python, with timeouts)
  tests/                 planted-defect tests + gold items, written first
  work/                  prompts, raw replies, raw_refs (gitignored)
  out/                   questions.jsonl, questions.csv, kg_rows.json, rejects.jsonl, report.md
```

Reuse from `app/qgen/checks.py` (stdlib only): `check_shape`, `check_key`, `check_options`, `check_leak`, `check_numeric`, `safe_eval`, `quote_score`, `near_duplicate`, `shuffle_options`, `permute`, `item_hash`. Add a thin adapter for true/false, because `check_key` wants 3–6 options. `app/qgen` itself doesn't change.

## Token and call estimate
**Track A** (≈ 144 / 0.65 ≈ 220 candidates):
- Per candidate: ≈ 21k input + 4.2k output (a shared prefix of rules 1.5k + card 2k on every call; gen 0.8k/0.7k; solve ×2.1 8.4k/1.3k; judge ×2.3 plus escalation and repair 12k/2.2k).
- Total ≈ **4.6M input + 0.9M output**. Agent CLI overhead is roughly 2× the input, so plan for **≈ 10M**.
- Calls: ≈ 25 gen + 12 cards + 45 solve (batches of 10) + 55 judge + about 20 repairs or escalations ≈ **160 sessions**.

**Track B:**
- Find: ≈ 12 × 4 web sessions, ≈ 30k tokens each (pages are large) ≈ 1.5M.
- Adapt: ≈ 30 calls × 8k ≈ 0.25M.
- Verify: code only, 0 tokens.
- Total ≈ **2M tokens, ≈ 80 sessions**.

**Both tracks: ≈ 12M tokens, ≈ 240 sessions.** That should fit in Google AI Pro credits through Antigravity. Wall time: about 4–6 hours sequential, or about 2 hours at 3–4 parallel sessions, depending on rate limits.

## Build order (each step has its check first)
1. `tests/`: planted mutants caught 100% (two keys, wrong T/F key, key longest, leak, missing quote, `check_expr` mismatch, units dropped, JS snippet whose output ≠ key, missing licence or reference). 24 hand-written gold items (2 per skill) pass.
2. Config, prompts, schemas, `qgen_cli.py`, `verify_code.py`.
3. Cards for 12 skills → a person approves them.
4. Pilot on 1 skill per track (`x_binary_search` A, `dry_friction` B). A person reads every output; failures become new mutants.
5. Full run of both tracks, then `fill`, then `export`.
6. Audit: 20 Track A items, stratified (half pass, half fail), labelled by a person. Report κ per criterion (bar ≥ 0.6) with raw agreement. Also 20 Track B items read for defects (bar ≤ 5%).
7. Compare A vs B in `report.md`: acceptance rate, defects found in audit, tokens per accepted item, time.

## Verification
- `PYTHONPATH=. python3 -m pytest experiments/preSeededQuestionGeneration/tests` passes.
- `out/questions.jsonl`: exactly 3 per skill × level per track (one MCQ, one numeric, one T/F); every row passes `check` again; every Track B row has a reference and licence; anonymity patterns clean.
- `out/kg_rows.json` rows have `difficulty` in {3, 5, 7, 10} and `format` in {mcq, msq, numeric}.
- The audit numbers are in `report.md`.

## Decisions to flag (not for this experiment to decide)
- Cross-family jury vs the README's one-model rule (fine offline; product runtime unchanged).
- PYQ rewrites and "inspired by" items vs PS §2 "openly licensed": product lead (README decisions 1, 3).
- Whether `verified` items count toward mastery: README decision 7.
