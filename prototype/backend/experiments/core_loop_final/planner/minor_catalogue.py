"""Seed the standalone minor catalogue and map it to the goals currently in Postgres."""

import json
from pathlib import Path

from psycopg.types.json import Jsonb

HERE = Path(__file__).resolve().parent
CURRICULUM = json.loads((HERE / "minor_curriculum.json").read_text())
COURSES = json.loads((HERE / "minor_courses.json").read_text())
SYLLABI = json.loads((HERE / "minor_syllabi.json").read_text())
CURRICULUM_SHA256 = "94e5a26397e14897ae87898dbc49dbb7de67899aec0b7b4195cecb1a06378c4b"


def definitions(conn):
    """Read published requirements grouped for the recommender."""
    return conn.execute(
        """SELECT m.minor_id, m.title, m.credits, m.minimum_cpi, m.excluded_programmes,
                  m.requires_mba_dual_degree,
                  ARRAY(SELECT course_id FROM cl_p2_minor_requirement
                        WHERE minor_id = m.minor_id AND choice_group IS NULL ORDER BY course_id),
                  COALESCE((SELECT jsonb_agg(options ORDER BY choice_group) FROM (
                      SELECT choice_group, array_agg(course_id ORDER BY course_id) AS options
                      FROM cl_p2_minor_requirement WHERE minor_id = m.minor_id AND choice_group IS NOT NULL
                      GROUP BY choice_group
                  ) grouped), '[]')
           FROM cl_p2_minor m ORDER BY m.minor_id"""
    ).fetchall()


def seed(conn, *, refresh_weights=False):
    from experiments.core_loop_final.planner.store import KG

    current = conn.execute(
        "SELECT count(*) FROM cl_p2_minor_course WHERE curriculum_sha256 = %s AND course_id = ANY(%s)",
        (CURRICULUM_SHA256, sorted(COURSES)),
    ).fetchone()[0]
    if current != len(COURSES):
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO cl_p2_minor_course
                   (course_id, title, semester, credits, contact_hours, ltp, curriculum_page, curriculum_sha256)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (course_id) DO UPDATE
                   SET title = EXCLUDED.title, semester = EXCLUDED.semester, credits = EXCLUDED.credits,
                       contact_hours = EXCLUDED.contact_hours, ltp = EXCLUDED.ltp,
                       curriculum_page = EXCLUDED.curriculum_page, curriculum_sha256 = EXCLUDED.curriculum_sha256
                   WHERE cl_p2_minor_course.curriculum_sha256 IS DISTINCT FROM EXCLUDED.curriculum_sha256""",
                [(code, row["title"], row["semester"], row["credits"], row["contact_hours"], row["ltp"],
                  row["curriculum_page"], CURRICULUM_SHA256) for code, row in COURSES.items()],
            )
    if not conn.execute("SELECT EXISTS (SELECT 1 FROM cl_p2_minor)").fetchone()[0]:
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO cl_p2_minor VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING""",
                [(key, row["title"], row["offering_department"], row["credits"], row["minimum_cpi"],
                  row["excluded_programmes"], row.get("requires_mba_dual_degree", False), row["source_page"])
                 for key, row in CURRICULUM.items()],
            )
            requirements = [
                (key, course, group)
                for key, row in CURRICULUM.items()
                for group, courses in [(None, row["required_courses"]), *enumerate(row["choice_groups"], start=1)]
                for course in courses
            ]
            cur.executemany("INSERT INTO cl_p2_minor_requirement VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                            requirements)

    if not conn.execute("SELECT to_regclass('kg_goals')").fetchone()[0]:
        return
    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO cl_p2_minor_course_syllabus AS s
               (course_id, source_title, source_page, source_sha256, topics, skill_evidence, description, review_status)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (course_id) DO UPDATE SET
                   source_title = EXCLUDED.source_title, source_page = EXCLUDED.source_page,
                   source_sha256 = EXCLUDED.source_sha256, topics = EXCLUDED.topics,
                   skill_evidence = EXCLUDED.skill_evidence, description = EXCLUDED.description,
                   review_status = EXCLUDED.review_status
               WHERE (s.review_status = 'draft' OR EXCLUDED.review_status = 'verified')
                 AND (s.source_title, s.source_page, s.source_sha256, s.topics, s.skill_evidence,
                      s.description, s.review_status)
                     IS DISTINCT FROM (EXCLUDED.source_title, EXCLUDED.source_page,
                                       EXCLUDED.source_sha256, EXCLUDED.topics, EXCLUDED.skill_evidence,
                                       EXCLUDED.description, EXCLUDED.review_status)""",
            [(code, row["source"], row["page"], row["sha256"], row["topics"], Jsonb(row["skill_evidence"]),
              row.get("description"), row.get("review_status", "verified"))
             for code, row in SYLLABI.items()],
        )
        refresh_weights = refresh_weights or cur.rowcount > 0
    kg = KG(conn)
    pending = conn.execute(
        """SELECT c.course_id, g.id, s.skill_evidence FROM cl_p2_minor_course c CROSS JOIN kg_goals g
           LEFT JOIN cl_p2_minor_course_goal_weight m ON m.course_id = c.course_id AND m.goal_id = g.id
           LEFT JOIN cl_p2_minor_course_syllabus s ON s.course_id = c.course_id AND s.review_status = 'verified'
           WHERE m.course_id IS NULL OR (%s AND m.source <> 'curated')
              OR (m.source = 'unmapped' AND s.course_id IS NOT NULL)
           ORDER BY c.course_id, g.id""",
        (refresh_weights,),
    ).fetchall()
    if not pending:
        return
    inherited = {
        code for (code,) in conn.execute(
            "SELECT id FROM kg_courses WHERE id = ANY(%s)",
            ([code for code, row in COURSES.items() if row["existing_alias"]],),
        ).fetchall()
    }
    with conn.cursor() as cur:
        mappings = []
        for code, goal, evidence in pending:
            tags = set(kg.course_skills(code)) if code in inherited else set()
            if evidence is not None:
                tags.update(evidence)
            weights = {key: value for key, value in kg.goal_needs(goal).items() if key in tags}
            source = "existing_skill_tags" if tags else "unmapped"
            if evidence is not None:
                source = "syllabus_reviewed"
            mappings.append((code, goal, None if source == "unmapped" else float(sum(weights.values())),
                             Jsonb(weights), source))
        cur.executemany(
            """INSERT INTO cl_p2_minor_course_goal_weight VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (course_id, goal_id) DO UPDATE
               SET weight = EXCLUDED.weight, skill_weights = EXCLUDED.skill_weights, source = EXCLUDED.source
               WHERE cl_p2_minor_course_goal_weight.source <> 'curated'""",
            mappings,
        )
