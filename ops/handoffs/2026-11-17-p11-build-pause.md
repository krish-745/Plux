# Prototype 1.1 build: where it paused (17 Nov, tech-pm)

The build follows Part 8 section F's order (`docs/architecture/prototype-1-1-part8-review-and-revised-order.md`), with done-when lines in its section H. Workers follow `ops/handoffs/2026-11-17-p11-worker-brief.md`. On 17 Nov tech-pm chose to build S1–S6, tech-3's door port and the 4.1 re-sync now, as tech-pm's call; the leads can reverse any of them.

## Merged on `wbs/2.5-prototype-1-1`

| Step | State | Evidence |
| --- | --- | --- |
| A1 R0 repair | Done | All five graphs load on a fresh volume. tenacity is pinned. Insight: `ops/insights/I-p11-a1-baseline.md` |
| A2 door + gold eval | Done | One real call works. `LLM_FAKE=1` runs offline. Gold layer 1 matches tech-3's baseline |
| A3 R1–R4, L6–L8 | Done | `retrieve.py`, `sources.py`. Sources on every route. Coverage 100% recorded on all graphs |
| R5 chips | Done | Screenshots taken at phone width, in light and dark. The dock, the onboarding check and the chip dialog were not driven in a browser |
| A4 R7a side questions | Done | E6 real run: 0 made up, 0 wrongly declined. **The prompt was tuned on the E6 set over 3 runs, so do one confirming real run on fresh questions** |
| B1 R8 planner from Postgres | Done | Parity covers content and order. E1 is identical on disk and Postgres |
| B2 onboarding v2 | Done, v1 kept | v2 lost to v1. Insight: `ops/insights/I-p11-onboarding-v2.md` |
| B3 S1–S6 | Merged, **tests unverified** | The run was cut off. Run `test_s1..s6` first |
| B4 harness + injection | Done | `python -m evals --quick` runs. Injection: 0 leaks over 20 rows (template mode) |
| C2 P0 capture | Done | Event log, sessions, test tag, replay test. Plan-hash replay is not covered |

Last full suite before the B3 and A4 merges: 115 passed (and the gold eval fix made it 119). A4 reported 111 passed on its own branch.

## Next, in order

1. **Verify B3 (first run on 17 Nov: 20 passed, 2 failed, both in `test_s3_strength.py`: `test_no_copy_matches_the_guilt_word_list` and `test_the_words_the_api_serves_are_free_of_guilt` (some strength-bar copy hits the guilt word list); fix both before merging more):** `P1_TEST_DB=funda_test_s PYTHONPATH=. $V -m pytest prototype/api/tests/test_s*.py -q`, then the full suite: `prototype/api/tests evals/onboarding/test_kg_parity.py evals/professor_gold`. Don't pass `--timeout`, because the plugin isn't installed. Then `cd prototype/web && npm run build && npm run lint`, since B3 and R5 both edited the practise and start pages.
2. **Reset the dev stack:** run `sh prototype/up.sh reset` then `sh prototype/up.sh`. A B3 test run wiped the `p1_*` tables in the dev `funda` DB, and the image needs a rebuild with everything merged. Check the API comes up healthy with all five graphs.
3. **C1 `/admin` (V1, V2, V3, V6, V7):** a worker started it and was stopped before committing. Its partial work is uncommitted in `.claude/worktrees/agent-ade08e5b5e805571c` (a `main.py` edit plus untracked files). Either restart C1 from the prompt in this session's plan (Part 8 E and H row C1) or salvage that worktree.
4. **Small fixes found on the way:**
   - `rag.SCHEMA` (`p1_note_fts`) is built lazily on first use. Add it to `db.migrate()` and refresh it when notes change.
   - Past-paper text shows raw markdown tables and stray `**` (see R5's `past-light.png`). Render the markdown or clean it.
   - The Next dev overlay showed "3 issues" on the practise page. Check for hydration warnings.
   - Run one real E6 run on new questions, and run injection with a real model (`python -m evals.injection --live`).
   - The web onboarding page doesn't send `grades`/`cgpa`. This only matters for v2, which is off.
5. **The fresh-clone check** (Part 7 "fully functional" 1–6). Run it with no volume and no key, check that the images are under 5 GB, then run `python -m evals` in full.
6. **Below the line (Part 8 F):** D1 simulator, D2 R7b sweep (embeddings work with only `LLM_API_KEY`, see the A1 insight), D3 S0–S2 and R6, D4 V4/V5/V8.

## Open questions for the leads

- **S6:** a hold guards Proven only. A student who flags every wrong generated answer still sees a higher belief and strength bar while the hold is open, though not a higher Proven count. Should the bar use the lower of the two values?
- **S6:** flagging or clearing rebuilds beliefs without a re-plan. Should it re-plan, with T5 for the student's flag and T7 for the admin's clear?
- **B2:** onboarding v2 (grades prior plus mid-chain) didn't beat v1. On the current graph the check is 1.8% *worse* than no check on the topics it asks (E1 0.2478 vs 0.2434). E1's 20% bar needs a rethink with tech-2.
- **ME and gradable questions:** ME has 0 gradable questions, and Founder and Design have none. ME checks need tech-1's answers.
- `ops/status.md` on main still needs these 17 Nov tech-pm calls recorded: S1–S6 built before D008, door taken before 6.1, 4.1 re-sync.

## Environment notes

- Python: the venv at `C:/Users/Predator/AppData/Local/Temp/claude/12c1109fc1cb0443/00d9ec75-9fdd-430e-862c-aa2a3e9f00a7/scratchpad/venv/Scripts/python.exe` with `PYTHONPATH=.`. It lives in a scratchpad, so if it's gone, recreate it from `prototype/api/requirements.lock` plus pytest and langfuse 4.18.0.
- Worktrees made by the Agent tool are cut from `main`. Workers reset onto the local `wbs/2.5-prototype-1-1` (see the brief).
- Merged worker branches (`worktree-agent-*`) and their worktrees under `.claude/worktrees/` can be removed once 1.1 is verified.
