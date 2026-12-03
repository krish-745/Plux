"""Rebuild seed_data/course_facts.json with python -m kg.build_course_facts."""

import json
from collections import defaultdict

from kg.course_facts import FACTS_PATH, NOT_PUBLISHED, ROOT, SEED, read_json


def render_course_facts() -> str:
    courses = {}
    declared = {}
    sources = defaultdict(set)
    owners = {}
    part_of = []
    requires = []
    for catalogue_path in sorted(SEED.glob("*/kg_courses.json")):
        graph_dir = catalogue_path.parent
        raw_dir = ROOT / "kg" / graph_dir.name
        internal = {row["id"]: row for row in read_json(catalogue_path) if row["course_type"] != "External"}
        courses.update(internal)
        for path in sorted(raw_dir.glob("*/courses/*.json")):
            if path.stem in internal:
                declared[path.stem] = read_json(path)
        registry = raw_dir / "sources.json"
        if registry.is_file():
            for row in read_json(registry):
                if row["course_id"] in internal:
                    sources[row["course_id"]].add(row["id"])
        owners.update({row["id"]: row["course_id"] for row in read_json(graph_dir / "kg_skills.json")})
        for edge in read_json(graph_dir / "kg_edges.json"):
            if edge["type"] == "part_of":
                part_of.append((edge["src"], edge["dst"]))
            elif edge["type"] == "requires":
                requires.append((edge["src"], edge["dst"]))

    topic_skills = defaultdict(set)
    course_topics = defaultdict(set)
    for child, parent in part_of:
        if child in owners:
            topic_skills[parent].add(child)
        elif parent in courses:
            course_topics[parent].add(child)

    # Mirror the edge roll-up in realdata.py:289-316, with one edge sufficient as evidence.
    required_courses = defaultdict(set)
    for skill, target in requires:
        if skill in owners:
            leaves = (target,) if target in owners else topic_skills[target]
            required_courses[skill].update(owners[leaf] for leaf in leaves if leaf != skill)

    semesters = {
        cid: row["semester"]
        for cid, row in courses.items()
        if type(row.get("semester")) is int and row["semester"] > 0
    }
    lines = []
    for cid, course in sorted(courses.items(), key=lambda item: item[1]["course_code"]):
        row = {"course_code": course["course_code"]}
        basis = {}
        semester = semesters.get(cid)
        row["semester"] = semester if semester is not None else NOT_PUBLISHED
        row["semester_offered"] = NOT_PUBLISHED
        prerequisites = []
        if semester is not None:
            basis["semester"] = "stated in packaged curriculum"
            row["semester_offered"] = "Odd" if semester % 2 else "Even"
            basis["semester_offered"] = "derived from curriculum semester"
            prerequisites = sorted({
                courses[prerequisite]["course_code"]
                for topic in course_topics[cid]
                for skill in topic_skills[topic]
                for prerequisite in required_courses[skill]
                if prerequisite in semesters and semesters[prerequisite] < semester
            })
        for field in ("delivery_mode", "effective_date"):
            value = declared.get(cid, {}).get(field)
            row[field] = value if isinstance(value, str) and value.strip() else NOT_PUBLISHED
            if row[field] != NOT_PUBLISHED:
                basis[field] = "stated in course JSON"
        row["prerequisites"] = prerequisites or NOT_PUBLISHED
        if prerequisites:
            basis["prerequisites"] = "derived from skill prerequisites"
        row["registry_source_ids"] = sorted(sources[cid])
        row["basis"] = basis
        lines.append(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
    return "[\n" + ",\n".join(lines) + "\n]\n"


if __name__ == "__main__":
    FACTS_PATH.write_bytes(render_course_facts().encode("utf-8"))
