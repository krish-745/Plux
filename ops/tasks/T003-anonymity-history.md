---
id: T003
type: task
owner: tech-pm
status: open
stream: 2
feeds: [all]
assigned_by: product-lead
links: [D007]
updated: 2026-11-11
---
# T003: Strip Co-Authored-By trailers from history before submission

`scripts/anonymity-check.sh` fails on every branch because commit messages carry `Co-Authored-By: Claude` lines, which `docs/anonymity.md` forbids. From now on agents must not add them. Before the submission push, rewrite the submitted branch's history to drop the trailers (one squash or `git filter-repo --message-callback`), with both PS leads' yes, since it rewrites shared history.

**Done when** `scripts/anonymity-check.sh` passes on the submission branch.
