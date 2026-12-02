# Student copy pass for the LLM v2 tool screens

Draft copy review for the student-facing strings on the five new tool surfaces: check screen, forget card, cards and map, lesson screen, and modality card. Sources checked: `prototype/api/v2tools/COPY_TODO.md`, `prototype/web/lib/tool-copy.ts`, `prototype/api/v2tools/forget.py`, `prototype/api/v2tools/start_modality.py`, and the components that render them.

Every line below is a draft until accepted. Lines rendered inside Plux's speech bubble (`BuddySays`) use first person ("I") per `docs/prd_v2/03b-plux.md` and `docs/prd_v2/research/05b_copy_voice.md`. UI labels, card headers, and buttons stay neutral with no "I". Every suggested line avoids `GUILT_WORDS` in `prototype/api/strength.py` and follows `docs/prd_v2/03d-rewards-and-comebacks.md`.

Summary of suggested edits: 12 changes across 62 keys in `TOOL_COPY`, plus keeps on the 2 `forget.py` lines and 8 modality names in `start_modality.py`.

## Check screen (`TOOL_COPY.check`)

Rendered in `prototype/web/app/s/[sid]/check/[cid]/page.tsx`. Five keys (`intro`, `score`, `counted`, `answeredAlready`, `empty`) appear inside `BuddySays` as Plux speaking; the rest are neutral UI labels.

| Key | Voice | Current text | Suggested text | Why |
| --- | --- | --- | --- | --- |
| `check.loading` | UI | `Getting your check ready` | `Getting your check ready…` | Every other loading state in the app and `check.grading` end with an ellipsis. |
| `check.kind.placement` | UI | `Where you stand` | Keep | Plain and avoids calling it a "placement test". |
| `check.kind.prove_it` | UI | `Prove it` | Keep | Matches the product's proof wording and fits a badge. |
| `check.kind.review` | UI | `Quick review` | Keep | Short and low-pressure for a 1-question review. |
| `check.kind.test_out` | UI | `Test out` | Keep | Matches the PRD's test-out wording. |
| `check.intro` | Plux | `{One question / n questions} on {topic}. Answer them in one go; you'll see how you did at the end.` | `n === 1`: `1 question on {topic}. Answer it and I'll show you how you did right after.`<br><br>`n > 1`: `{n} questions on {topic}. Answer them in one go. I'll show you how you did at the end.` | Fixes the singular bug ("One question ... Answer them in one go"), uses the numeral `1`, replaces the semicolon with short sentences, and puts Plux in first person. |
| `check.start` | UI | `Start` | Keep | Short verb button; matches `COPY.ready.start`. |
| `check.of` | UI | `Question {i} of {n}` | Keep | Clear, neutral progress label with numerals. |
| `check.next` | UI | `Next` | Keep | Standard neutral navigation label. |
| `check.skip` | UI | `Skip` | Keep | Plain, guilt-free way to move past an unanswered question. |
| `check.back` | UI | `Back` | Keep | Standard neutral navigation label. |
| `check.finish` | UI | `Finish ({done} of {n} answered)` | Keep | Clear verb with a count so students see skipped questions before submitting. |
| `check.grading` | UI | `Checking your answers…` | Keep | Clear active busy state with ellipsis. |
| `check.score` | Plux | `All {of} right.` / `{right} of {of} right.` | `of === 1 && right === 1`: `Got it right.`<br>`of === 1 && right === 0`: `Not this one.`<br>`of > 1 && right === of`: `All {of} right.`<br>Otherwise: `{right} of {of} right.` | Fixes "All 1 right." on 1-question review checks and avoids a robotic "0 of 1 right." while keeping numerals for multi-question checks. |
| `check.counted` | Plux | `n === 0`: `None of these could be marked, so nothing changed.`<br>`n > 0`: `Your plan now knows how this went.` | `n === 0`: `I couldn't mark this check, so nothing changed.`<br>`n > 0`: `I've updated your progress.` | Removes passive voice and the plural "these" on 1-question checks, drops anthropomorphizing "Your plan now knows", puts Plux in first person, and stays true even when the weekly schedule itself did not reshuffle (`changed === false`). |
| `check.unmarked` | UI | `Couldn't be marked` | Keep | Plain, neutral label explaining why no check or cross appears. |
| `check.answer` | UI | `Answer` | Keep | Plain, neutral label. |
| `check.solution` | UI | `How it works` | Keep | Plain disclosure label; warmer than "Solution". |
| `check.done` | UI | `Back to today` | Keep | Clear return button; matches `lesson.backToday`. |
| `check.answeredAlready` | Plux | `You've already answered this check.` | Keep | Short, factual, zero guilt, and matches `COPY.proposalCard.closed`. |
| `check.empty` | Plux | `This check has no questions.` | `I don't have any questions for this check.` | Shown in Plux's speech bubble; first person owns the empty state plainly instead of sounding like a broken form. |

