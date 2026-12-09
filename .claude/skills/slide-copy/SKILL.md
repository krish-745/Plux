---
name: slide-copy
description: Write and review the words on presentation slides in an Apple-keynote × McKinsey-exhibit style - action titles, hero lines, stat captions, unit and source lines, bento tile labels, section titles, closing lines. Use when writing or editing any pitch deck, keynote, investor or judge deck, report exhibit or chart title, or when asked to make slide text "Apple-like", "McKinsey-style", "minimal", "punchier" or "less wordy".
---

# Slide copy: Apple on the stage, McKinsey in the title bar

Distilled from a sourced corpus of 107 verbatim Apple strings and 61 McKinsey exhibit titles, plus published rules (Gallo, Minto, Zelazny, Slideworks, WWDC18 "Presenting Design Work"). The corpus with every URL: `~/MID_ADOBE_5709/deck/research/slide_copy_corpus.md`. When in doubt, open it and imitate a real string; don't invent a style.

## The split

Every slide carries at most three kinds of text:

| Layer | Job | Style | Length |
|---|---|---|---|
| **Action title** (McKinsey) | The one message of the slide, as a claim | Full sentence, sentence case, ends with a period | 8–17 words, ≤ 2 lines |
| **Stage text** (Apple) | What the eye lands on: a number, a word, a short line | Fragment or numeral; a period only if it is a *voice line* | 1–8 words |
| **Unit + source line** (McKinsey) | What the number means and where it came from | No period; fixed format | As short as it can be |

Read only the action titles of a deck in order and you should get the whole argument (horizontal logic). Everything else on a slide must prove its own title (vertical logic).

## Grounded rules (counted from 82 real 2024–25 keynote slides and 84 verified McKinsey titles)

These override anything below. apple.com product-page headlines are web copy, not slide copy.

1. **The title is the takeaway, in one sentence.** Subject, plain verb, object, one period. Aim for 8 to 17 words in a presented deck, and go shorter where you can. McKinsey's median is 17; 21 of 84 verified titles are 12 words or fewer ("Loss of learning leads to loss of earning.").
2. **One period per title.** Don't chop a thought into beats. Verified keynote slides with two or more periods: 2 of 82. McKinsey: 0 of 84.
3. **No "X. Y. Z." triads and no "Not X." reversals in titles.** Neither appears on any verified keynote slide or McKinsey title. When there are three things, use a comma list inside the sentence ("...cybersecurity risks, inaccuracies, and data leaks.") or stack them as labels on the stage ("Easier to use / Better security / Saves space").
4. **Apple's voice goes on the stage, not in the title.** Stage text is a noun label (76% of keynote slides) or a big number with a plain caption (22%). It has no period and makes no claim sentence: "Adaptive Power Mode", "5 million / Nights of sleep data".
5. **Put the number on stage with a caption that says what it counts.** Use it in the title only when the number is the finding ("Only 1 percent of C-suite respondents describe their gen AI rollouts as mature."). Every comparison names what it beats ("vs. AirPods Pro 2", "than the previous generation").
6. **No "you" in titles.** Name the subject: students, every plan, Plux, the agent, we. 0 of 82 keynote slides and 0 of 84 McKinsey titles use "you". The speaker says it (31% of WWDC25 caption lines).
7. **Use plain report verbs:** dropped, use, read, check, pass, follow, change, refuse, replace. No metaphor verbs ("moves", "keeps up", "slips", "unlock").
8. **Praise belongs to the speaker, if anyone.** Apple says "whopping", "amazing" and "groundbreaking" aloud and never puts them on screen. No adjective on a slide should only be there to praise.
9. **Keep the qualifier that makes the claim true** ("most", "nearly", "up to", "in 8 test cases"). Apple sometimes drops "approximately" from its slides. A judged deck cannot.
10. **Product-page headlines are not slide models.** "Oh. So. Pro.", "Small chip. Giant leap." and "More zoom? Boom." are apple.com web copy. On the 82 verified keynote slides, 1 is a two-beat (the end card).
11. **One exception: the closing card may be a two-beat,** as in Apple's "Shot on iPhone. Edited on Mac." Use it at most once per deck.
12. **Check the deck by reading only the titles, in order.** They must tell the whole story without the slides (McKinsey horizontal logic). Then read each one aloud. If it sounds like a slogan, rewrite it as a sentence. If it sounds like an abstract, cut it to its subject, verb and object.


## Action titles (McKinsey: for reports and read-only exhibits)

