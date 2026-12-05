# Copy audit: every student-facing string in Funda's frontend

Goal: audit each string in your chunk against the house copy bar (the copy-voice skill, which is benchmarked on Duolingo's in-app copy) and propose a better line where it falls short. You write audit rows only. **You never edit frontend code**; Claude reviews your rows and applies them.

## Read first (only these, once)

1. `/Users/chaitanya/funda-interiit/.claude/skills/copy-voice/SKILL.md` (the bar, how to write, the scorecard)
2. `/Users/chaitanya/funda-interiit/docs/prd_v2/research/05b_copy_voice.md`, lines 44-101 (§8.2 how Plux writes, tone by moment) and 226-257 (§8.4 rules, §8.5 lint)
3. `/Users/chaitanya/funda-interiit/scripts/copy-lint.py` (the mechanical rules your rows must pass)

Skip `entire brain brief` and any repo-wide exploration. Each input row carries `ctx` (the source lines around the string), which is enough to judge it. Open the source file only if `ctx` really can't tell you what the string is.

## Input and output

Input: `/tmp/copyaudit/chunks/<CHUNK>.jsonl`, one row per string: `id, file, line, kind (jsx | attr:<name> | str | tpl), text, ctx`.

Output: `/tmp/copyaudit/out/<CHUNK>.jsonl`, **one row per input row, same ids, same order**:

```json
{"id":"C07-012","type":"ui","moment":"button","verdict":"fix","before":"<input text, byte for byte>","after":"<the new text>","why":"vague button; names the object"}
```

- `type`:
  - `ui`: interface copy (buttons, labels, headings, states, aria-labels, tooltips, placeholders)
  - `plux`: a line Plux says
  - `lesson`: teaching content (a question, a hint, a step explanation, a rule)
  - `student`: a line the student says (suggested replies, prompt chips); first person is right here
  - `data`: mock or sample data shown on screen (course names, topic names, people's handles, dates)
  - `dev`: only developers see it (dev bar, debug, console)
  - `code`: not shown text at all (keys, CSS, enum values, ids, a test name)
- `moment`: required for `ui`, `plux` and `lesson`. One of celebration, teaching, miss, plan, empty, loading, serious, error, button, label, plux. Take it from the UI component the string lives in (SKILL.md: "The moment comes from the UI component"). Lessons are `teaching` (or `miss` for a wrong-answer line).
- `verdict`:
  - `keep`: it already meets the bar. Don't rewrite a good line to make it different.
  - `fix`: give `after`. Use it for anything that fails copy-lint, and for anything that scores clearly below the bar (a 1 or 0 on a scorecard line you can name in `why`).
  - `flag`: the fix needs a product call, such as a feature name, a claim about what the product does, or a glossary clash. Put the question in `why`; `after` is optional.
- `why`: at most 12 words. Required for `fix` and `flag`.
- For `dev` and `code`, the verdict is always `keep`, with no moment.

## Hard rules for `after`

1. **Same meaning, same facts.** Never change lesson maths, answers, numbers, names of places and features (Today, Plan, Notebook, Arena, You, Board, Trail, deck, pack, pass, check, Plux), or what a button does.
2. **Template expressions stay exact.** Every `${...}` in `before` appears in `after` unchanged, with the same count. The same goes for `{slot}`s. Move them if the sentence needs it.
3. **No new numbers.** If `after` needs a number, it must already be in `before`.
4. **jsx text** is whitespace-collapsed text between tags; look at `ctx` for neighbouring elements, and never add `{`, `}`, `<` or `>`. If a jsx string is a fragment of a sentence split by an element (`<b>`, `{x}`), fix only what you can fix inside the fragment, or `flag` it.
5. Keep the source's apostrophe style (`'` or `’`) as `before` has it.
6. **Shorter or the same length**, never longer, unless a miss, empty state or error lacks its next move.
7. No em or en dashes, no `!` outside celebrations (one at most), no guilt, no fake urgency, no "Oops", no "Shall I".
8. Plux is "it", never "she" or "he". Plux's lines use "I" only when it changed something the student didn't ask for. Labels and buttons have no "I" or "me".
9. Buttons: 2 to 3 words, a verb and its object. States: one line.
10. "Check" means a quiz in this product. Don't use it for anything else.

## Judgement: when not to fix (from the preflight review)

The bar is Duolingo's in-app copy: tiny and literal. **Shorter wins; padding loses.** The preflight lane made these mistakes. Don't repeat them:

- **Don't pad short controls.** "Undo", "Next question", "Not now", "Skip", "Back", "Close", "Approve" and "Not this" are fine as they are when the card or toast around them names the object (look at `ctx`). Adding a noun ("Undo save", "Approve change") makes them longer, not better. The only short buttons that must change are the ones copy-lint rejects (Done, OK, Yes, No, Submit, Go). For those, pick the most literal verb for what happens ("Done" on a check → "Finish").
- **Never drop a fact.** "2-min check" carries a duration the student uses to decide; keep it. A rewrite that loses a number, a topic or a count is wrong.
- **Never swap a good verb for a weaker one.** "Next question" → "Show question" is worse. "Why this order?" → "Explain the order?" is worse.
- **Lines the student says** (suggested replies, prompt chips the student taps to talk to Plux, such as "What should I improve?" or "Make me notes") are the student's voice. First person there is right. Use `type: "student"` with `moment: "label"`; keep them unless they're long or unclear.
- **Plux's own picks and asides on a card** ("I'd pick this") are `type: "plux"`, not labels. Don't flatten them into corporate words ("Recommended").
- **Buttons that are the student's reply are `student`, not `ui`.** If the button answers Plux or says what the student wants ("Just show me", "Walk me through", "I'm ready", "Check my answer", "Find my gaps", "Show me other options", "Ask me anything" on a Plux prompt), its first person is the student's. Duolingo does this too ("I can't listen now"). Type it `student` and keep it. Only neutral system controls ("Open plan", "Clear selection") are `ui` buttons.
- **Plux's questions are `plux`, even in a form heading.** "What should I call you?" and "How should I sound?" are Plux talking; keep the voice. Don't flatten them into form labels ("Your name?", "Choose a voice").
- **Never spell out a number to get past the lint** ("At 3" → "At three"). A number in a lesson or Plux line that code would fill is fine: type a lesson line `lesson`, and for a Plux line keep the digit and `flag` it ("number should come from a slot").
- **No corporate register.** "Awaiting your yes", "Change drafted", "Recent changes" for "What I changed" are worse. Plux's status lines stay in its voice.
- **Keep is the default.** Fix only when you can name what's wrong in `why`. A good audit of polished screens can be 85-90% keep.

The rows are checked by `python3 /tmp/copyaudit/check_chunk.py <CHUNK>`: every row present, `before` exact, `${}`, slots and numbers kept, every `fix` passing copy-lint, and every `keep` of type ui, plux or lesson passing copy-lint too (so a kept line that fails the lint must become `fix` or `flag`). **Run it, and don't report until it prints PASS.**

## Report

`/tmp/copyaudit/reports/<CHUNK>.md`, at most 200 words: counts of keep, fix and flag; the three most common problems you fixed; any `flag` questions grouped. Then `hc send` as your launch prompt says.

## Rules

Read-only on the repo. No git. No subagents. Nothing private goes to the web (no repo text, no names). Use handles, never people's names.
