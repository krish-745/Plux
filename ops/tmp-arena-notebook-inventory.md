# Temp: Arena and Notebook design-system inventory (2026-11-30)

Temporary. These are the parts Arena and Notebook will be built from. The pages aren't built ("don't make those pages… just form the design system", product lead). Fold this into the PRD design part once it has been reviewed, then delete the file.

**Where it lives.** The parts are in `frontend/src/base/ds/`: `arena-notebook.css` plus `Arena.tsx`, `Notebook.tsx` and `States.tsx`. The lab is Studio › Design system › "Arena & Notebook" (`frontend/src/studio/ArenaNotebookLab.tsx`). Every state is shown side by side.

## Sources, and where they drift

- **Arena:** `docs/prd_v2/03-experience.md` §3.3 (MOD-10, M1 to M11), §3.4 (VOX-01 to VOX-07) and §3.14 (Arena row); R-105, R-106, R-107 (`05b`); `03b-plux.md` line 98, the step-out line; `04-system.md` line 22 ("Rubric, 3 gradings, agreement rule").
- **Notebook:** NB-01 to NB-09 (`03` §3.15) and R-178 to R-186 (`05b`).
- **Gaps:** `ops/design-gaps-prd-v2.md` (untracked), the Arena and Notebook tables, G2 and G5.
- **Drift:**
  - The task named `prd-v2` as the source. That branch is the 19 November copy and has no NB rows at all, so Notebook was read from `main`.
  - `prd-v2-merge` still calls Plux "she" in NB-05. `main` says "it", which is right.
  - On §3.3, `main` adds MOD-11's note that `03g` §4 replaces the Quant, Designer, Founder and civil-services rows, and the Studio line (M12 to M23).
  - Other `main`-only rows were checked: R-108 (viva), R-109 (answer writing, "graded 3 times; agreement shown"), R-110 (teach-back) and R-255 (a role play "ends at 12 turns or 15 minutes and goes to grading").

## Inventory: every state each place needs

**Have** means the part exists already. **Built** means it was added in this pass. **Not yet** means it isn't built.

### Arena

