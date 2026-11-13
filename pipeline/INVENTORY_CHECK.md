# Task: say which course each raw file is from, by its content

`<graph>` in a path is the graph being built (`cs` or `me`); the dispatcher fills it in.

You get one batch file `work/<graph>/inventory/batches/bNN.json`. Each item has `id`, `path`, `ext`, `pages`, and either
`text` (the start of the file) or `image` (a PNG of its first page, path relative to the repo root).

File names and folders are often wrong or meaningless. **Judge from the content.** Use the path only as a hint,
and only when the content says nothing (then confidence is `low`).

Course list: `work/<graph>/inventory/catalogue.txt` (code and title). Match by the code printed on the page, or by the
title, or by the subject matter when neither is printed. Exam papers usually print the code and title in the header.

For every item, write one JSON line to `work/<graph>/inventory/out/bNN.jsonl` (same NN). Use the Write tool once, with all lines:

```json
{"id": "...", "course": "ME2101", "kind": "pyq", "exam": "ESE", "year": "2024", "level": "btech", "topic": "rigid body dynamics", "confidence": "high", "evidence": "header: Dynamics (ME2101) End Semester"}
```

| Field | Values |
| --- | --- |
| `course` | A code from the catalogue. If the page shows only an old code not in the catalogue (e.g. `ME-231`, `CS 202`), write `old:ME231`. If no course fits, `""`. |
| `kind` | `pyq` (exam/quiz paper), `solution` (paper or tutorial with worked answers), `tutorial`, `assignment`, `slides`, `notes` (handwritten or typed notes), `book` (textbook chapter or whole book), `syllabus`, `lab`, `other` |
| `exam` | `MSE`, `ESE`, `quiz1`, `quiz2`, `quiz`, `tut1`, `tut2`... or `""` |
| `year` | Four-digit year printed on it or in the path, else `""` |
| `level` | `btech`, `mtech`, `msc`, `phd`, `unknown`. M.Tech/Ph.D. papers usually say so in the header or use 5xx/6xxx/7xx codes |
| `topic` | 2 to 6 words naming what the file covers (e.g. `doubly linked lists`, `lathe and milling`) |
| `confidence` | `high` (code or exact title on the page), `medium` (subject matter clearly fits one course), `low` (guess, or from the path only) |
| `evidence` | At most 15 words. **Never write the institute's name, a person's name or a roll number.** |

Rules:
- One line per item, every item, same `id`. Do not skip any.
- Open every `image` with the Read tool. Do not guess an image item from its path when you can read the page.
- Semester 1-2 courses have paired codes (ME1102 = ME1202, ME1101 = ME1201, CH1101 = CH1201, PH1101 = PH1201, CE1101 = CE1201, EE1101 = EE1201). Write the code printed on the page.
- Do the whole batch now. Do not stop to report progress before the output file is written.
