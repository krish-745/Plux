"""In-memory curriculum graph (NetworkX), built from the database and rebuilt after admin edits.

Node ids are typed: ``course:CS101``, ``skill:S-DP``, ``goal:G-SDE``, ``module:..``, ``resource:..``.
Edge ``kind`` values:
  requires     course -> course   official prerequisite (hard), attr ``prereq_kind``
  needs        skill  -> skill    learning order (soft guidance only)
  teaches      course|module|resource -> skill, attr ``confidence``
  wants        goal   -> skill    attr ``weight``
  part_of      skill  -> skill    child to parent
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

import networkx as nx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Course,
    CoursePrereq,
    CourseSkill,
    Goal,
    GoalSkill,
    Module,
    ModuleSkill,
    Resource,
    ResourceSkill,
    Skill,
    SkillPrereq,
    SkillState,
)

AUTO_TAG_MIN = 0.5  # auto tags below this confidence are suggestions only


def tag_counts(tag_source: str, confidence: float) -> bool:
    """Seed and manual tags count; auto tags count above AUTO_TAG_MIN; rejected never."""
    if tag_source == "rejected":
        return False
    return tag_source != "auto" or confidence >= AUTO_TAG_MIN


def nid(kind: str, key: str) -> str:
    return f"{kind}:{key}"


@dataclass
class GraphStore:
    g: nx.MultiDiGraph = field(default_factory=nx.MultiDiGraph)
    version: int = 0
    _closure: dict[str, frozenset[str]] = field(default_factory=dict)

    # --- build ---------------------------------------------------------------------------------

    @classmethod
    def from_session(cls, session: Session, version: int = 0) -> GraphStore:
        store = cls(version=version)
        g = store.g
        for s in session.scalars(select(Skill).order_by(Skill.id)):
            g.add_node(nid("skill", s.id), type="skill", name=s.name, level=s.level, source=s.source)
            if s.parent_id:
                g.add_edge(nid("skill", s.id), nid("skill", s.parent_id), kind="part_of")
        for c in session.scalars(select(Course).order_by(Course.code)):
            g.add_node(nid("course", c.code), type="course", title=c.title, source=c.source, credits=c.credits)
        for gl in session.scalars(select(Goal).order_by(Goal.id)):
            g.add_node(nid("goal", gl.id), type="goal", name=gl.name, aliases=gl.aliases)
        for m in session.scalars(select(Module).order_by(Module.id)):
            g.add_node(nid("module", m.id), type="module", title=m.title, course=m.course_code)
        for r in session.scalars(select(Resource).order_by(Resource.id)):
            g.add_node(nid("resource", r.id), type="resource", title=r.title, source=r.source)

        for p in session.scalars(select(CoursePrereq).order_by(CoursePrereq.course_code, CoursePrereq.prereq_code)):
            g.add_edge(nid("course", p.course_code), nid("course", p.prereq_code), kind="requires", prereq_kind=p.kind)
        for sp in session.scalars(select(SkillPrereq).order_by(SkillPrereq.skill_id, SkillPrereq.needs_skill_id)):
            g.add_edge(nid("skill", sp.skill_id), nid("skill", sp.needs_skill_id), kind="needs")
        for model, kind, key in (
            (CourseSkill, "course", "course_code"),
            (ModuleSkill, "module", "module_id"),
            (ResourceSkill, "resource", "resource_id"),
        ):
            for row in session.scalars(select(model).order_by(getattr(model, key), model.skill_id)):
                if not tag_counts(row.tag_source, row.confidence):
                    continue
                g.add_edge(nid(kind, getattr(row, key)), nid("skill", row.skill_id), kind="teaches",
                           confidence=row.confidence)
        for gs in session.scalars(select(GoalSkill).order_by(GoalSkill.goal_id, GoalSkill.skill_id)):
            g.add_edge(nid("goal", gs.goal_id), nid("skill", gs.skill_id), kind="wants", weight=gs.weight)
        store._precompute()
        return store

    def _precompute(self) -> None:
        prereq = nx.DiGraph()
        prereq.add_nodes_from(self.course_codes())
        for u, v, d in self.g.edges(data=True):
            if d["kind"] == "requires":
                prereq.add_edge(u.split(":", 1)[1], v.split(":", 1)[1])
        self._closure = {c: frozenset(nx.descendants(prereq, c)) for c in sorted(prereq.nodes)}

    # --- catalogue ---------------------------------------------------------------------------

    def _ids(self, kind: str) -> list[str]:
        return sorted(n.split(":", 1)[1] for n, d in self.g.nodes(data=True) if d["type"] == kind)

    def course_codes(self) -> list[str]:
        return self._ids("course")

    def skill_ids(self) -> list[str]:
        return self._ids("skill")

    def goal_ids(self) -> list[str]:
        return self._ids("goal")

    def node(self, kind: str, key: str) -> dict:
        return dict(self.g.nodes[nid(kind, key)])

    def _out(self, node: str, kind: str) -> list[tuple[str, dict]]:
        if node not in self.g:
            return []
        return sorted((v.split(":", 1)[1], d) for _, v, d in self.g.out_edges(node, data=True) if d["kind"] == kind)

    # --- helpers ---------------------------------------------------------------------------------

    def skills_for_course(self, code: str) -> set[str]:
        return {s for s, _ in self._out(nid("course", code), "teaches")}

    def skills_for_goal(self, goal_id: str) -> dict[str, int]:
        return {s: d["weight"] for s, d in self._out(nid("goal", goal_id), "wants")}

    def direct_prereqs(self, code: str) -> list[tuple[str, str]]:
        """(prereq_code, kind) for one course."""
        return [(p, d["prereq_kind"]) for p, d in self._out(nid("course", code), "requires")]

    def course_prereq_closure(self, code: str) -> frozenset[str]:
        return self._closure.get(code, frozenset())

    def courses_teaching(self, skill_id: str) -> list[str]:
        node = nid("skill", skill_id)
        if node not in self.g:
            return []
        return sorted(
            u.split(":", 1)[1] for u, _, d in self.g.in_edges(node, data=True)
            if d["kind"] == "teaches" and u.startswith("course:")
        )

    def skill_needs(self, skill_id: str) -> list[str]:
        return [s for s, _ in self._out(nid("skill", skill_id), "needs")]

    def gap(self, mastered: set[str], goal_id: str) -> set[str]:
        """Goal skills the student has not mastered (set difference)."""
        return set(self.skills_for_goal(goal_id)) - mastered


def mastered_skills(session: Session, student_id: str) -> set[str]:
    rows = session.scalars(
        select(SkillState.skill_id).where(SkillState.student_id == student_id, SkillState.status == "mastered")
    )
    return set(rows)


# --- process-wide instance, rebuilt on edit ----------------------------------------------------

_lock = threading.Lock()
_store: GraphStore | None = None
_version = 0


def get_graph(session: Session) -> GraphStore:
    global _store
    with _lock:
        if _store is None:
            _store = GraphStore.from_session(session, version=_version)
        return _store


def invalidate() -> None:
    """Call after any curriculum edit; the next get_graph() rebuilds."""
    global _store, _version
    with _lock:
        _store = None
        _version += 1
