---
date: 2026-11-12
handle: tech-pm
stream: 2
branch: shared/t003-attribution-off
task: T003
feeds: [1, 2, 3, 4, 5, 6, 7]
---
# Handoff: T003 anonymity history, Entire access

## What changed
- `shared/t003-attribution-off` (pushed, commit 79b9ae3, off main 01b0288). It is not merged and not linked to a trail.
  - `.claude/settings.json` gets `"attribution": {"commit": "", "pr": "", "sessionUrl": false}`, which stops Claude Code adding Co-Authored-By trailers. It's unproven until a commit made after the merge shows no trailer.
  - `scripts/submission-snapshot.sh <source-ref> <new-branch>` builds one unsigned commit as the team alias from a ref's tree on a new orphan branch. It never rewrites shared history. Tested in a scratch clone: `anonymity-check.sh` goes from FAIL to PASS and the tree is identical.
- On main: T003 progress note (0cf756d). T003 stays open with three questions for both PS leads: which internal files to strip, who creates `.anonymity-local`, and the hand-in format.
- In the brain: the submission history is built fresh, with no shared rewrite.

## Half-done
- Entire: the personal account (`in.auth.entire.io`) logs in but isn't a member of the `et` org, so `trail show`, `link` and `finding` fail. An `et` org admin has to add it.
- Once access works:
  - Link the T003 branch to trail #5 with base main.
  - Post M-07 on trail #3 and the X00 status on trail #5 (text in `evals/README.md`).
  - Get one approval, then a PS lead runs `entire trail merge` (D008).
- Branch name: rename to `wbs/2.3-anonymity` or keep `shared/`? This needs a remote delete, so it's not done yet.

## Next
1. Check the org membership with `entire org list`, then do the trail steps above.
2. T005 remainder: the CSE data-quality report (deferred) and the gold-set move (with tech-3).
3. At submission, run `scripts/submission-snapshot.sh origin/main <name>`, then `scripts/anonymity-check.sh`.

## Standing
- The overlap check FAILs on wbs/3.1 vs wbs/4.1 (13 kb/ files) and on a duplicate D007 on 3.1. Neither is in tech-pm's paths.
