---
id: D014
type: decision
date: 2026-11-13
owner: tech-1
status: agreed
source: T015; tech-1's calls on 2026-11-13, made after an audit of kg/, pipeline/ and the ME raw data; agreed by the tech lead on 2026-11-13
---

# D014: The ME graph is a second root next to CSE, with a shared first year and one Postgres schema

**Decision:**
- **Two sibling roots.**
  - `kg/cs/` holds `cse/`, `aids/` and `common/`; `kg/me/` holds `me/` and `common/`.
  - Each root builds on its own: `kg/build.py --graph cs|me`.
  - Pipeline state is split the same way, into `work/cs/` and `work/me/`, picked by `FUNDA_GRAPH` in `pipeline/paths.py`.
- **One shared first year.**
  - Both departments have the same first-year courses.
  - `kg/me/common/courses/` holds byte-identical copies of the CSE common course files, with the same ids, so ME core skills can `requires` and `ref` them. A test keeps the copies identical.
- **ME ids never reuse CSE ids.** Outside `common`, no ME course, topic or skill id may reuse a CS id. `build.py` checks this across roots.
- **One Postgres schema.** CS loads first. The ME load adds only ME rows and skips the common rows that are already there. This goes into T006's schema doc.
- **ME scope:** the 4-year B.Tech, at full CSE parity (trees, tags, generation, difficulty, skill aliases).
  - Old 3-digit codes are folded into current courses through a map that tech-1 confirms row by row.
  - Out of scope: labs, M.Tech, the dual degree, and the open-elective (IDE) placeholders.
  - ME gets no goal nodes until the product lead decides (open question in `ops/status.md`).
- **`kb/tests/test_seed.py` moves to stream 4** in `ops/streams.yaml`, because it tests only the `kg/` seed. `kb/cse_kbv1.md` is already stream 4.

**Why:**
- **Separate roots keep the two programmes' work apart.** An ME pipeline run can't overwrite CSE tags or text. Before Part 3 adds a guard, `link.py` deletes every questions and notes file under its root before it writes.
- **Sibling roots, not ME inside `kg/`.** If the ME root sat inside the CS root, a CS build would see ME files: `real_course_codes()` searches every subfolder, and so would any future glob that went one level deeper.
- **A shared first year links better.** ME core courses build on the same first-year skills. A separate ME first year would cut those links.
- **One schema with a shared common** keeps the database simple. No table needs a graph column, and there is one copy of the first year.

**What it costs:**
- **The CSE paths move**, which streams 2, 3 and 6 read. The move is one commit, made in Part 2.
- **ME skills must be named apart from CSE skills,** for example `me_eigenvalues`.
- **If ME's first year ever differs,** the identity test needs an explicit exception, and the shared-common load needs revisiting.

**Open:** `pipeline/` still has no owning stream (open question in `ops/status.md`).

**Answered 2026-12-02 (product lead, PRD `10b` D2):** ME gets no goal nodes of its own for now. Mechanical students reach the shared goals (software, AI, analytics, quant, GATE, higher studies) through the shared skill pool, as D016 routes them. T126 brings the ME graph to CSE quality. ME-only goals can come later as a ticket if survey students ask for them.
