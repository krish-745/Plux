---
type: handoff
date: 2026-11-11
handle: product-lead
feeds: [1, 2, 3, 4, 5, 6, 7]
---
# Branches reorganised into WBS streams (D007)

**Read this first if you worked on any branch before 2026-11-11.** Nothing was lost. Every old branch tip is tagged `archive/2026-11-11/<old-name>` on origin, and its work continues on a WBS branch:

| Old branch | New branch | Stream and trail | What changed |
| --- | --- | --- | --- |
| `kb/v1` | `wbs/3.1-kb-ingest` | 3, trail #1 | One commit added: only scanned notes go to outside OCR (D006), with `kb/tests/test_ocr_route.py` |
| `Fruit` | `wbs/3.2-site-scraper` | 3, trail #1 | Same commits |
| `nihar/rawData` | `wbs/3.3-source-registry` | 3, trail #1 | Same commits |
| `crash` | `wbs/4.1-skill-graph` | 4, trail #2 | Same commits |
| `SpiderMan` | `wbs/5.1-research` | 5, trail #3 | Same commits, including the four planner commits pushed during the move (tag `archive/2026-11-11/SpiderMan-2`). Switch to the new branch before your next push. The app skeleton maps to several streams in `ops/streams.yaml`; see the finding on trail #3 |
| `AmericanCap` | merged into `main` | 2 | D001-D004 now on main |

**If you have local commits on an old branch**, move them over before pushing, or the old name comes back:

```bash
git fetch origin
git switch -c <new-branch> --track origin/<new-branch>
git cherry-pick <your-unpushed-commits>
```

**What else landed on main**

- D006: no exam paper, answer script or non-notes file goes to an outside service. Follow-up in T004.
- D007: seven streams, `ops/streams.yaml`, `scripts/overlap-check.sh`, one trail per stream (numbers in `ops/status.md`).
- First tasks: T005 (tech-pm), T006 (stream 4), T007 (research), T008 (tech-lead), T009 (tech-3). T003: strip `Co-Authored-By` lines before submission; stop adding them now.
- My T001 became T002, because `kb/v1` already had a T001.

**Half-done:** tech-1 and tech-2 are not yet mapped to stream 4 (engineer) and stream 5 (research) in `team.yaml`; the product lead will confirm.
