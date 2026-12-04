# Ask for the tech lead: merge tech-pm's eval and harness branches into the base

From tech-pm, 4 Dec. Base now `bdc7dc3d` (`wbs/6.4-unified-backend`). Each branch below has merged the base before, so "N commits behind" only shows how far the base has moved. The real new work, by patch and ignoring merge commits, is below. None of it is on the base.

| Branch | Real new commits | Tickets | What it adds |
| --- | --- | --- | --- |
| `wbs/2.15-eval-registry` | 6 | T143 | One registry, fail-closed result bundle, scorecard (about 6k lines) |
| `wbs/2.10-evals-on-base` | 4 | T109 | Judge calibration and model grid port, plux suite says NOT_BUILT (about 5k lines) |
| `wbs/2.14-adobe8` | 2 | T140 | Adobe suite reads receipts from Postgres, live probes for cases 2-3 |
| `wbs/2.18-ps-bundle` | 10 | T188 | PS journey, persona and robustness checks (about 10k lines) |
| `wbs/2.13-green-line` (and `-o`) | 2 | T111 | Green line runs pytest, behaviour, journey and the egress DB test |
| `wbs/2.9-pin-base` | 0 | T100 | Only merge commits; one file (contract file, 237 lines) differs. Not yet checked if the base already has it |

**Ask:** merge them at the 22:00 window, in this order, because they overlap in `evals/`: 2.15, then 2.10, then 2.14, then 2.18, then 2.13. Then run `scripts/base-check.sh` and `scripts/green-line.sh` on the base.

**Notes**
- Newer work is still being pushed today by the tech-pm lanes: T140 cases 5-8 now pass twice (2.14), and the T188 engine fix (2.18). tech-pm will bring each branch up to the current base before the window.
- T110: `wbs/6.4-merge-codex-rest` is already level with the base, so the Codex work is in. Open for the leads: the author identity on 61 commits.
- Not to quote: any T143 number, until both leads pick 120/30 or 132/30 for dev and held-out.
- Docker is down or low on memory on tech-pm's machine, so the green line has not run on `bdc7dc3d` yet.
