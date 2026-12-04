# Handoff from tech-3 to tech-1: NPTEL online courses for the graph (2026-12-04)

The online-course table now exists, so there's one load step for you. It's on `wbs/3.6-rules-tables`, in `seed/rules/`.

## What is ready

- `online_course.jsonl` has NPTEL's full Jul–Dec 2026 list, 1,054 courses. Each row has `nptel_course_id` (noc26-…), `nptel_id`, title, discipline, NPTEL domains, offering institute, weeks, credits, UG/PG level and dates. It has no instructor names.
- Credits follow NPTEL's recommended table: 4, 8 and 12 weeks give 2, 3 and 4 credits (source NC). The 4 courses with split durations have credits `not published`. Every row is `status: listed`.
- `online_match.jsonl` holds 216 suggested NPTEL courses for 128 of the 212 4th-year electives (semester 7 or 8), with up to 3 per elective. Each row has `score`, `confidence` (strong or possible), `verdict`, `verified_by` and `status: suggested: needs DAPC earmark (R020)`.
- The matching runs locally (TF-IDF on titles plus syllabus coverage), with no model and no network. `check.py --release` passes and all 36 tests pass.

## Tech-1: the graph

1. Load `online_course.jsonl` as online-course nodes, next to your T233 course load.
2. Load `online_match.jsonl` as an edge from each elective course to its suggested online course. Keep `status`, `confidence` and `verdict` on the edge.
3. Rules to keep: never mark a match approved, since the institute's committee earmarks courses (R020). Never link a Core course (R019). The 8-credit cap is R018 in `rule.jsonl`.
4. Done when the graph has the online nodes and edges and `check.py` still passes on the loaded data.

## Limits

- Nobody has checked the matches by hand yet. Some "possible" ones are weak.
- 84 electives have no close NPTEL course this semester.
- Only NPTEL is covered, not other SWAYAM providers.
- NPTEL's Jan 2027 list isn't out yet. When it is, rerun `online_courses.py` and `online_match.py` (the steps are in the README).
- The leads turned this table down earlier today. Tech-3 restored it on their own call, so please confirm with the tech lead before the graph load ships.
