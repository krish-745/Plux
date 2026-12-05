# copy-voice test rounds

The v1 to v3 decks include board-photo strings (n11, n13, n18 and others). That feature is parked for later (R-219, P2), so they stay only as test material and as the round history. New rounds use moments from agreed features.

Each round: write the deck, run `scripts/copy-lint.py`, then a blind `fresh-eyes` score (sets shuffled and relabelled, the reviewer told nothing about which is newer). Scores are out of 12 per string. The bar: an average of 10 or more, no 0 on Tone fit or Honest, and at least 70% "yes".

| Round | Date | Lens | Set | Lint errors | Average | Yes | Bar |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2026-11-21 | Copy reviewer, rules as written | `prototype-today.jsonl` (25 strings from the design prototype) | 3 | 8.4 | 44% | Fail |
| 1 | 2026-11-21 | same | `new-v1.jsonl` (skill v1) | 2 | 9.7 | 72% | Fail (average) |
| 2 | 2026-11-21 | Tired student at 1 am, before a mid-sem | `new-v1.jsonl`, scorecard v2 | 2 | 9.8 | 33% | Fail |
| 2 | 2026-11-21 | same | `new-v2.jsonl` (skill v2) | 0 | 10.6 | 78% | **Pass** |
| 3 | 2026-11-21 | Senior UX writer from a top learning app, with the measured patterns | `new-v2.jsonl` | 0 | 10.3 | 44% | Fail (yes share) |
| 3 | 2026-11-21 | same | `new-v3.jsonl` (skill v3) | 0 | 10.4 | 44% | Fail (yes share) |
| 4 | 2026-11-21 | Tired student at 1 am, before a mid-sem | 32 PRD v2 strings, before vs after the copy pass | 16 → 0 | 8.9 → **10.5** | 50% (after) | Fail (yes share); no 0 on Tone or Honest; new wins 27 of 32 |

What each round changed in the skill:

- **After round 1:** the fact, rule, verb rhythm; at most two clauses; end on a move; one wink per wait; Plux is "I". Scorecard: N/A lines by moment, "a slot added only to score scores 1", compare on the same moments.
- **After round 2:** Plux owns her actions in the first person; product words keep one meaning ("check" is a quiz); slots named by what they hold; only claim a cause code detected; moments come from the UI component; Honest is N/A for loading.
- **After the pattern collection:** the measured bar (now the table in `SKILL.md`); buttons and states tiny.
- **After round 3:** "I" only for changes the student didn't ask for, and clipped lines everywhere else (v3's blanket "I" rule added words). Comparisons are by moment: in-app for buttons and states, character lines without the guilt for Plux's lines. The calmer tone wins when tags disagree. Not yet re-scored: round 4 should be the first to use this bar, so its "yes" share isn't comparable with rounds 1 to 3.

- **After round 4:** the reviewer's fixes went into the PRD (an error that gives a move, `_text` slots for plurals, the hello cut to two short lines, no habit overclaim). Not re-scored yet.

**Where it stands:** one passing round (2) out of three. The climb's finish line is two passes in a row, so it isn't finished. Next round: the merged set the round-3 reviewer suggested (v2's clipped beats, plus v3's "I cut" and "I drafted"), scored with the new bar.
