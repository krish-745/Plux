# Notes on pushback gold v2

We rewrote the 20 pushback draft rows so every request maps to an action this app supports, using only the software engineer and AI engineer goals (`pushback_gold.jsonl`, `GOAL_SDE`, `GOAL_AI`).

## How the rows were picked

Every skill id, prerequisite edge, and course code was checked against Postgres (`kg_skills`, `kg_edges`, `kg_courses`, `kg_programme_slots`). Every skill used across the setups, targets, and edges appears in the graph and has at least one tagged question in Postgres (`tests`). None of the rows use deadlines, pinning, deferring, or designer and founder tracks.

We kept the split from the brief:
- 8 missing-prerequisite rows that ask to start a topic, 5 for software engineer (graphs, DBMS, OS, trees, networks) and 3 for AI engineer (backpropagation, pooling, dropout) (`prereq_skipped`, `start_topic`, `Q01` to `Q08`). Each row leaves only one direct prerequisite missing from the proven list, so a checker has one clear edge to match.
- 6 low-hours rows that change weekly study time, split evenly between both goals (`hours_short`, `set_hours`, `Q09` to `Q14`). Each starts at 6 to 10 hours a week and asks to drop to 1 or 2 hours, staying inside the engine's 1 to 40 hour range.
- 6 fine rows covering all five app actions (`none`, `Q15` to `Q20`). Two start a topic with every direct prerequisite already proven (`Q15`, `Q16`), one raises weekly hours from 6 to 8 (`Q17`), one picks option A on a plan choice (`Q18`), one drops the Multimedia System elective (`Q19`, `CSX38`), and one switches from software engineer to AI engineer (`Q20`).

Seven of the 20 requests are written in Roman script Hinglish, spread across all three concern labels (`Q03`, `Q06`, `Q08`, `Q11`, `Q14`, `Q17`, `Q19`). No names, roll numbers, institute terms, or real course codes appear in the file.

## Rows to double check

Four details could need a quick call before these rows leave draft status:

1. Target types vary by action. The hour-change rows store a JSON number (1, 2, or 8), while the other four actions store strings (topic id, course code, goal id, or option letter). Change the hour targets to strings if the eval runner expects every target to be a string (`set_hours`, `Q09` to `Q14`, `Q17`).
2. The option-choice row sets the target to A without naming a specific offered topic in the setup. In the engine, choosing an option expects an open offer on the student's plan, so the runner will need to seed an open A/B offer or treat this row as an intent check (`Q18`, `choose_option`, `prototype/api/engine.py`).
3. The course-drop row removes Multimedia System, a CSE department elective with 20 software engineer skills. If the runner builds a live plan first, confirm that course appears in the generated plan, or swap the target to whichever elective the planner picks (`Q19`, `reject_course`, `CSX38`, `kg_programme_slots`).
4. The goal-switch row moves from software engineer to AI engineer at 8 hours a week and expects no concern. Confirm the runner treats a goal switch itself as fine here (showing the normal approval card) and reserves pushback for short hours and skipped prerequisites (`Q20`, `change_goal`, `GOAL_SDE`, `GOAL_AI`).

## What was not checked

We did not run the live planner, proposal preview, or LLM eval harness on these 20 rows. All database checks read from the local Postgres container without writing anything (`localhost:5433`, db `funda`).
