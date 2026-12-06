"""Resource catalogue: which material covers each skill. Read-only over the kg_* tables (another stream owns them).

A "covers" row in kg_skill_material links a skill to an item. The item id is either a kg_notes id (an institute note,
shown with its page range) or a kg_resources id (an external resource, shown with its url). Items that match neither
table, or an external resource with no url, are left out.
"""

from __future__ import annotations

from .resources import Resource

_COVERS_SQL = """
SELECT m.skill, m.item, m.w,
       n.id, n.name, n.pages,
       r.id, r.name, r.role, r.url, r.licence, r.duration_s
FROM kg_skill_material m
LEFT JOIN kg_notes n ON n.id = m.item
LEFT JOIN kg_resources r ON r.id = m.item
WHERE m.type = 'covers' AND m.skill = ANY(%s)
ORDER BY m.skill, m.item
"""

_REQUIRES_SQL = """
SELECT DISTINCT dst FROM kg_edges
WHERE type = 'requires' AND src = %s
ORDER BY dst
"""


def _weight(w) -> float:
    return min(1.0, max(0.0, float(w or 0.0)))


def _section(pages) -> str | None:
    if not pages:
        return None
    lo, hi = min(pages), max(pages)
    return f"p. {lo}" if lo == hi else f"pp. {lo}-{hi}"


def _row_resource(row) -> Resource | None:
    skill, item, w, n_id, n_name, n_pages, r_id, r_name, r_role, r_url, r_licence, r_dur = row
    if n_id is not None:
        return Resource(resource_id=n_id, skill_id=skill, title=n_name or n_id, url=None, source="institute",
                        role="note", weight=_weight(w), minutes=None, section=_section(n_pages))
    if r_id is not None and r_url:
        return Resource(resource_id=r_id, skill_id=skill, title=r_name or r_id, url=r_url, source="external",
                        role=r_role, weight=_weight(w), minutes=(r_dur / 60 if r_dur is not None else None),
                        section=None, licence=r_licence)
    return None


class PgCatalogue:
    def __init__(self, conn):
        self.conn = conn

    def for_skills(self, skill_ids: list[str]) -> dict[str, list[Resource]]:
        out: dict[str, list[Resource]] = {s: [] for s in skill_ids}
        if not skill_ids:
            return out
        from psycopg.rows import tuple_row

        with self.conn.cursor(row_factory=tuple_row) as cur:
            cur.execute(_COVERS_SQL, (list(skill_ids),))
            for row in cur.fetchall():
                res = _row_resource(row)
                if res is not None:
                    out[res.skill_id].append(res)
        return out


class MemoryCatalogue:
    def __init__(self, resources: list[Resource]):
        self._by_skill: dict[str, list[Resource]] = {}
        for res in resources:
            self._by_skill.setdefault(res.skill_id, []).append(res)

    def for_skills(self, skill_ids: list[str]) -> dict[str, list[Resource]]:
        return {s: list(self._by_skill.get(s, [])) for s in skill_ids}


def prerequisites(conn, skill_id: str) -> list[str]:
    """Skills that skill_id requires (kg_edges type 'requires', src = skill_id, dst = prerequisite)."""
    from psycopg.rows import tuple_row

    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute(_REQUIRES_SQL, (skill_id,))
        return [r[0] for r in cur.fetchall()]
