---
source: Theo (t3.gg), "Agents Sucked At UI (Until Today)", Nov 2026, https://youtu.be/xq0eB8vxeqk. Adapted: one blind Opus reviewer instead of a three-provider council.
---

# Evals: write the check first, then climb

## Eval-first, then ratchet

Binds every stream, not only engineering.

Every stream writes its eval before it builds, AI and otherwise. An eval is a fixed set of cases, a pass bar, and a command or checklist anyone can re-run. When a bar is met, we raise it. Then we raise it again.

| Family | What it checks | Starting bar (level 1) | Ratchet ideas |
| --- | --- | --- | --- |
| AI / tutor | Hints not answers, grounded claims, clarifying questions | 0 answer leaks on 20 practice prompts | More adversarial prompts, multi-turn leaks, other model providers |
| Agent | Right tool, valid plan, recovers from errors | Every plan valid on 50 profiles | 100+ profiles, edge cases, injected bad data, latency budget |
| Data | Courses, prerequisites, questions are correct and sourced | 100% of facts have a source link | 2 sources agree, coverage of every goal skill, held-out question quality |
| UI | The screen works for a real person | 3 tasks, 3 students, 2 of 3 succeed unaided; no console errors; readable at phone width | 5+ students, time on task, SUS score, screenshot diffs per release |
| Design | The idea is understood | A student can explain a "why" chip in their own words | 5-second test, first-click test, comparison with the old version |
| Product | It changes what students do | A tester reaches their first tested skill in one sitting | Comes back unprompted, control group comparison, would recommend |

Ratchet rules:
- **Write the eval first.** Every new task names the eval it moves, or adds one.
- **Met twice, raise once.** When a bar passes two runs in a row, raise it one notch: more cases, harder cases, or a tighter threshold. Log each bar with its date, so we can show the climb to judges.
- **Size the eval to the data.** With 3–6 testers, use pass/fail per person and quotes. With 20+, use rates. With 50+ profiles, use percentages and failure categories. Never claim significance from a handful.
- **A failing eval is a finding, not a failure.** Write it up and feed it to the stream it affects.
- Evals live in `evals/<stream>/` with a README showing the current bar and its history.

**How a climb runs** (full method in the next section):
- **Give the agent a score and a bar, and let it iterate.** Code verifiers come first.
- **Prompts and tool descriptions climb in two phases.** First to a perfect eval score. Then shrink to a third of the tokens while the score stays perfect.
- **Cases come from real failures** pulled from Entire sessions and agent transcripts.
- **Taste goes to fresh eyes.** For UI, visuals, lesson scripts and copy, one blind Opus reviewer scores each category out of 10 against reference products. It sees only a small context pack (the artifact, references, the rubric, a few named files and a few brain facts), never the conversation, earlier scores or the target. Its findings drive the next round. A climb passes after two rounds in a row with different lenses, with a cap of 8 rounds. It runs as a subagent in the local Claude Code session, with no cloud sessions.
- **A fresh-eyes climb ends with a person and students,** never with the score alone. The round log goes in the PR, and every bar and its date go in `evals/<stream>/README.md`.

## Hill climbs: how a single climb runs

Turn a problem into a score, give the agent the score and a bar, and let it climb until the bar is met. The bar is ours to raise. This is how "Eval-first, then ratchet" (above) runs day to day, for every stream, not only AI.

In the video, an agent took a product's UI from 6/10 to 10/10 across about 30 review rounds. It also cut the tokens used by its tool descriptions by 52–78% while keeping a perfect eval score. Two things made it work:
- the agent always had a score to push up
- the verifier was hard to fool

### Pick the strongest verifier you can

| Rung | Verifier | Use it for | Why |
| --- | --- | --- | --- |
| 1 | **Code**: tests, invariants, eval scripts | Plan validity, credits, answer leaks, recall@5, quiz keys, build-mode invariants, latency, tokens | Deterministic, cheap, impossible to charm. Always prefer it |
| 2 | **Code plus a second target** (two-phase) | Prompts, tool descriptions, context budgets | First reach a perfect score. Then optimise a second number (tokens, latency) while the first stays perfect |
| 3 | **Fresh eyes**: one blind Opus reviewer scoring against references | UI screens, visuals, lesson scripts, copy, product docs | Taste can't be asserted in code. One reviewer is noisy (the same screenshot can get different scores), so it scores references in the same pass and must pass two rounds in a row |
| 4 | **People** | Learning claims, "would teach with this", final design sign-off | Required for anything a student or judge relies on |

A climb on rung 3 always ends with a rung 4 check. Fresh eyes never ships a screen on its own.

### Two-phase climbs: perfect, then shrink