## Forget card (`TOOL_COPY.forget` and `prototype/api/v2tools/forget.py`)

Rendered in `prototype/web/components/funda/tool-cards.tsx` (`ForgetCard`) as a neutral confirmation card inside the dock.

| Key | Voice | Current text | Suggested text | Why |
| --- | --- | --- | --- | --- |
| `forget.title` | UI | `Forget this?` | Keep | Short confirmation prompt; matches PLX-12 and the prefix `tool-cards.tsx` strips from `action.confirm`. |
| `forget.yes` | UI | `Forget it` | Keep | Verb-first button that mirrors `forget.title`. |
| `forget.no` | UI | `Keep it` | Keep | Clear verb-first counterpart with no confirmshaming. |
| `forget.working` | UI | `Forgetting…` | Keep | Clear active state with ellipsis. |
| `forget.done` | UI | `Forgotten. Out of every chat, summary and plan.` | `Removed from every chat, summary, and plan.` | "Forgotten" is in `GUILT_WORDS` (`prototype/api/strength.py:42`) and would trip a mechanical guilt check. One clean sentence also removes the fragment. |
| `forget.kept` | UI | `Kept.` | Keep | Short confirmation mirroring `Keep it`. |
| `forget.gone` | UI | `That's already gone.` | Keep | Plain and calm; avoids technical "not found" wording. |
| `forget.failed` | UI | `That didn't work. Try again.` | Keep | Calm error line with no exclamation mark; matches `COPY.feedback.failed`. |
| `forget.py:36` (`confirm`) | UI | `Forget this? {description}` | Keep | Matches `forget.title`; `tool-cards.tsx:101` strips the literal `Forget this? ` prefix, so keep both in sync. |
| `forget.py:35` (`label`) | UI | `Forget it` | Keep | Matches `forget.yes`. |

## Cards and map (`TOOL_COPY.cards`, `TOOL_COPY.map`, `TOOL_COPY.proof`)

Rendered in `prototype/web/components/funda/tool-cards.tsx` (`CardsView`, `MapView`, `ProofWord`). All labels are neutral UI.

| Key | Voice | Current text | Suggested text | Why |
| --- | --- | --- | --- | --- |
| `cards.title` | UI (screen reader) | `Your cards` | Keep | Short screen-reader label matching the app's card vocabulary. |
| `cards.practise` | UI | `Practise` | Keep | Short verb button matching the app's spelling (`Practising`). |
| `map.title` | UI | `Around {name}` | Keep | Short and everyday; avoids graph jargon in a narrow card. |
| `map.before` | UI | `Feeds this one` | Keep | Matches `docs/prd_v2/03e-data-first.md` (DAT-05) and Plux's map summary line. |
| `map.after` | UI | `Leans on this one` | Keep | Matches DAT-05 and stays parallel with `Feeds this one`. |
| `map.none` | UI | `Nothing here` | Keep | Plain, neutral empty-column label. |
| `map.step2` | UI | `Two steps away` | `2 steps away` | Uses a numeral per `05b_copy_voice.md` and fits better next to the proof word in a 2-column card. |
| `map.more` | UI | `and {n} more` | Keep | Compact count; matches `COPY.proposalCard.more`. |
| `map.hedge` | UI | `These links come from the syllabus and haven't been checked by a person yet.` | `These links come from the syllabus. No one has checked them yet.` | Replaces passive voice ("haven't been checked by a person") with two short active sentences. |
| `proof.Proven` | UI | `Proven` | Keep | Locked to `context.proof_word` and `docs/prd_v2/03-experience.md` (MOD-08). |
| `proof.Shaky` | UI | `Shaky` | Keep | Locked to `context.proof_word` and MOD-08. |
| `proof["In progress"]` | UI | `In progress` | Keep | Locked to `context.proof_word` and MOD-08. |
| `proof["Not started"]` | UI | `Not started` | Keep | Locked to `context.proof_word` and MOD-08. |

## Lesson card and screen (`TOOL_COPY.lesson`)

Rendered in `prototype/web/components/funda/tool-cards.tsx` (`LessonCard`) and `prototype/web/app/s/[sid]/lesson/[card]/page.tsx` (`LessonPage`). Two keys (`notBuilt`, `lost`) render inside `BuddySays` as Plux speaking; `askInChat` doubles as the button label and the prefix of the chat prompt sent as the student (`"{askInChat}: {skill}"`).

