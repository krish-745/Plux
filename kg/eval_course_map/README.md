# Course-to-skill mapping: tests and evals

Question: when a teacher adds a course (name and topics), which existing skills do its topics teach? This folder holds
the harness used to pick the numbers (shortlist size, picks per topic, cut-offs) by test, not by guess.

Run (needs the seed folder and a `.env` with the LiteLLM settings; answers and embeddings are cached in `cache/`):

    FUNDA_SEED=<repo>/seed_data FUNDA_ENV=<repo>/.env uv run --project kb python kg/eval_course_map/run_stage1.py

Sets (44 real internal courses, 24 cs, 10 me, 10 econ, split into a tune half and a report half by hash order):
- **D0**: the real course names and topic names. Gold = the topic's real skills in the seed.
- **D1**: the same courses reworded by another model (blind to the skills), with a one-line description per topic.
- **D2**: 36 invented off-subject courses (`clear` and `near`). Gold = no skill; the right answer is "unmapped".

Rules: tune on the tune half only; report once on the report half, with the targets written before. Skill vectors
come in two kinds: `name` (name and aliases only) and `ctx` (the production search row, with the held-out course's
topic names removed so the gold topic can't leak into its own skills' vectors).

Numbers are in RESULTS.md.
