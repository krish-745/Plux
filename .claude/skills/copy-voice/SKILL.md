---
name: copy-voice
description: Write and score Plux's in-product copy against the house bar (tiny literal states, the student's own numbers, no guilt). Load before writing or reviewing any string a student sees (buttons, empty states, reactions, plan changes, errors, Plux's lines), and on every change that adds or edits copy.
---

# copy-voice: does this sound like Plux, and would it ship?

Two checks, cheapest first:

1. **Mechanics:** `scripts/copy-lint.py <deck.jsonl>` (no model, free, runs in CI). It catches `!`, banned phrases, dashes, hard-coded numbers, Hinglish gender and length.
2. **Taste:** the scorecard below. It's scored blind by the `fresh-eyes` agent, never by the writer.

The rules and the string deck live in `docs/prd_v2/research/05b_copy_voice.md` (§8.2 tone by moment, §8.3 the deck, §8.4 the rules). Read them first. This file adds only how to write and how to score.

**The bar, in one line:** a tiny, literal lesson voice, the student's own numbers, and no guilt. It comes from measuring 40 strings of one leading consumer learning app (2026-11-21, no real screens yet, so direction, not exact targets):

| What the best apps do | Plux |
| --- | --- |
| In-app copy is tiny and literal: celebrations 1 to 2 words, buttons 2 (max 3), states about 3 | **Take.** Buttons 2 to 3 words, states one line |
| Celebrations are one word and a `!` | **Adapt.** Plux names the evidence ("First try, no hints."), because proof is our currency (PRN-01). One line, one `!` at most |
| The learner's own number, often (about half of character lines) | **Take, and go further.** Every Plux line that can carry a fact carries one |
| Jokes only in character lines, never in lessons | **Take.** Silly at the edges, plain in the middle (`05b` §8.1 rule 2) |
| Notifications run on guilt and "last chance" (19 of 24 measured) | **Refuse.** No guilt, no fake urgency (PRN-08, PLX-08). The lint bans these phrases, and we send no pushes (PS §5) |
| Character lines run long and theatrical (median 13 words) | **Refuse for now.** Plux's longest line is two clauses |

## Write

For each string, decide three things before you write it:

- **The moment.** One of celebration, teaching, miss, plan, empty, loading, serious, error, button, label or plux. It sets the tone, the length and whether a joke or a `!` is allowed (§8.2).
- **The student's own fact.** A `{slot}` code fills in: a count, a topic, a day, a course. If the string has no fact, ask whether it needs to exist.
- **The next move.** What the student can do now. A miss, an empty state or an error that ends without a next move is unfinished.

Then write it in Plux's rhythm: **fact, rule, verb.** "Wrong turn at {node}. Smaller goes left. Try again." does it in 8 words. Warmth comes from being right and specific, not from adjectives.

- **At most two clauses** in a Plux line. If it carries a fact, a reason and an offer, cut one or split it.
- **End on a move.** A celebration, a Plux line or an empty state ends with a verb or a short question ("Start at the top?"). A statement that ends a moment is unfinished.
- **One wink per wait.** Loading lines and empty states get one dry, self-aware beat ("Building your deck… hard ones on top."). Never in teaching, grades or a bad day.
- **"I" when Plux changed something the student didn't ask for** ("I cut its lesson to a review. Undo?"). Everywhere else, clip it: "Filed." beats "I filed it there." Never "Shall I", which reads as a butler. Never "the guide", "it", "your professor" or "Plux thinks". Labels and buttons have no "I" or "me".
- **Our words keep one meaning.** "Check" means a quiz in this product, so "Check it?" for "read this draft" misleads. The glossary is `scripts/vocab-check.sh`.
- **One slot, one meaning.** Name slots by what they hold (`{review_mins}`, `{saved_mins}`), never a bare `{mins}` that two strings fill differently.
- **Only claim a cause code detected.** "Couldn't open the file" only when the open failed; "That file is too big" only when code measured it.
- **No undefined jargon.** "Claim", "walk it down" and "evidence" need the screen to show what they mean, or a plainer word.

The moves worth stealing:

- **Their number, not a vague one.** "3 of 4" beats "almost there".
- **A wink at the edges.** One dry, self-aware line in an empty state, a wait or a reward. Never in teaching, grades or a bad day.
- **The character reacts; it doesn't narrate.** "Saved. That one's yours now." beats "Your note has been successfully saved."
- **Bounded asks.** Say how many and how long.
- **Small wins are named.** The "+1" motif, once per screen at most.
- **Buttons and states are tiny.** Buttons 2 to 3 words, an imperative. An empty state is one line.

Where we go further than the best apps: no guilt at all, no fake stakes, no streak fear (PRN-08).

## Score (the fresh-eyes context pack)

Hand `fresh-eyes` only this section, §8.2 and §8.4 of `05b_copy_voice.md`, and the strings with their moments, labelled A, B and so on in a shuffled order. Don't say which set is newer.

Score each string from 0 to 2 on six lines. Mark a line **N/A** where the moment can't use it (below), and score the string as a share of the lines that apply, times 12:

| Line | 2 | 1 | 0 |
| --- | --- | --- | --- |
| **Specific** | Uses the student's own fact, and it is the fact the moment is about | A generic fact, or a slot that adds nothing | No fact at all where one was available |
| **Short** | Fits the moment's length; you can read it in one glance | Fits, but a word or a clause could go | Too long, or two ideas |
| **Character** | Sounds like one person with a point of view | Neutral but fine | Corporate, servile or robotic |
| **Tone fit** | Exactly right for the moment (§8.2) | Slightly off: too bright or too flat | Wrong: a joke on a bad day, a `!` in an error |
| **Forward** | Ends with a clear next move, or a button with a verb and an object | The move is implied | A dead end |
| **Honest** | Names the evidence, no guilt, no fake urgency | Neutral | Shames, pressures or overclaims |

**N/A by moment.** The moment comes from the UI component the string lives in, never from the writer. Buttons and labels: Character and Honest are N/A (they are neutral by rule). Loading: Forward and Honest are N/A. Every other moment scores all six. A `{slot}` added only to score Specific scores 1.

**Compare like with like.** Two sets are compared only on the same moments, one string each, so the averages mean the same thing.

Then answer once per set: **"Would this string ship in the best consumer learning app you know, translated to our product?"** Give yes, close or no, with the count of each.

**Compare by moment.** Judge buttons, labels and loading lines against the best apps' in-app copy (2 to 3 words). Judge Plux's lines against their character lines with the guilt taken out, because our rules make Plux carry evidence and a next move. A tiny in-app state can't do that.

**When tags disagree, the calmer tone wins.** A celebration about exam material is read as serious: steady, no joke.

**Bar:** a set passes when its average is 10 or more out of 12, no string scores 0 on Tone fit or Honest, and at least 70% are "yes".

## Improve

Fix the lowest line first, across all strings. Rewrite, lint, then score again on the same moments with a different lens (for example, "read it as a tired student at 1 am"). Two passing rounds in a row ends the climb (`engineering/references/evals.md`). Log each round's scores in the PR.
