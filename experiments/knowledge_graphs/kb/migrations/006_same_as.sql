-- Duplicate skills (kg/cs/skill_same.json, kg/SCHEMA.md). Re-runnable, like every migration.
-- A same_as edge goes from a duplicate skill to its canonical skill. Groups are flat: a canonical skill has no same_as.

ALTER TABLE kg_edges DROP CONSTRAINT IF EXISTS kg_edges_type_check;
ALTER TABLE kg_edges ADD CONSTRAINT kg_edges_type_check
    CHECK (type IN ('part_of', 'requires', 'tests', 'covers', 'derived_from', 'needs', 'same_as'));

-- every skill with its canonical skill (itself when it has no duplicate group)
CREATE OR REPLACE VIEW kg_skill_canonical AS
SELECT s.id AS skill, COALESCE(e.dst, s.id) AS canonical
FROM kg_skills s LEFT JOIN kg_edges e ON e.src = s.id AND e.type = 'same_as';

-- material (notes, questions, resources) for a skill, counting everything taught under any skill in its group
CREATE OR REPLACE VIEW kg_skill_material AS
SELECT a.skill, e.src AS item, e.type, e.w
FROM kg_skill_canonical a
JOIN kg_skill_canonical b ON b.canonical = a.canonical
JOIN kg_edges e ON e.dst = b.skill AND e.type IN ('covers', 'tests');
