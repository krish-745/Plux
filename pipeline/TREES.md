# Task: write one course's skill tree from its syllabus

`<graph>` is the graph being built (`me`); the dispatcher fills it in, with the course id `<ID>`.

**Input:** `work/<graph>/trees/in/<ID>.json`.
- `course`: id, name, type, semester, L-T-P-C, credits.
- `syllabus`: the course page from the curriculum.
- `known_skills`: leaf skills from the first year and earlier-semester courses, each with `id`, `name` and `under` (its topic path).

**Output:** one file, `work/<graph>/trees/out/<ID>.json`, written with the Write tool. The format is `kg/SCHEMA.md` ("Source files"):

```json
{"course_id": "<ID>", "course_name": "...", "course_type": "Core", "semester": 5, "ltpc": "3-0-3-4.5", "credits": 4.5,
 "topics": [
  {"id": "fatigue_design", "name": "Design for fatigue", "source": "syllabus", "children": [
    {"id": "sn_curve_endurance_limit", "name": "S-N curve and endurance limit", "source": "syllabus"},
    {"id": "fatigue_stress_concentration", "name": "Fatigue stress concentration factor", "source": "syllabus",
     "requires": ["sn_curve_endurance_limit"]},
    ...]}]}
```

Copy `course_id`, `course_name`, `course_type`, `semester`, `ltpc` and `credits` from `course`.

## The three levels (D018). These sizes are checked, so keep to them

| Level | What it is | Size |
| --- | --- | --- |
| L1 | the course | 3 credits: 20 to 30 micro-topics. 4 to 5 credits: 28 to 42. A lab-heavy course (P ≥ 3, L ≤ 1): 12 to 20. |
| L2 | a top-level topic: one syllabus unit or heading, named as the syllabus names it | **3 to 8 micro-topics each.** Never 1. Never more than 8. |
| L3 | a leaf skill (micro-topic): one idea a student learns in 20 to 60 minutes and can be tested on with 1 to 3 short questions | one node |

- **Depth: exactly three levels.** Every L2's `children` are leaves or refs only, never a topic with its own `children` (`build.py` refuses one). A natural sub-heading with 3 or more ideas becomes its own L2.
- **When a unit is too small or too big.**
  - A syllabus unit with fewer than 3 learnable ideas joins its nearest neighbour as one L2. Name the L2 for both.
  - A unit with more than 8 is split into two L2s, along the syllabus's own sub-headings.
- **Lab lists.** Experiments in "List of experiments" become skills only when they teach something the lectures don't, for example "Calibrating a strain gauge". Put them in one L2 named for the lab work. Skip pure drawing or demo sessions.
- **What to leave out.** Objectives, outcomes, assessment and the text list are not topics.

## Leaf skills

- **Names.** Name the idea, not a tool or an activity.
  - Good: "Goodman criterion for fluctuating stress", "Euler's turbine equation".
  - Bad: "Introduction", "Applications", "Overview", "Using MATLAB".
- **Ids.** snake_case, specific and unique across the whole repo. Put the subject in them (`gear_tooth_bending_lewis`, not `bending`). Never use a course code in an id or a name.
- **`source`.** `"syllabus"` when the syllabus names the idea. `"inferred"` when it is a needed step the syllabus implies.

## Links to other courses

- **`ref`: an idea is taught again.** When the syllabus teaches again an idea that is in `known_skills`, add `{"ref": "<that id>"}` inside the L2 where it belongs, instead of a new leaf. Do this only when it really is the same idea at the same depth. A ref counts as one micro-topic of that L2.
- **`requires`: one leaf depends on another.**
  - It goes on leaves only.
  - It lists ids of leaves in this file, or ids from `known_skills`.
  - Use it for real prerequisites (the strain-energy leaf needs the stress-strain leaf). 0 to 2 per leaf.
  - Never point a requires at a later leaf of the same course in a way that makes two L2s need each other.

## Rules

- Do not write a person's name, the institute's name or any real course code (two letters and 3 or 4 digits, such as `XY1234`) anywhere. Course ids like `MEX23` are aliases and are fine.
- Do the whole course now and write the file once. Then reply with "done <ID>: <L2 count> L2, <leaf count> leaves".