- **Say the so-what, not the topic.** "Revenue" is a topic. "Two in three students dropped a study plan last semester." is a finding.
- **Subject first, then a reporting or comparative verb.** McKinsey opens with the population measured ("Respondents…", "Employees…", "Organizations…") and then "report", "are more likely to", "expect", "has not yet delivered".
- **Median 17 words, range 7–23.** Over two lines means it holds two messages; split the slide.
- **Quantify in words in the title, in symbols in the unit line.** "Half of…", "More than a third…", "three times more likely", "Only 1 percent…". Keep "%" for the unit line. (A deck for a technical jury may use one exact numeral in the title when that number *is* the message: "169 of 169 plans pass the verifier.")
- **Forecasts hedge ("could"); measurements don't.** Never hedge a number you measured.
- **Tension is allowed once:** ", but", "while", "whereas".
- **Always a period.** All 54 action titles in the corpus end with one.

## Stage text (Apple)

- **One idea, under seven words.** "It's difficult to find seven words on ten of Jobs's slides." Corpus medians: hero claim 4.5 words, tile label 4, stat block 8.
- **The slide says the word; the speaker says the sentence.** "When Jobs says 'We're going to talk about music,' the only word the audience sees is 'Music.'"
- **Period = voice line; no period = data label.** "Scary fast." ends with a period because it is something you would say. "Up to 5x faster graphics" doesn't, because it labels a number.
- **Beats come in threes.** "Titanium. So strong. So light. So Pro." The two- or three-beat staccato is Apple's most common shape.
- **Noun phrases and physical verbs.** "Devours tasks. Sips battery." No abstractions (empower, leverage, unlock, seamless, revolutionary).
- **Superlatives carry a scope.** "The world's fastest smartphone chip." An unscoped superlative is a claim a judge can break.

## Numbers (both)

- **Stat block grammar (Apple):** qualifier on top in small type, the numeral huge, metric + anchor below.
  - Shape: `[Up to]` / **`6x`** / `faster AI performance than M1`
  - 24 of Apple's 32 stat blocks use "Up to"; use it only when the number is a best case.
- **Every big number gets an anchor:** a baseline, an earlier version of yourself, or an everyday object. "Numbers out of context are simply unimpressive." Apple's anchor is almost always its own previous product, so compare against your own first version before a competitor.
- **Numerals on slides, always.** Full figures with commas (17,147), not "17k", unless space forces it. Spell numbers out only in the script.
- **Tabular numerals,** and the same number of decimals within a comparison.

## Unit and source lines (McKinsey)

- **Unit line:** `Metric, by breakdown, unit (n = N)`. Example: `Share of "proven" skills that failed the next three new questions, % of skills (n = 1,261 students)`.
- **Source line:** `Source:` + owner + instrument + dates + `(n = N)`. Multiple sources take semicolons, months are abbreviated, ranges take an en dash. Example: `Source: Team survey, Dec 2026 (n = 92); 30 interviews`.
- Say so on the slide when a number comes from a simulation, a synthetic set or a self-reported survey. A judge reading the footnote must never be surprised.

## Section titles and closers

- **Section titles** are 2–6 words, often an idiom twist ("Happily ever faster.") or a single noun.
- **The closing line** is the vision, not a feature: what the world looks like after. One sentence a student could repeat to a friend.

## Rules from the source material

- Define the problem in a single sentence (WWDC18).
- Contrast today's reality with a better future (WWDC18).
- Fit the headline in 140 characters, subject-verb-object (Gallo).
- Three is more memorable than six (Gallo).
- Strip everything that isn't essential, then summarise (WWDC18).
- Sentence case everywhere, consistently (Apple HIG; McKinsey.com).

## Review checklist (run it on every slide)

1. Does the title state a finding, as a sentence, with a period, in ≤ 2 lines?
2. Do the titles alone tell the story in order?
3. Is the stage text under seven words, with a period only on voice lines?
4. Does every number have an anchor, a unit line and a source line?
5. Is every superlative scoped and every forecast hedged?
6. Is there exactly one message, so the slide can be read in three seconds?
7. Banned: revolutionary, AI-powered, unlock, empower, seamless, leverage, journey (as a buzzword), em dashes in judge-facing copy.
8. Would the speaker say these exact words? If the slide repeats the script, cut the slide text.

## Rewrites (before → after)

| Before | After | Why |
|---|---|---|
| Survey results | Two in three students dropped a study plan last semester. | Topic → finding |
| Our AI-powered engine leverages FSRS-7 | Reviews arrive just before you'd forget. | Mechanism → outcome; no banned words |
| Latency: 3.7s avg | **3.7 s** · average real agent turn · p95 7.1 s | Stat block grammar |
| Best question picker | Beats every baseline we tested on 1,261 real students. | Scope the superlative |
