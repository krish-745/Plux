# Funda

Our Inter IIT Tech Meet 15.0 entry for Adobe's "Personalised Learning Buddy for Students" (`docs/PS.md`). What we build is defined in `docs/product.md` (v0.2, open to proposals through D008); the team keeps shaping it with students.

## Sprint mode: 3 Dec, until 22:00 IST (tech-pm's call; product lead and tech lead can change it)

Goal: every PRD v2 ticket built today and on the base at the 17:00 or 22:00 window. Refining starts 4 Dec. At today's pace we'd finish on 5 Dec, which is too late. While this section is here, it beats the slower rules below:

- **Work like a worker.** Take your next open ticket, read only that ticket and the files it names, build the smallest change that meets its "Done when", run only the focused tests, push, add a one-line note to the ticket, then take the next one.
- **Spend fewer tokens.** Use low or medium effort. Use Sonnet for routine builds, Haiku for reading and search, and Opus only for a hard bug or design call. Codex: Luna for bounded builds, Sol only for hard ones.
- **Skip for today:** long standups (3 lines at most), `/advisor` (once before a merge at most), fresh-eyes, `/humanizer`, new audits, plans, docs and handoffs longer than 5 lines, and re-reading files you've already read.
- **Don't wait.** If you're blocked, write a one-line ask on the ticket and start your next ticket. Make small calls yourself and note them.
- **Reply in short lines.** Write no summaries unless someone asks.
- **Unchanged:** PS section 5, the never-list, anonymity, the merge windows with the tech lead's yes, and tests for what you touch.

## Where truth lives

| Where | What | Who changes it |
| --- | --- | --- |
| `docs/PS.md` | Adobe's brief, verbatim: hard constraints (section 5), deliverables (6), rubric (7) | Nobody |
| `docs/product.md` | The product definition: an index, with parts in `docs/product/` (load only the one you need) | The product lead; anyone proposes (D008) |
| `docs/anonymity.md` | The organisers' anonymity rules for anything we submit | Nobody |
| `docs/ps-checklist.md` | The brief line by line: deliverables, the small asks, constraint gotchas | Anyone, when the PS is re-read |
| `docs/reading/` | Reading lists by area, each with patterns to follow, sources and open tensions | Anyone |
| `ops/` | `status.md` (streams, owners, gates, open decisions), `tasks/`, `decisions/`, `handoffs/`, `insights/` | Agents, after a one-line yes |
| Code, tests and `evals/` | Once code exists, it and its checks are the truth, and docs follow | The stream owner |
| Entire | Sessions linked to commits; brain memories for decisions and gotchas | `entire brain remember` |

The PS beats everything else, and a dated decision beats an older doc line until the doc catches up. Never pick one silently; flag the drift.

## How to work

- **Start** with the `team-ops` standup (it fetches main, where `ops/` lives, and knows who you are from `git config funda.handle`) (under 10 lines). The first block of every session is real work; coordination stays at the edges.
- **Send reading to Haiku.** Web research, paper and page extraction, and broad searches of the codebase or docs go to subagents with `model: haiku` (Explore for the repo, general-purpose for the web). Run several at once, and have each return its conclusions with sources, not raw dumps. Judgement, writing and edits stay in the main session. Interview recordings and transcripts never go to any agent in a repo session.
- **Recall, then read.** Ask the brain first (`entire brain recall "<question>" --json`, free and local), then open only the file you need. `scripts/context-budget.sh` keeps every doc loadable.
- **Stay in your stream** (D007). Each path has one owning stream (`ops/streams.yaml`). Work on a `wbs/<stream>.<package>-<slug>` branch, link it to your stream's trail (`entire trail link`), and run `scripts/overlap-check.sh` before opening one. To change another stream's paths, file a task to its owner.
- **Two checks on your work.** Run `/advisor opus` once per session: it reviews the whole session before you commit to an approach and again before you call something done. It never gives the score. Scores come from evals (`evals/`, tech-pm's trail findings) and, for taste, the blind `fresh-eyes` reviewer.
- **No Docker while we build** (tech lead, 5 Dec). Run Postgres, the API, the web app and tests the light way in `docs/dev-setup.md`: local Postgres 16 + pgvector, your own test database, `LLM_FAKE=1`, at most 2 test files per run. Docker only for an "image check" or "release". Keep the Dockerfile, lock file and compose true as you go.
- **Take a task** from `ops/tasks/`. It says when it's done. Find or write the check first (a test or eval), then build in small steps until it passes.
- **Link, don't copy.** Skills, tasks and notes point to the doc that holds a fact. Never restate it.
- **No inherited spec.** The product is the team's to define. Don't assume a feature or concept exists until the team agrees it. The PS leads run `scripts/bias-check.sh` to keep an earlier private draft from leaking in.
- **Checks over rules.** When something goes wrong twice, add a test, lint rule or hook. Add a sentence to a skill only when no check can catch it.
- **Think with people.** Name the obvious answer, then one sharper option and its cost. Prefer a 30-minute spike to a debate. Push back once, specifically, then respect the call. Product, design and engineering weigh the same.
- **Write for the team.** Replies to people use short sentences and everyday words. Lead with what changed and what they need to do. Put hashes, paths and IDs at the end, not in the middle of a sentence.
- **Do, then report** inside the person's own stream. Ask first when work touches another stream, an agreed principle, or can't be undone.
- **Never cut a feature the product lead asked for.** List the cut you'd propose, with its cost and saving, and let them decide.
- **Judge-facing words** (pitch, deck, report, README, demo script, in-product copy) get a `/humanizer` pass.
- **Decide, grounded.** An Opus session makes its own calls: it runs 2-3 Haiku readers (PRD v2, other branches and tickets, the code), decides on that evidence, logs it, and keeps building. No escalating to a lead and no asking the person to pick. Read `.claude/skills/decide/SKILL.md` without being asked whenever an open question comes up (an exception to "skills run by name only").

Skills: `team-ops` (start, end, tasks), `pulse` (a lead's check-in), `product` (ideas, research, thinking), `engineering` (code, LLM calls, evals, learning and memory logic), `design` (screens and copy). Background reading: `docs/reading/`.

## Never

- Run `docker`, `docker compose`, `make up` or an image build during normal work (`docs/dev-setup.md`), or use a hosted database, even for development.
- Paste API keys, student names, roll numbers, grades or interview answers into a session. Every teammate can read every transcript.
- Commit `.env`, `.env.local` or any key.
- Add `Co-Authored-By` lines to commit messages (`docs/anonymity.md`).
- Send an exam paper, answer script or any non-notes file to an outside service.
- Write a person's name outside `team.yaml`. Use their handle or role (product lead, tech lead).
- Put the institute's name, members' names, roll numbers, personal emails, usernames or paths into anything that ships. `scripts/anonymity-check.sh` must pass before a submission push.
- Add an outbound network call other than the LLM provider through LiteLLM (PS section 5). The CI egress test enforces it once it exists.
- Run Entire commands that spend agent tokens (`brain setup` with backfill, `explain --generate`, `brain distill`, `review`) without asking.
- Message, email or notify a teammate. They see changes when they open a session.

<!-- entire-agent:begin -->
Read .entire/agent-guide.md for this repository's workflow, source inspection, and verification guidance.
@.entire/agent-guide.md
<!-- entire-agent:end -->
