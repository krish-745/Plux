---
id: T003
type: task
owner: tech-pm
status: superseded
superseded_by: [T159]
stream: 2
feeds: [all]
assigned_by: product-lead
links: [D007]
updated: 2026-12-01
---
# T003: Strip Co-Authored-By trailers from history before submission

> **Superseded on 2 Dec 2026 by [T159](T159-submit.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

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

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T062](T062-boot-reset-and-measure-the-actual-image-set.md) artifact and [T033](T033-minors-rules-online-credit.md)/[T041](T041-deep-goal-source-map-collection.md) safe source manifest

**Produce an anonymous submission snapshot**

**Rows:** R-377. **Owner:** tech-pm; stream 7/runtime and leads review; product lead authorizes any later submission.
- Goal/boundary: release without leaking identities. Preserve `scripts/submission-snapshot.sh` from the earlier dry run; do not rewrite shared main or publish in this ticket. Code checks tree, metadata and images; no model.
- Paths/base: scripts under D007; use final T062 SHA in a new scratch clone, not the dirty worktree. Source check consumes T033/T041; T093 consumes this closure.
- Check F: create a local scratch snapshot with the repo script after inspecting it; run `scripts/anonymity-check.sh` with private local terms configured. Check one branch, only alias history, no agent layer, forbidden terms or secrets in uncompressed seed, image labels/layers and artifacts. A disposable synthetic forbidden path/author marker must be rejected; absence of the private-term check is a skip, not a clean result.
- Handoff: Engineering/PS §6. Report source and snapshot SHA, exclusion manifest, scan results and any approvals needed. Fallback: dry-run on a synthetic fixture without touching shared history.
