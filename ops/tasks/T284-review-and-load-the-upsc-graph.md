---
id: T284
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T245, T238, T214, T179, T193, SCO-16, 03g]
feeds: [5, 6, 1]
assigned_by: tech-3 (proposed; the tech lead confirms)
updated: 2026-12-05
---
# T284: Review the UPSC graph wiring and load `goal_upsc`

**Why:** UPSC is a PS Appendix A persona, and 13 of our 136 profiles pick civil services. The tech lead named the graph `upsc` on 4 Dec (T238): built like `design` and `founder`, from outside-only courses, with no institute codes, and it sees only itself. tech-3 built all of it in T245 on `wbs/3.11-upsc-goal` (625e0321):
- `kg/upsc` with 13 outside courses and 25 resource files.
- `seed_data/kg/upsc`, the 16 seed tables.
- A `goal_upsc` node.
- A prelims mock blueprint, `bank/mocks/blueprints/goal_upsc.json`: GS 100 × 2 marks with −1/3 per wrong answer, and CSAT 80 × 2.5 marks with −0.83, qualifying at 33%.

T245 is waiting on one thing: your review of the graph wiring. Until it lands, a UPSC student gets no plan steps, no proof and no retrieval from any of this.

**Do:**
1. Review the graph wiring on 3.11-upsc-goal:
   - Every staged source covers a real skill.
   - Every G1 to G13 sub-area has 1 or more resources (G6, science and technology, is the new one).
   - The pack cards (CSAT, GS prelims, interview, mains writing) point at real skill IDs.
   - The `upsc` graph doesn't leak into the CS, ME or Econ graphs.
2. Check that `kg/build.py` and `kg/load_pg.py` load `upsc` as their own graph, the way `design` and `founder` do. Check that retrieval's `graph` parameter (DSY-10) can scope to it.
3. Write your findings as a short note on T245. Fix wiring bugs yourself, since `kg/` is your stream, or send them back to tech-3.
4. Port it onto the base at a merge window, with the tech lead's yes.
5. After the load, run one civil-services profile from the cohort through the planner.

**Rules that stay:** official UPSC papers, keys, NCERT and NIOS text are links only (PRD `10b` P11). No new collection (product decision, 3 Dec). Mains answers stay Practised until people mark them (T196).

**Check:**
- `uv run --project kb pytest kg/tests/test_upsc_goal.py kg/tests/test_v2_quant_upsc.py -q`
- `scripts/anonymity-check.sh` on `seed_data/kg/upsc/`

**Done when:** on the base, `goal_upsc` is in `kg_goals`, the tests pass, a civil-services profile's plan cites UPSC skills, and the UPSC mock starts.

**Where the data is (checked 5 Dec):** everything you need is in Git on `wbs/3.11-upsc-goal`: 80 skills, 526 resources, 221 questions, 1,933 edges and 1 goal in `seed_data/kg/upsc`. Two things to know:
- `kg_notes` for UPSC is empty. The 37 notes we wrote ourselves (CSAT, interview, GS) are in `kg/packs/notes/`, not in the graph's notes table, so retrieval can't find them yet. Load them as `upsc` notes with `covers` edges.
- The raw source files (the "More Data V2" archive) stay outside Git by design (T124). The graph holds metadata, summaries and links, which is enough to load and serve. `kg/upsc/apply_tags.py` reads tech-3's local lane folder, but you only need that to re-run tagging. The tagged output is already committed. Ask tech-3 if you want to re-tag.