Use this for every prompt, tool description and context bundle.
1. **Phase 1.** Climb the eval to a perfect score: every case passes on the models we care about. Commit that as the baseline.
2. **Phase 2.** Flip the goal: "cut this to a third of its size and keep the perfect score." The eval is what makes the cut safe. Every cut is proven not to break anything.

The score will sometimes go down between rounds. That's information, not failure: revert or fix, then continue.

### Build evals from what actually went wrong

The video's tool-use eval started as 88 real failures pulled from the author's own history, sorted into categories. A strong model passed about 60 of them, and the eval then drove a fix. Do the same:
- Search Entire sessions and agent transcripts for times the agent did the wrong thing: `entire search "<symptom>" --json`.
- Sort the failures into categories, and make each one a case with its expected behaviour.
- Run the eval on the current prompt to get a baseline. That number is the bottom of the hill.

### Fresh eyes: one blind Opus reviewer

The video's council used three models from three providers. We use **one Opus reviewer**, the `fresh-eyes` subagent, and get its independence from what it doesn't see.

**What makes it unbiased: the context pack.** The parent agent hands it a small, curated pack and nothing else:
- **The artifact:** screenshots or files.
- **2–3 references** from `design/references/` (strong learning apps), plus last round's version, unlabelled where possible.
- **The rubric and categories.**
- **A few files it may read**, such as the relevant product doc or the design skill's checklist. Name them; don't hand over the repo.
- **At most 5 lines of product facts**, pulled with `entire brain recall "<topic>" --json` and pasted in. Example: "Learn mode stops and asks every 90 seconds; no exit traps."
- **A lens:** a P1 student on a phone at 11 p.m., a product designer, or an Adobe judge.

It never gets:
- the conversation that produced the work
- earlier rounds' scores
- the list of fixes made
- what we hope it will say
- the target score (in the video, telling reviewers the target bent their scores)

It runs in fresh context every round. It's read-only, so it can't change anything.

**One reviewer means more noise, so:**
- **Vary the lens across rounds:** student, designer, judge, then the student again.
- **Score the references in the same pass every round.** The signal is our score relative to theirs, not the raw number.
- **Pass on two rounds in a row.** The climb is done when two consecutive rounds, with different lenses, score every category at or above the bar and above the references' average.

**The findings drive the work, not the number.** Each round returns concrete findings: what's wrong, where, and the smallest fix. The parent fixes them, takes new screenshots and calls a fresh reviewer.

**Cost.** One Opus subagent call per round, inside the local Claude Code session on the subscription, with no cloud sessions. Cap at 8 rounds, then stop and ask a person.

### The round log (goes in the PR description)

| Round | Lens | Hierarchy | Type | Colour | Layout | Consistency | Next action | Motion | A11y | Refs (avg) | Changes made |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Student | 6 | ... | | | | | | | 8.1 | ... |

Keep before and after screenshots with arrows marking what changed.

### When the climb is done
- Two rounds in a row pass, as above.
- A person (the product lead for design) looks at the before and after and agrees. A judge-only climb drifts: in the video it turned grayscale until a person asked for colour back.
- For anything students touch, 3 students run the UI eval (above).

Then raise the bar on the next climb (9, then 9.5). That's the ratchet.

### Example hills

Starting points for the kinds of hill a learning buddy has. The team picks the real ones once it knows what it's building.

| Hill | Verifier rung | Bar to start |
| --- | --- | --- |
| Rule or plan validity on 100+ synthetic profiles | 1 | 100% valid, 0 violations |
| Answer leaks during practice | 1 | 0 on the adversarial set |
| Placement or diagnostic accuracy on simulated students | 1 | Within one band for 80%+ |
| Retrieval recall@5, citation precision | 1 | 0.85, 0.9 |
| Agent tool use (right tool, right args) | 1, from real failures | Perfect, then phase 2: tool descriptions at a third of the tokens |
| Context per call | 2 | Within budget with no eval loss |
| Lesson scripts | 1 (schema, timing) + 3 (pedagogy) + 4 | 100% + fresh eyes ≥ 9 + 18/20 human "would teach with this" |
| Key screens | 3 + 4 | Fresh eyes ≥ 9 in all categories and above the references; 2 of 3 students succeed unaided |
| Judge-facing copy | `/humanizer` + 3 | Fresh eyes ≥ 9 on clarity and voice |

Every climb logs its bar and date in `evals/<stream>/README.md`, so the climb can be shown to judges as a chart.

### Pitfalls
- **Judge-only climbs overfit to the judge's taste.** In the video, one run drifted grayscale until a person asked for colour back. Keep the person in the loop at the end of every rung 3 climb.
- **Non-determinism.** Never trust one score. Agreement across rounds and lenses, relative to the references, is the signal.
- **Shifting references.** Re-score the references every round, never reuse old numbers.
- **Token burn.** One reviewer per round, cap the rounds, cache screenshots, and prefer a rung 1 verifier the moment one exists.
