# Pre-Seeded Question Bank Experiment

Two-track, API-key-free question bank generation for 12 leaf skills across 4 difficulty levels (3, 5, 7, 10) and 3 item types (MCQ, Numerical, True/False):

- **Track A (Generated + LLM Judge)**: Implements `docs/architecture/question-generation/README.md` (generate → code checks → blind solver ×2 → cross-family checklist judge ×2 → escalation/repair) using subscription coding-agent CLIs. Target: 144 items.
- **Track B (Referenced + Code Judge)**: Sources public/openly licensed problems (NPTEL, OpenStax, MIT OCW, Open Data Structures, MDN, GATE/ESE isomorphic rewrites, GFG/LeetCode/HackerRank inspired originals) and verifies them purely by code (`safe_eval`, `python3`, `node` + fake DOM stub). Target: 144 items.

See [PLAN.md](PLAN.md) for the full design and [AGENTS.md](AGENTS.md) for the agent execution protocol.

## Layout
- `config/`: `skills.json` (12 skills), `roles.json` (role → CLI/manual mapping), `difficulty.md` (levels 3/5/7/10), `sources.json` (Track B licences & difficulty mapping).
- `prompts/`: shared `static.md` + role prompts (`card.md`, `generate.md`, `solve.md`, `judge.md`, `repair.md`, `escalate.md`, `find_refs.md`, `adapt.md`).
- `schema/`: JSON schemas for items, solves, judges, and Track B references.
- `cards/`: 12 grounded skill cards (`[c1]`..`[c8]`, ~2k tokens each). **Requires human approval before Track A generation.**
- `qgen_cli.py`: stdlib orchestrator (reuses `app/qgen/checks.py`).
- `verify_code.py`: Track B code-only verifier (`safe_eval`, `python3`, `node` + DOM stub).
- `tests/`: planted-defect mutant tests (100% catch rate) + 24 hand-written gold items (2 per skill).
- `work/`: gitignored intermediate prompts, raw replies, and raw references.
- `out/`: exported `questions.jsonl`, `questions.csv`, `kg_rows.json`, `rejects.jsonl`, and `report.md`.

## Decisions Flagged for Product Lead
1. **Cross-family jury (Track A)**: Offline seed run uses a cross-family judge jury (different family from generator) to reduce self-preference; product runtime remains single-model (`LLM_MODEL`).
2. **Track B licences**: Default gate allows `open` (including MIT OCW CC BY-NC-SA) + `rewrite_of_public` (GATE/ESE isomorphic rewrites) + `inspired_by` (original problems). Every item records `licence_class` and `relation` so the product lead can filter to `open_only` or exclude NC items later (README decisions 1 & 3).
3. **Mastery gating**: Items export as `status: "verified"`; whether `verified` items count toward mastery before human `reviewed` sign-off remains README decision 7.

## Quick Verification
```bash
PYTHONPATH=. python3 -m pytest experiments/preSeededQuestionGeneration/tests
# or with stdlib unittest:
PYTHONPATH=. python3 -m unittest discover -s experiments/preSeededQuestionGeneration/tests -v
```
