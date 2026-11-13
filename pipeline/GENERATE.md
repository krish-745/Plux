# Task: write questions from notes, and solutions, for one batch

`<graph>` in a path is the graph being built (`cs` or `me`); the dispatcher fills it in.

You get one batch file `work/<graph>/08_gen/in/<NAME>.md`. Write your answer to `work/<graph>/08_gen/out/<NAME>.jsonl` (same name, `.jsonl`) with the Write tool, once, one JSON object per line. Do the whole batch now. Do not stop to report progress before the file is written.

The batch holds either notes (`=== note id=...`) or exam questions (`=== question id=...`). The text came from OCR, so it may have broken formulas or missing figures.

## Notes batch: one objective question per note

For every note, one line:

```json
{"from": "<note id>", "format": "mcq", "text": "Question text", "options": ["...", "...", "...", "..."], "answer": "B", "solution": "Why B is right and why each other option is wrong."}
```

- `format` is `mcq` (exactly 4 options, one right, `answer` is one letter A-D), `msq` (4 options, one or more right, `answer` is a list such as `["A", "C"]`) or `numeric` (no `options`, `answer` is a number as a string, such as `"12"` or `"0.25"`).
- Test understanding of the note's main idea, not trivia (no "which slide", no lecturer, no page numbers). A student who learnt the note should get it right; one who didn't should not.
- The question must make sense on its own, without the note. Don't write "according to the note".
- Wrong options must be plausible mistakes a student would make.
- If the note has nothing testable (a title slide, a reading list, administration), write `{"from": "<note id>", "skip": "reason in a few words"}`.

## Questions batch: a solution for every question

For every question, one line:

```json
{"qid": "<question id>", "answer": "short final answer", "solution": "worked solution, step by step"}
```

- `answer`: the final result in a few words, a number, or the option letter if the question is already multiple choice. For a proof, one line naming the key idea.
- `solution`: the full working a student needs. Use LaTeX inside `$...$` for maths.
- Never rewrite the question or change its format. Solve it as asked.
- If the question cannot be solved from its text (the figure, table or data it refers to is missing, or the OCR is garbled), write `{"qid": "<question id>", "unsolvable": "what is missing"}` and no other fields. Never invent the missing data. `link.py` then drops that question from the graph.

## Rules for both

- One line per item, every item, in batch order. Do not skip any id.
- Check every answer key twice: solve the question again from scratch before writing the line.
- Never write a person's name, the institute's name or a roll number.
- The file must be valid JSON lines: escape backslashes in LaTeX (`\\frac`), no trailing commas.
