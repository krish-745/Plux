# Pre-Seeded Question Bank — Agent Protocol

Any coding agent (Antigravity, Claude Code, Codex) working in `experiments/preSeededQuestionGeneration/` follows this protocol.

## Non-Negotiable Rules
1. **Fresh session per role call**: Every generation, blind solve, checklist judge, escalation, or repair call runs in a fresh session with no shared chat history and ONLY the rendered prompt file as input.
2. **Human gate on skill cards**: All 12 cards in `cards/<skill>.md` must be approved by a person before Track A generation starts.
3. **No network calls in committed code**: Outbound web/browser lookups for Track B happen only at dev time via the agent's browser/search tools. Raw fetched pages go in `work/raw_refs/` (gitignored) and are never committed.
4. **No model names in Python**: Roles and models live in `config/roles.json` only.
5. **Anonymity**: Never include institute, course, professor, or personal names in cards, items, or provenance. Run `scripts/anonymity-check.sh` patterns on all outputs.
6. **Do not modify `app/qgen/`**: Reuse `app/qgen/checks.py` via `PYTHONPATH=.` and add thin adapters in `qgen_cli.py` (such as True/False 2-option support).

## Commands
Run from the repository root with `PYTHONPATH=.`:
```bash
# 1. Run tests (planted mutants + 24 gold items)
PYTHONPATH=. python3 -m pytest experiments/preSeededQuestionGeneration/tests

# 2. Plan slots for Track A or Track B
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/qgen_cli.py plan --track A --skill x_binary_search

# 3. Render prompt files for manual or CLI role execution
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/qgen_cli.py prompt-gen --skill x_binary_search
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/qgen_cli.py check --track A --input work/gen_raw.json
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/qgen_cli.py prompt-solve --input work/checked.jsonl
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/qgen_cli.py tally-solve --input work/checked.jsonl --solves work/solves.json
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/qgen_cli.py prompt-judge --input work/solved.jsonl
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/qgen_cli.py tally-judge --input work/solved.jsonl --judges work/judges.json

# 4. Track B code verification
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/verify_code.py --input work/track_b_adapted.json

# 5. Export final bank (questions.jsonl, questions.csv, kg_rows.json, report.md)
PYTHONPATH=. python3 experiments/preSeededQuestionGeneration/qgen_cli.py export --track A --input work/verified_a.jsonl
```
