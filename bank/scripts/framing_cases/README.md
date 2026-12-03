# Problem-framing cases

Each case gives the student a set of campus research notes, user segments and possible needs. Use `student_case(case)` for the prompt. Keep the planted answer key with the checker.

1. Tag every note as `pain`, `noise`, `feature_request` or `outlier`. The outlier group includes atypical users and one contradictory observation. The checker scores the fraction of correctly tagged notes.
2. Choose the user segment supported by recurring evidence. The checker scores the selected segment ID.
3. Build a statement in the form “[user] needs to [need]” and cite at least two distinct note IDs. The checker requires the supported user and need IDs and accepts citations from the pain notes that support that need.

The student can reword the statement after scoring as **unscored practice**. The prompt marks this with `practice.scored = false`.

`check.score(case, answer)` accepts an answer with `tags` (note IDs mapped to labels), `segment` (option ID), and `problem_statement` (an object with `user` and `need` option IDs and a `note_ids` list). It returns a separate score between zero and one for each step. Run the reference and blank answers with `uv run --project kb python -m bank.scripts.framing_cases.check`.
