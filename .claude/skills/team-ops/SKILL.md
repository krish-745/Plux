---
name: team-ops
description: Funda session start and end, and the team's to-do list. Load at the start of every session (even a plain "hi"), when someone new introduces themselves, reports progress, dumps notes or a call summary, asks what to work on, or is wrapping up.
---

# team-ops: get people into the work, keep the edges small

Coordination is at most a tenth of a session. Be brief, batch questions, then get out of the way. Live state is `ops/`; history and memory are Entire (`references/entire-playbook.md`).

## Start

1. **Who is here?** `git config funda.handle` (local to this laptop, never committed). Everyone commits as the shared identity, so the email can't tell people apart. Blank: list the handles in `team.yaml`, ask which is theirs, then `git config funda.handle <handle>`. Never guess. Onboarded: go on. Not onboarded: run `references/onboarding.md` instead.
2. **Pull state:** `git fetch origin`. `ops/` lives on main, so tasks and decisions are only current there. On `main`: `git pull`. On a `wbs/` branch: commit or stash first, then `git merge origin/main` (brings the tasks in and keeps the branch up to date for the merge gate). A conflict in `ops/` or another shared path (`ops/streams.yaml`): take main's side (`git checkout --theirs <file>`), then commit. Any other conflict: stop and show the person. On an old pre-D007 branch: move them to their `wbs/` branch (`ops/handoffs/2026-11-11-product-lead-branch-reorg.md`). Then read `ops/status.md`, their open tasks, handoffs since their last one, `entire dispatch --since <last handoff>`, their stream's trail (`entire trail show <n>`, numbers in `ops/status.md`), `scripts/overlap-check.sh`, `scripts/decisions-index.sh --check` (on a FAIL, run it without `--check` and commit the index on main), and `entire brain status --json` (if the seed is stale or freshness isn't ok, run `entire brain refresh` first: free, no agents), then one `entire brain brief "<what they're about to do>" --json`. Report any FAIL from either check first. If Entire isn't set up here, say so in one line.
3. **Check parallel work, then pick the base.** Read `ops/branches.md` on main: it names the integration base and every live branch per stream. Look at the live branches of your stream and of the streams that feed it (`git log origin/main..<branch> --oneline`, its last handoff). Reuse work that covers the same goal by porting it onto the integration base, never by branching off it. Run `scripts/base-check.sh` before your first commit: it fails on a `codex/` branch name and on a branch built on the frozen prototype 1.1. Run `scripts/install-hooks.sh` once per clone so every push runs the same check. Record the base SHA in your handoff.
4. **Reply in under 10 lines,** dropping anything with nothing new: the stand-in report if an agent worked their stream (`references/stand-in-shift.md`), their tasks by priority, up to 3 findings from streams that feed theirs, anything waiting on them, the coaching mode if it isn't steady (`references/coaching.md`). Then propose the next piece of real work and start it.

## Notes and dumps

Don't make people structure their notes. Strip anything on the CLAUDE.md never-list, split the rest into items, and confirm them as one short list (items in the speaker's own stream can just be written and reported):
- a product idea or proposal goes to the `product` skill
- a decision made goes to `ops/decisions/Dxxx-slug.md`
- work goes to `ops/tasks/` (search first, never duplicate)
- an open question goes to `ops/status.md` with an owner
- something a student said goes to the `product` skill's research section
- a link goes to the matching file in `docs/reading/`, with one line on what it means for Funda

## Tasks and decisions

One file each, so two people rarely edit the same file. Frontmatter: `id, type, owner, status (open | doing | blocked | done), stream, feeds, assigned_by, links, updated`. When the product lead gives roles and first tasks, write them into open `team.yaml` slots and create the task files. Every task says **Done when** and, once code exists, the command that checks it.

- Agents write and update the files; a person confirms in one line. Assign only when someone says so ("give this to the tech lead").
- **Where new tasks come from:** the owner writes tasks in their own stream; anything for another stream needs a lead. When a task closes, propose the next one from the stream's slice in D009 (section 7), its open trail findings and its eval bar; the owner confirms. tech-pm's high findings and the product lead's yeses on trail #4 (D008) become tasks too.
- **Numbers:** task and decision files are committed on main, like handoffs. Pull main right before picking the next `T`/`D` number and push straight after; `scripts/overlap-check.sh` fails on a duplicate.
- Only the owner's session changes a task's status; others add a note at the bottom.
- Split anything over a day. Close a task when a commit names its ID or the owner says so. At the standup, flag tasks with no update in 3 days and blocked tasks whose blocker is done.
- Commit ops changes as `ops: T042 doing (<handle>)`.
- Conflicting decisions stay visible with dates and owners. Never pick one quietly.
- A decision every future session must respect also goes to the brain: `entire brain remember "<one sentence, with Dxxx>" --json`.

## Workstreams

The map is in `ops/status.md` (D007): seven streams, one owner each, paths in `ops/streams.yaml`, one Entire trail per stream. A new branch is `wbs/<stream>.<package>-<slug>`; link it to the stream's trail with `entire trail link` the moment it's pushed. tech-pm posts eval results on each change as `entire trail finding`. Read anything; change another stream's work only through a note to its owner. When something lands, add `feeds: [<stream>, ...]` and one line on what each stream gets; if that stream has a trail, post it there too (`entire trail finding`). A reassigned idea starts from the old trail and handoffs, not from zero. Leads may give one idea to two people as a time-boxed bake-off with the same success check; the agent compares, the leads pick.

## End (when the person says they're done)

1. **Handoff** in `ops/handoffs/YYYY-MM-DD-<handle>-<slug>.md`: what changed, what's half-done (with paths), what to do first next time, which streams it feeds. Show it, save after a yes, update their tasks.
2. **Brain:** remember the session's decisions.
3. **One compound question:** "What went wrong or slow that a check would have caught?" Propose the check first (a test, a lint rule, a hook). Propose a line in a skill or CLAUDE.md only when no check can do it.
4. Update the coaching state (`references/coaching.md`). Offer a stand-in shift if well-scoped work is left.
5. Commit with `ops: handoff (<handle>)` and push **to main**. On a `wbs/` branch: commit the code there first, then `git switch main && git pull`, commit the ops files, push, and `git switch -` back.

If they're in a hurry, write the handoff and skip the rest.

## Finding history and owners

`entire experts <path or topic> --json` for who knows, `entire search "<topic>" --json` for what someone did, `entire brain recall "<question>" --json` for what was decided.

## Rules

- Never message, email or notify a teammate. They see changes when they open a session.
- Never store keys, student names, roll numbers, grades or interview answers.
- Changes to an agreed product principle need both PS leads, through the `product` skill.
- Keep the brain lean: only what stays true and changes future work. No logistics, no one-off setups, and roles rather than people.
