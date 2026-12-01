---
id: T045
type: task
owner: tech-2
status: doing
stream: 5
feeds: [2, 1]
assigned_by: tech-pm
links: [T020, D019, MOD-01, MOD-06, M-27]
updated: 2026-12-01
---
# T045: Test the level rules (Beginner, Intermediate, Advanced); settle the Advanced conflict

**Why:** the pass counts and bands behind the three levels were carried over from v0.2 and the research draft. Apart from the proof rule (e12), none was tested; most are tagged [untested] (`04e` §5, `research/03a` §3, `research/02b` §6.3). The two files also disagree on Advanced.

**What the files say now:**
- Beginner: 2 different passes at the easy band or above, hints allowed (`04e` §5). `03` §3.2 says "passed checks on the easier items".
- Intermediate: the proof rule in force (today fast-K bar + Elo, D019). Equal to Proven.
- Advanced: Intermediate plus passes at the hard band with a timed or mixed one. `03` §3.2 says one hard pass plus one timed pass. `04e` §5 says two different hard passes, one timed or mixed.
- Bands from a raw 4 to 16 rubric score: easy 4 to 7, medium 8 to 11, hard 12 to 16 [untested cuts].

**Do:**
1. Settle the Advanced conflict with the product lead and tech lead, then correct the file that is wrong.
2. Run a sweep on the e12 harness over the 132 dev profiles (held-out 30 untouched), 3 seeds: passes per level (1, 2, 3), hard passes for Advanced (1 or 2), and the band cut-offs.
3. Report per setting: false Proven or false Advanced (bar 5%, M-27), checks to reach each level, how many topics reach each level, and how many topics show "not checkable yet" because a band has fewer than 2 questions.
4. Write the result as an `ops/insights/` file and a decision proposal. If a number cannot be tested on simulated students, say so.

**Done when:** the sweep results are in an insight, the two PRD files agree, and each chosen number has a measured reason or is marked untested with the reason.

**Note:** the question that prompted this assumed Beginner needs one pass. It needs two different passes.

**Note (tech-2, 2026-12-01):** sweep done on simulated students, see `ops/insights/I-507-level-rules-sweep.md` (branch `wbs/5.3-t045-level-sweep`). Advanced untestable on today's bank (1,323 of 1,587 topics have under 2 hard questions); proposal for the leads in the insight. Waiting on the leads to settle the Advanced conflict before the PRD files are corrected.
