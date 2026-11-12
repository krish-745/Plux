---
date: 2026-11-12
handle: tech-pm
stream: 2
branch: wbs/2.3-architecture-v1
task: —
feeds: [4, 5, 6, 7]
---
# Handoff: architecture v1 docs (overview + deep in four parts)

## What changed
- `docs/architecture/` on `wbs/2.3-architecture-v1` (eb37f88, b8fb3f4): the outside draft
  reconciled with repo truth. Overview = box diagrams; deep = index + changelog (22 rows)
  + `deep/1-4`. All under the 40 KB budget. Nothing from the draft dropped; superseded
  items kept as labelled proposals.
- Key drift flagged, not resolved: 5 GB covers all images (I-401; D003 stale); AGE
  reopened (I-401, tech-lead call); draft D006–D018 renumbered OQ-1–14; D009 governs
  layout, events and engine names; embeddings bypass LiteLLM (fastembed, downloads
  weights); exam-paper OCR conflict (D002/D006 vs branch D007 vs CLAUDE.md);
  next_step order D009 vs HOME-09 (OQ-14).
- Teammate's MiniLM question answered in deep part 2 §5.3: model card confirms a
  256-word-piece default cap (trained on 128); windowed note vectors (~150 words,
  collapse to parent before RRF) proposed as a baseline fix once a tail-change test
  confirms fastembed's cap.

## Half-done
- No PR yet; branch not linked to a trail.
- Not filed: tasks for stream 4 (truncation test, word-piece count over
  work/04_chunks, windows, embedding via LiteLLM) and for D003's owner (record the
  written 5 GB answer). Need a lead's yes for cross-stream tasks.
- Second-half gold queries for kb/src/kb/eval (our stream) not written.
- Worktree at .claude/worktrees/arch-v1 can be removed after merge.

## Do first next time
1. Tech lead review of the doc; open the PR; link the branch to a trail.
2. Write the "answer only in a note's second half" gold queries (stream 2).
3. With a lead's yes, file the stream 4 and D003 tasks above.