| Key | Voice | Current text | Suggested text | Why |
| --- | --- | --- | --- | --- |
| `lesson.card` | UI | `Lesson` | Keep | Clear, neutral label on both the card and the screen. |
| `lesson.open` | UI | `Open the lesson` | Keep | Clear verb-first button matching the `Opening the lesson` status line. |
| `lesson.level.beginner` | UI | `Beginner` | Keep | Locked by `docs/prd_v2/03-experience.md` (MOD-01). |
| `lesson.level.intermediate` | UI | `Intermediate` | Keep | Locked by MOD-01. |
| `lesson.level.advanced` | UI | `Advanced` | Keep | Locked by MOD-01. |
| `lesson.goal` | UI | `By the end` | Keep | Plain and student-facing; avoids "Learning objective". |
| `lesson.steps` | UI | `The plan` | `Steps` | "Plan" in this app means the student's semester or weekly study plan; calling a lesson outline "The plan" blurs that term. |
| `lesson.check` | UI | `To finish` | Keep | Pairs cleanly with `By the end` and avoids confusing the closing prompt with a graded check. |
| `lesson.notBuilt` | Plux | `The board lesson isn't ready yet. Plux will walk you through it in the chat for now.` | `This board lesson isn't ready yet. I'll walk you through it in chat for now.` | Rendered in `BuddySays`; "Plux will..." breaks first person (`05b_copy_voice.md` §8.2). "in chat" also matches `copy.ts`. |
| `lesson.askInChat` | UI / Student | `Teach me in the chat` | `Teach me in chat` | More natural than "in the chat" and matches `copy.ts` (`Back to chat`), both on the button and in `"Teach me in chat: {skill}"`. |
| `lesson.lost` | Plux | `This lesson isn't open any more. Ask Plux to open it again.` | `This lesson isn't open any more. Ask me in chat to open it again.` | Rendered in `BuddySays`; "Ask Plux" breaks first person. Naming "in chat" tells the student where to ask, and "any more" matches `copy.ts`. |
| `lesson.backToday` | UI | `Back to today` | Keep | Clear navigation button; consistent with `check.done`. |

## Modality card (`TOOL_COPY.modality`) and modality names (`start_modality.py`)

Rendered in `prototype/web/components/funda/tool-cards.tsx` (`ModalityCard`). All card labels are neutral UI; `insteadAsk` is sent to Plux as the student's message.

| Key | Voice | Current text | Suggested text | Why |
| --- | --- | --- | --- | --- |
| `modality.card` | UI | `A way to prove it` | Keep | Avoids the internal term "modality" and matches `03-experience.md` §3.3. |
| `modality.minutes` | UI | `About {m} min` | Keep | Bounded duration with a numeral; compact for the card header. |
| `modality.focus` | UI | `What it covers` | Keep | Plain, neutral heading. |
| `modality.rubric` | UI | `What counts` | Keep | Plain, neutral heading; avoids "rubric" jargon. |
| `modality.start` | UI | `Start` | Keep | Short verb button; matches `check.start` and `COPY.ready.start`. |
| `modality.notBuilt` | UI | `This one isn't ready yet.` | Keep | Short, plain status with no apology or jargon. |
| `modality.instead` | UI | `Do a quick check instead` | Keep | Clear verb-first fallback action. |
| `modality.insteadAsk` | Student | `Can I do a quick check on this instead?` | Keep | Natural student-side prompt matching `modality.instead`. |
| `start_modality.py` `NAMES["M3"]` | UI | `Timed set` | Keep | Matches `03-experience.md` (MOD-10). |
| `start_modality.py` `NAMES["M4"]` | UI | `Mock test` | Keep | Matches MOD-10 and the existing `/mock` screen. |
| `start_modality.py` `NAMES["M5"]` | UI | `Voice mock interview` | Keep | Matches MOD-10. If a student later gets a text-first interview (per §3.3), consider switching that variant's label to `Mock interview`. |
| `start_modality.py` `NAMES["M6"]` | UI | `Role play` | Keep | Matches MOD-10. |
| `start_modality.py` `NAMES["M7"]` | UI | `Answer writing` | Keep | Matches MOD-10; standard student phrasing for mains and SOP answers. |
| `start_modality.py` `NAMES["M8"]` | UI | `Project viva` | Keep | Matches MOD-10; standard college phrasing. |
| `start_modality.py` `NAMES["M9"]` | UI | `Teach it back` | Keep | Matches MOD-10; active and clear. |
| `start_modality.py` `NAMES["M11"]` | UI | `Spot the AI's mistake` | Keep | Matches MOD-10 and AIR-02; active and specific. |

## Notes on surrounding code (not edited)

- `prototype/web/app/s/[sid]/check/[cid]/page.tsx:153` hardcodes `", right"` and `", not right"` in a screen-reader span instead of pulling from `TOOL_COPY`. Both phrases are plain and guilt-free; fine to keep as is or move into `TOOL_COPY.check` later.
- `prototype/api/v2tools/COPY_TODO.md` notes that lesson `goal`, `steps`, and `check` values come directly from Plux's tool call rather than static copy, and should pass through sentence checks once wired.
