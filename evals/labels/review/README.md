# Labelling with the review page

Two people label every set: tech-pm and the product lead. Each of you labels on your own and never sees the other's answers. The page runs on your laptop, makes no network calls and saves after every click.

## Label

```sh
python -m evals.labels.review --rater tech-pm          # or --rater product-lead
```

Your browser opens the page. Pick a set on the left, read the item and answer:

| Key | Does |
| --- | --- |
| `1` `2` `3` | Answer and go to the next item |
| `D` or `→` | Skip for now |
| `←` | Back |
| `U` | Undo this answer |
| `N` | Write a note (optional). `Ctrl+Enter` saves it and moves on |

Notes say why in a few words. Never write a name, email or roll number; the page refuses them. Stop any time with `Ctrl+C`, and you'll pick up where you left off.

Your answers go to `evals/labels/ratings/<set>/<your-handle>.jsonl`. Git ignores that folder, so your answers stay on your laptop. **Keep them there until both of you have finished the set.** If one of you could read the other's file first, the agreement score would mean nothing. Once you've both finished, each of you runs `git add -f evals/labels/ratings/<set>/<your-handle>.jsonl`, commits and pushes. Then run `merge`.

Held-out answers go to the local sealed folder (`evals/out/label_packs/sealed/review/`) and are never committed. When you're both done, each of you hands your sealed file to the evaluator owner, who puts both copies in their own sealed folder and runs `merge` there. Nobody tunes on held-out answers.

The Plux sets say "wait for rubric". Their question and choices are drafts, so don't label them until the product lead confirms them in `sets.json`.

## Build the packs first (once per machine)

The T123 sheets are committed. The packs are built locally and come out the same every time:

```sh
python -m evals.labels.packs
python -m evals.t190.run --rater-handle tech-pm --rater-handle product-lead
```

## Score, after both of you finish

```sh
python -m evals.labels.review merge
```

`merge` copies tech-pm's answers into `label` and the product lead's into `label_b` in the T123 sheets, writes the packs' `ratings.jsonl`, and prints the scoring commands:

- T123 (G-EDGE, G-TAG): rerun `evals.data_quality` on v55 (the command is in `evals/t123/README.md`).
- Packs: `python -m evals.labels.agreement --input <ratings.jsonl> --batches <batches.jsonl>`.
- T190: `python -m evals.t190.ship`. Only drafts that both of you approve ship, as practice.

The sets and their answer choices live in `sets.json`. Change a rubric there, never in the code.
