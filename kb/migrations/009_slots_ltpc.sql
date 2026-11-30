-- What the planner reads from Postgres instead of kg/ JSON (tech-1, 2026-11-16). Re-runnable, like every migration.
-- ltpc: the course's L-T-P-C string ("3-0-3-4.5"), so weekly hours are L+T+P; null for external courses.
-- summer: the course runs in the summer break (an internship), so it adds no weekly hours to its semester.
-- kg_skills.course_id: the course (or external area) whose file defines the skill; other courses reach it by part_of.
-- kg_skills.source: syllabus (named in the syllabus) or inferred (added while building the tree).
-- kg_programme_slots: a programme's elective slots (DE-I, HSS-I, IDE-I, ...) and the courses allowed in each, from
-- program.json `electives`. A student takes one course per slot. graph: which graph's load wrote the row, so a reset or
-- seed export touches only its own (cs's slots also list kg/common courses).

ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS ltpc text;
ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS summer boolean NOT NULL DEFAULT false;
ALTER TABLE kg_skills ADD COLUMN IF NOT EXISTS course_id text REFERENCES kg_nodes(id) ON DELETE SET NULL;
ALTER TABLE kg_skills ADD COLUMN IF NOT EXISTS source text CHECK (source IN ('syllabus', 'inferred'));

CREATE TABLE IF NOT EXISTS kg_programme_slots (
    programme  text NOT NULL,   -- cse, aids, me
    slot       text NOT NULL,
    course_id  text NOT NULL REFERENCES kg_courses(id) ON DELETE CASCADE,
    graph      text NOT NULL,
    PRIMARY KEY (programme, slot, course_id)
);
CREATE INDEX IF NOT EXISTS kg_programme_slots_course_idx ON kg_programme_slots (course_id);
