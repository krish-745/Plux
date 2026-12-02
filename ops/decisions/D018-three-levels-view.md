---
id: D018
type: decision
owner: tech-1
status: agreed
stream: 4
feeds: [5, 1]
links: [D004, D013]
updated: 2026-12-02
---
# D018: three levels for the student (course, topic, micro-topic), stored as exactly that tree

Proposed by tech-2 (stream 5) on 2026-11-15, taken by tech-1 on the same day. This file needs the product lead's yes on what the student sees before it becomes `agreed`.

1. **Storage is the same three levels** (tech-1, 2026-11-17; changed from "a tree of any depth"). A topic holds only skills, never another topic, and `kg/build.py` refuses one. The 119 middle topics were dissolved into their L2s (`work/cs/levels/flatten.py`); no L2 went over 8 and no course's skill set changed. `kg/build.py` still writes `out/levels.json` (on `wbs/4.1-knowledge-graphs`, not merged yet).
2. **L1 is a course.** The institute names it.
3. **L2 is a top-level topic.** The view lists them in syllabus order. There are no middle groups, so no headings inside an L2.
4. **L3 is a leaf skill**, a micro-topic. It takes 20 to 60 minutes, and 1 to 3 short questions prove it.
5. **Size targets.**
   - Each L2 holds 3 to 8 micro-topics. The aim is 90% or more of L2s inside that range, and no L2 with only one.
   - Each 3-credit course holds 20 to 40 micro-topics.
   - The build prints how many L2s are inside the range.
6. **Proof and the belief update happen on L3 only.**
   - L2 progress is the share of its L3s proven.
   - L1 progress is the share proven across the course's L2s.
   - A micro-topic two courses share by `ref` is one node and is proven once.
7. **Prerequisites stay on L3** (`requires`). L2 order and L2 "needs" are derived from them, never written by hand.
8. **This replaces tech-1's 536-topic draft** (local, not in git), which grouped about 3 skills into each L3. The syllabus gaps and missing links that draft found still apply to the tree.

**Open for the product lead.**
- Does the week plan lead with cards or with course topics?
- Stub courses (HSS, IDEs) stay in the plan with no topics until their syllabus is written.

**Starting counts (CSE).**
- 402 L2 topics. 73% hold 3 to 8 micro-topics, 14 hold one and 27 hold more than 8.
- 1,587 L3 micro-topics.

**Product lead's yes (2026-12-02, PRD `10b` D4):** the week plan leads with cards, each labelled with its course and topic. Progress rolls up micro-topic → topic → course. Stub courses (HSS, IDEs) stay on the plan, marked "syllabus not written yet".