| Part | States | Source | Status |
| --- | --- | --- | --- |
| **Scenario card**: who you'll face, the brief, the rules, one Start | offered · not offered by default (the student can still ask, MOD-12) · voice or text-only (no mic) · capped (weak or medium evidence) | M5 to M9, MOD-11, MOD-12, R-105, R-107 | Built |
| **Timer** | calm · last minute · last 10 s · paused · over (handed to grading) · turn cap (12 turns or 15 min) | M3, M4, R-255 | Built, with 3 options in the lab |
| **Talk control** | push to talk: idle, held (listening; pointer or Space) · hands-free: listening, Plux thinking, Plux speaking · interrupted ("You cut in") · mic blocked or voice failed, so text takes over (`ui-input`) | VOX-03, VOX-05 | Built |
| **Live transcript** | your turn (partial, still landing) · its turn · cut off where you interrupted · reflex line (true whatever the answer) · text mode | VOX-03, §3.4 reflex lane | Built |
| **Plux in character** | the step-out line before the start · in character (a role badge; the face goes neutral, no coaching) · back to Plux at the end | `03b` line 98 | Built |
| **Rubric report** | per criterion: score, quoted answer, 3 gradings · grading 1 of 3, 2 of 3 · all agree (counts) · disagree (shown as "No score", doesn't count) · capped, never proof alone · the one action names the weakest agreed criterion | R-105, R-109, `04` line 22 | Built |
| **Past results** | a result with its feedback · in grading (`ui-status` working) · gradings disagreed · empty (none yet) | §3.14 | Built |
| **Save after a mock** | wrong or flagged answer with Save · saved | NB-04, R-181 | Built (`SaveMistake`) |
| **Mock flag** | flag quietly during a timed mock, no Save (NB-04) · flagged | NB-04, R-181 | Built |

### Notebook

| Part | States | Source | Status |
| --- | --- | --- | --- |
| **Notebook page** | course view with skill headings in syllabus order, each with its mastery dot from the engine (NB-06) · Loose (no skill yet) | NB-02, NB-03 | Built |
| **Blocks** | text · scene (a live drawing; placeholder here) · question (try again, logs no evidence) · citation · own words · author shown (yours, Plux's, saved word for word) | NB-01, NB-02 | Built |
| **Plux's edit as a diff** | proposed · accepted (Undo) · declined · editing · touches your own block (marked, needs a yes) | NB-05, R-182 | Built, with 3 options in the lab |
| **Version history** | list of versions with who changed what · restore | NB-05 | Built |
| **Citations** | inline chip · open (the class note and the sentence it supports) · "No class notes for this skill" | NB-09, R-186, BT-12 | Built |
| **Cheat sheet** | one page laid out by code · Download (stays on your machine) | NB-08, R-184 | Built |
| **Empty** | no notebook yet · pane closed during a check (NB-06) | NB-06, R-185 | Built |

### Shared states (G5)

| Part | States | Source | Status |
| --- | --- | --- | --- |
| **Step loader** | names its step ("Reading your answer", "Grading 2 of 3") · done · slow (past 600 ms) | R-011, R-012 | Built |
| **Offline** | banner, work kept locally | R-260 | Built |
| **Failed save** | in place, with Retry, nothing lost | R-271 | Built |
| **Model down** | a code-led reply takes over (PRN-12) | R-273, R-374 | Built |

### What exists already, and was reused, not rebuilt

- **`look-ascii.css`:** the raised, sunk and paper surfaces (`--rim`, `--raised`, `--raised-hi`, `--sunk`, `--stock*`) and `--quiet-fill` and `--quiet-line`.
- **`ui.css` and ui-sdk:**
  - Popover (`.ui-pop`), for the open citation.
  - SegmentedControl (`.ui-seg`), for the diff view.
  - Toast, Dialog and Tooltip.
  - Toggle, whose pressed state is the push-to-talk model.
- **`Icon.tsx`:** `MascotIcon`, Plux's ink face in a cap, used for every Plux mark here.
- **Not reused:** `.ui-pop` still has a backdrop blur, and the look has none. The citation popover overrides it locally.

## References (marked.dev)

The lead's saved refs are 6, all already used by the look: the stretching tab, Plasma One, the comment kit, the storage card, the suggestion card with undo, and the state-sequence button. Nothing saved covers voice, rubrics or documents, so the rest is from Explore. The links are below. The refs are stills, so no timing claims are made from them.

| For | Ref | Taken |
| --- | --- | --- |
| Talk control | [Voice orb with four moods](https://marked.dev/ref/84f7cfaa-0776-5f95-9b11-2d7cf4511a2d) | Ready, listening, thinking and speaking as one object with the transcript under it |
| Talk control | [Recorder that grows from a pill](https://marked.dev/ref/574c4c9d-1687-5f6b-93d4-2354f2f34eb7) · [pill with live waveform](https://marked.dev/ref/f059b6fa-55ab-5de3-8f09-6ae57c2412f9) | Level bars and the timer inside the control |
| Step loader | [Agent pill that unfolds its log](https://marked.dev/ref/2829a23b-a719-5f81-8b9c-f9185665de59) · [thinking states](https://marked.dev/ref/c79ad6db-265f-547a-9712-44ef2a8f5457) | The wait names its step, with time, then collapses |
| Rubric report | [Risk scores in a PR review](https://marked.dev/ref/fa3459d9-aa6f-5600-9392-11ba12decbe0) | Criterion, level word, one-line why; the score never shown as colour alone |
| Diff | [AI rewrite that highlights changes](https://marked.dev/ref/c75ad308-fa8a-5842-9c89-0e772a7abb2d) · [cut facts wait in the margin](https://marked.dev/ref/f177bba1-408d-5591-8522-b33a88e2fc97) | Inline marks with accept/undo; what's cut stays visible and restorable |
| Citations | [Citations that preview their source](https://marked.dev/ref/da4fb644-ba40-5306-964e-49b4e8d0b1f9) · [inline chips to a list](https://marked.dev/ref/9f048dce-c861-5ba3-b8c5-d985d8ac18d3) | Hovering a chip lights the sentence it supports |
| Transcript | [Notes ready when the call ends](https://marked.dev/ref/91a18c37-6f66-5c04-8b1e-e15f109e8728) | Timestamps on the right, in tabular figures |
| Failed save | [Toasts with Retry](https://marked.dev/ref/368239a5-ace3-5790-bf32-1ca299e2644f) | Failure with one Retry, no new toast pile |
| Empty | [Empty with a falling document](https://marked.dev/ref/7814883b-bdb1-55e3-bc48-8f43731efac6) (from the earlier note, #50) | One object drops in on a dark ground |

**Gaps.** These searches came back empty: "diff accept reject changes", "AI edit suggestion diff", "timer countdown" and "score report rating breakdown". Searching "timer" found only voice recorders. Nothing in the catalogue shows a countdown under pressure or a rubric report.

## Experiments, and what to use

These were tried in Chrome at 1402×840 on `/mvp?dev#studio/system`: scrubbed to each zone, then run live from 0:15 to 0:00.

### The timer under pressure: use **A, digits in a sunk well**

- **What I saw.** In the last minute of a 15-minute mock, the ring (B) and the bar (C) are already slivers: 0:48 is 5% of the arc. Under 10 seconds the ring is a single dot and the bar a tick. Neither says how much is left. Only the number does, and the digits carry it at 30 px in tabular figures without moving.
- **The word under the clock had to change.** It first said "7 seconds" next to 0:07, the same fact twice. Now the zones read "Time left", "Last minute", "Wrap up", "Paused" and "Time's up", so the word adds an instruction instead of repeating the number.
- **The ring and bar do have one strength.** At "calm" they show the share of time used at a glance. If a long mock (2 hours or more) wants that, put the bar under the digits as a quiet second line, not as the main reading.
- **Nothing pulses at any zone.** The colour (marigold, not red) and the word change once at 60 s and once at 10 s. The timer's live region speaks only at those thresholds.

### Plux's edit as a diff: use **C, the margin**, with inline (A) for edits of one line or less

- **Inline (A).** With two long cuts struck through in red, the paragraph is hard to read as the new version. It works when the change is a word or a clause.
- **Side by side (B).** You read everything twice. In a 620 px card each column is about 280 px, so lines wrap every 4 to 6 words. It needs a full-width pane we don't have in a side pane.
- **Margin (C).** The new version reads cleanly. Each cut waits beside it in its own card with "Put back", so nothing Plux removes is hidden. This is the dev_ya ref's idea: facts wait in the margin until you put them back. It also covers NB-05's rule that Plux never deletes a student's words without a yes.
  - **Known gap:** the margin doesn't show where a cut came from. A follow-up is to light its spot in the text on hover, the way the citation chip lights its sentence.
- **Done states fold the card to one line in place:** "Accepted. Saved as version 7 · Undo", or "Declined. Nothing changed". This is the suggestion-card ref's pattern.

## Token report (token-mapping, read-only, on `base/ds/arena-notebook.css` and `studio/an-lab.css`)

- **Token list:** the `[data-look='ascii'] body` custom properties in `look-ascii.css` and the `:root` properties in `base.css`. They were read from the files.
- **Values scanned:** 33 distinct raw colour values, 14 radii and 16 durations.
- **Fixed in this pass:** raw copies of palette colours were replaced by their tokens.
  - `--brand-amber`, `--c-pis` and the marigold: amber at 16%, 35% and 45%, pistachio at 16% and 55%. They now use `color-mix(in srgb, var(--token) N%, transparent)`, as `ui.css` does.
  - `#1a1612` became `--ink-on-paper` everywhere.
- **Exact:**
  - `--stock`, `--stock-up` and `--stock-sunk`; `--rim`, `--raised`, `--raised-hi` and `--sunk`; `--quiet-line` and `--quiet-fill`.
  - `--paper`, `--text`, `--soft` and `--faint`; `--ease-settle` and `--r-card`. The page and the report use 24 px.
  - Each is read through an `--an-*` alias with a fallback, so the parts still draw outside the ascii look.
- **Gaps.** No token's job covers these. They are defined locally on `body` (beside `--stock`, so portaled popovers get them too), and the parent should promote them:

| Local token | Value | Job |
| --- | --- | --- |
| `--an-rec`, `--an-rec-rgb` | `#e2735c` (4.8:1 on stock) | Recording and listening; also the strike on cut words. Never alone: it comes with a word and a stop shape |
| `--an-on-rec` | `#fff` (3.1:1 on rec, a glyph only) | The stop glyph on the recording key |
| `--an-hot` | `#d8873f` (5.2:1 on stock). Compare `--danger-ink` `#f0a08c` from the parent: that is for destructive words, not for time running out | The last minute. `--c-mar` itself is 4.2:1 on stock, too low for 12.5 px text |
| `--an-ins`, `--an-ins-line` | pistachio at 16% and 55% | Words Plux adds |
| `--an-del`, `--an-del-ink` | rec at 12%, paper at 55% | Words Plux cuts |
| `--an-on-paper-mark` | `#9a5a1c` (4.8:1 on paper) | Emphasis on the paper cheat sheet |
| `--an-paper-key` | (now only a fallback) | Promoted by the parent as `--key`. The talk key uses `var(--key, var(--an-paper-key))` |
| (inline) `0 0 0 1px rgb(0 0 0 / .4), 0 2px 6px -2px rgb(0 0 0 / .6)` | the same as `.mv-time-chip.on` | A small raised control. A third copy would make it a token (`--raised-sm`) |

- **Radii.** There is no radius scale beyond `--r-card`. The parts use 80 px for pills, and 22, 20, 18, 16, 14 and 12 px for nested surfaces stepping down. A scale of `--r-1` to `--r-4` would replace 9 raw values. That's a call for the person who owns `base.css`.
- **Durations.** `--press` (150 ms) matches 12 uses of 150 ms. The task's press, 160 ms on `--ease-settle`, has no token; it is the 4 uses of 160 ms. The voice loop's 900 to 1200 ms are a loop, outside the UI budget on purpose.
- **Do not use:** `--glass-line` (0.07). Its value matches the citation chip's fill, but its job is a line, so the chip keeps a raw value.

Coverage: `arena-notebook.css` (all rules) and `an-lab.css` (all rules) were scanned. The TSX inline styles were not scanned: two, the chip's tick colour and `justifySelf`.

## Buttons, fields and the core parts

- **Merged:** the parent's ladder and core parts (`claude/ui-prototype-6359fb` at f29f1a8).
- **Buttons:** every one is a `.pill.small`.
  - `accent` is the key, used once per part: Start, I'm ready, Accept or Save mine, Send, and "Practise trade-offs".
  - Plain is secondary: Try it anyway, Save, Restore, Try again, Download page.
  - `ghosted` is quiet: Edit, Decline, Cancel, Undo, Put back, Try again on a block, Open the notes.
- **No danger button.** None of these parts deletes anything.
- **Press:** `.pill.small:active` in the ascii look is `scale .97` with `--sunk`. That was checked in `look-ascii.css`, so it holds outside the lab too.
- **Kept as their own controls, with the reason:**
  - The round talk key is the voice control itself, and it takes `--key` and `--key-gloss` for its paper.
  - The mock flag is a toggle chip, not an action.
- **Fields and status:**
  - The typed answer is `ui-input`, and Edit is `ui-textarea`. Both are labelled by `aria-label`, because each sits inside a control whose label is visible.
  - The shortcut is `ui-kbd`.
  - "Grading, 2 of 3", the step loader's shape and "Saved to notes" use `ui-status`, so the loader's spinner is now the core's.
- **Hand-rolled where a core part exists, and why:**
  - **Rubric pips, not `ui-meter`.** The rubric is a discrete four-level scale, Missing to Strong. Four pips say "3 of 4 levels"; a continuous meter would suggest a percentage. Worth showing the parent, who drew rubric meters in the lab.
  - **The timer's bar and ring.** They are kept only as the experiment's options B and C. The recommended timer is digits, so no `ui-progress` is needed.
  - **The turn count.** It is twelve discrete turns, not a fill.

## Checks (2026-11-30)

- **typecheck:** clean.
- **Tests:** 291 of 291 pass. That is 281 from before plus 10 new in `src/base/ds/ds.test.tsx`: zone and agreement rules, every part in every state, the timer's live word, Save after a mock, the lab rendering whole, and no links or raw HTML in blocks.
- **Build:** passes.
- **Chrome:** checked at 1402×840 on port 5191.
  - Clicked through the citation popover, the margin's "Put back", and Accept, Undo, Edit and Cancel on the diff.
  - Ran the timer live from 0:15 to 0:00.
- **Blind review:** one `fresh-eyes` pass on the screenshots against 8 refs. The parts scored 5.2 to 8.2 per category; the refs scored 7 to 8.7. All 8 of its fixes are in:
  - The report's key names its target ("Practise trade-offs"), and "Practice score" replaces model language.
  - A split result is quiet text, not an amber pill.
  - Cut words are faint with a thin strike and no fill. Insert marks no longer cover the spaces around them.
  - "You cut in" has its own stop glyph. An idle control has no level bars.
  - The cheat sheet's button is resting, not a second paper. Its preview is 1.4× larger, so the text is legible.
  - Every Plux version in the history carries Plux's mark. Only "now" is filled.
  - Citation chips carry a glyph and "Lec 15", and the open card has "Open the notes".
  - Put-back text reads as plain text, and the cut count updates.
- **Merged with the parent's CTA ladder and core parts** (`claude/ui-prototype-6359fb` at f29f1a8). Every button is now `.pill` (`accent`, plain, `ghosted`). Inputs are `ui-input` and `ui-textarea`, the kbd is `ui-kbd`, and "Grading" uses `ui-status`. The local `.an-btn` is gone.
- **After the advisor's pass:**
  - The tokens move to `body`. The portaled citation popover resolves `--an-surface` to `#2a2826`, checked in Chrome.
  - `TalkControl` pauses its own loop. With `visibilityState` overridden to hidden, `animation-play-state` read `paused`, then `running` again when visible.
  - Space holds to talk: keydown went to listening, keyup to thinking.
  - The timer's zone word is the polite live region.
  - The diff's default is the margin.
  - Copy no longer calls Plux "it".
  - The fold into the done line settles over 220 ms, or fades over 160 ms under reduced motion.
- **The viewport.** Chrome kept the window at 1470×881 CSS px, and the resize to 1402×840 didn't take. Screenshots come out at 1402×840, scaled from that.
- **Not checked:**
  - Reduced motion was not toggled in a browser. It is handled in CSS.
  - Keyboard order through the whole lab was not walked.
- **Not scored by the blind reviewer,** because their stills were missing or from before the fixes: the empty and closed Notebook states, the lock on "your own words", the diff's edit state, and all motion.

## For the product lead to decide

1. **Does Plux play the interviewer itself, or another face?** The specimens use Plux's mark on the interviewer's lines, after the step-out line ("For 15 minutes I'm your interviewer…"). PRD `03b` line 98 lets other characters have their own manner and maybe another voice. Should the investor and the professor get their own coin (the T, ₹ and P squares here), or stay Plux in a role badge?
2. **The level words on the rubric.** The words are Missing, Thin, Solid and Strong, scored out of 4. The PRD doesn't fix a scale.
3. **What "agree" means.** It is coded as all three gradings within one level of each other (`agreement()` in `Arena.tsx`). The PRD says "counts when gradings agree", so this is a stand-in until the tech lead fixes the rule.
4. **"Try it anyway" on modalities that aren't offered (MOD-12).** Should it be a button on the card, or only something you get by asking Plux?
5. **Own words in the board hand (Virgil).** The student's own text uses the Board's chalk font, so it reads as theirs at a glance. Keep it, or use one type everywhere?
6. **The cheat sheet's colour** is paper: the only paper object in the Notebook, as the thing you take away. The alternative is the dark stock like everything else.
