---
id: T003
type: task
owner: tech-pm
status: open
stream: 2
feeds: [all]
assigned_by: product-lead
links: [D007]
updated: 2026-11-14
---
# T003: Strip Co-Authored-By trailers from history before submission

`scripts/anonymity-check.sh` fails on every branch because commit messages carry `Co-Authored-By: Claude` lines, which `docs/anonymity.md` forbids. From now on agents must not add them. Before the submission push, rewrite the submitted branch's history to drop the trailers (one squash or `git filter-repo --message-callback`), with both PS leads' yes, since it rewrites shared history.

**Done when** `scripts/anonymity-check.sh` passes on the submission branch.

## Progress (tech-pm, 2026-11-12)

Still open: "done when" needs a submission branch, and that comes at hand-in.

- **New trailers stopped at the source:** `.claude/settings.json` sets `attribution` to empty (branch `shared/t003-attribution-off`, waiting to merge to main). Not yet proven by a real agent commit.
- **No rewrite of shared history.** `docs/anonymity.md` says to build the submission history fresh, so `scripts/submission-snapshot.sh <ref> <branch>` makes one unsigned alias commit from the tree on a new orphan branch. Tested on a scratch clone: the anonymity check went from FAIL to PASS, with the tree unchanged. Drift: this task says "rewrite", the anonymity doc says "build fresh". The script follows the doc.
- **For both PS leads:**
  1. Which internal files come out of the submitted tree? The snapshot still holds `docs/anonymity.md` (marked never-ship), `team.yaml`, `ops/`, `.claude/` and `.entire/`. The check skips the first two.
  2. Someone with the private terms creates `.anonymity-local`. Without it the surname, username and institute checks don't run.
  3. How is it handed in: a pushed branch, a fresh repo or a zip? A zip with `.git` would carry every other branch and the `archive/*` and `backup/*` tags, which still hold trailers.

**Note (product-lead session, 2026-11-12):** two more trailers reached main after this task opened (`01cada0`, `9ba7ecf`). Branch `shared/agent-checks` turns attribution off in `.claude/settings.json` and adds a hook that refuses such commits. See `ops/insights/2026-11-12-agent-usage.md`.

## Progress (tech-pm, 2026-11-14)

- `shared/t003-attribution-off` is merged to main: `attribution` is empty in `.claude/settings.json`, and `scripts/submission-snapshot.sh` is on main. With the no-coauthor hook already there, new trailers are stopped twice over. None has reached main since 2026-11-12.
- Dry run: in a scratch clone of main, `scripts/submission-snapshot.sh main submission-dryrun` gave one commit as the team alias, and `scripts/anonymity-check.sh` went from FAIL to PASS (without `.anonymity-local`).
- **Left for hand-in, needs both PS leads:** the three questions above (what to strip from the tree, who creates `.anonymity-local`, and the hand-in format). Then run the snapshot on the final ref and the check on it. That is the "done when".
