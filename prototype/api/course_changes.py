"""Course-data change pipeline (prototype, wbs/6.5). How a new course, new course material or a change to course data
gets into the running system, takes effect at once, and survives a graph reload.

Design: docs/architecture/course-data-pipeline/README.md. In short:

    change set (JSON ops) ──► check ──► preview (dry run in a transaction, rolled back) ──► apply (commit + log)
                                                                                              │
             replay after a graph reload ◄── p1_course_changes (the log) ◄────────────────────┤
                                                                                              ▼
                        follow-ups: caches, notes index, re-embed job (kg_reembed), planner reload + re-plan

- A change set is for one graph and holds ops in order: add_course, add_topic, add_skill, rename, set_course,
  add_requires, remove_requires, add_ref, add_material. A `{"ref": id}` reuses an existing skill under a topic, or an
  existing topic under a course (kg/SCHEMA.md). A new topic sent without skills is mapped to existing skills first
  (course_map.py); what fits nothing is reported as unmapped. Every op is checked by code against the database as the earlier ops of
  the same set left it. One bad op refuses the whole set; nothing is written.
- Preview runs the very same code inside a transaction and rolls it back, so what it reports is what apply would do:
  rows added or changed, search rows whose text changed (their vectors go stale), students who would be re-planned,
  how material was cut and tagged, and warnings (a new skill with no questions can never be proven).
- Apply commits, writes one p1_course_changes row with the ops and an undo list, then runs the follow-ups.
  p1_course_changes is not in db.P1_TABLES: a lab reset (student data) keeps the catalogue's change log.
- `kg/build.py --load --reset` empties the kg_* tables and throws away runtime changes. `replay()` applies every applied
  change set again, in order, skipping the ones already present. `export()` writes the log as change-set files that the
  graph owner folds into kg/<folder>/courses/*.json (the JSON stays the reviewed source of truth).
- Writes set funda.api_edit, like admin_edit, so the Adminer triggers don't queue our own changes.

Prototype limits (named, not hidden): no deletes of courses, topics or skills (revert undoes a whole set instead);
material is text or Markdown (the OCR stage is an interface for later); one admin at a time (a module lock).
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from pathlib import Path
from typing import Annotated, Any, Literal, Union

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from prototype.api import course_map, db, jobs

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_course_changes (
  id          bigserial PRIMARY KEY,
  graph       text NOT NULL,
  title       text NOT NULL,
  author      text,
  ops         jsonb NOT NULL,            -- the change set as sent: the replay and export source
  undo        jsonb NOT NULL DEFAULT '[]',
  created_ids text[] NOT NULL DEFAULT '{}',
  summary     jsonb NOT NULL DEFAULT '{}',
  status      text NOT NULL DEFAULT 'applied',   -- applied | reverted
  applied_at  timestamptz NOT NULL DEFAULT now(),
  reverted_at timestamptz
);
"""

router = APIRouter(prefix="/course-changes", tags=["course changes"])  # mounted under /api/admin by admin.router
_lock = threading.RLock()

GRAPHS = ("cs", "me", "common")  # the institute graphs; founder, design and econ are goal graphs, edited offline
COURSE_ID = re.compile(r"^[A-Z]{2}X\d{2}$")  # an alias (kg/SCHEMA.md): two letters, X, two digits
NODE_ID = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
REAL_CODE = re.compile(r"\b[A-Z]{2,3}\d{3,4}\b")  # build.py refuses a real course code anywhere in kg/
CHUNK_WORDS = 600
MAX_TEXT = 200_000

# the rules clean.py applies to the institute corpus that matter for admin text (emails, roll numbers)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
ROLL = re.compile(r"\b(?:1[5-9]|2\d)\d{2}\s?[A-Z]{2}\d{2,3}\b")


# ---------------------------------------------------------------- the ops

class _Op(BaseModel):
    model_config = {"extra": "forbid"}


class SkillIn(_Op):
    id: str
    name: str
    aliases: list[str] = []
    requires: list[str] = []


class Ref(_Op):
    ref: str  # an existing node: a skill under a topic, or a topic under a course


class TopicIn(_Op):
    id: str
    name: str
    skills: list[SkillIn | Ref] = []


class AddCourse(_Op):
    op: Literal["add_course"]
    id: str
    name: str
    semester: int
    credits: float
    course_type: Literal["Core", "DE", "IDE"] = "Core"
    programmes: list[str] = []
    ltpc: str | None = None  # required (add_course checks it): the planner computes hours from it
    topics: list[TopicIn | Ref] = []


class AddTopic(_Op):
    op: Literal["add_topic"]
    course_id: str
    id: str
    name: str
    skills: list[SkillIn | Ref] = []


class AddRef(_Op):
    op: Literal["add_ref"]
    parent_id: str  # a topic (ref is a skill) or a course (ref is a topic)
    ref: str


class AddSkill(_Op):
    op: Literal["add_skill"]
    topic_id: str
    id: str
    name: str
    aliases: list[str] = []
    requires: list[str] = []


class Rename(_Op):
    op: Literal["rename"]
    id: str
    name: str


class SetCourse(_Op):
    op: Literal["set_course"]
    id: str
    credits: float | None = None
    semester: int | None = None
    course_type: Literal["Core", "DE", "IDE"] | None = None
    programmes: list[str] | None = None


class Requires(_Op):
    op: Literal["add_requires", "remove_requires"]
    skill: str
    requires: str


class AddMaterial(_Op):
    op: Literal["add_material"]
    course_id: str
    title: str
    text: str


Op = Annotated[Union[AddCourse, AddTopic, AddSkill, Rename, SetCourse, Requires, AddRef, AddMaterial], Field(discriminator="op")]


class ChangeSet(BaseModel):
    graph: str
    title: str
    author: str | None = None
    ops: list[Op]


class Refused(Exception):
    """A change set that fails a check. `errors` is [{op, message}]; nothing was written."""

    def __init__(self, errors: list[dict]):
        super().__init__("; ".join(e["message"] for e in errors))
        self.errors = errors


# ---------------------------------------------------------------- one run of a change set, inside a transaction

class _Run:
    """Applies ops on one open transaction. Collects what it created, an undo list, warnings and touched courses."""

    def __init__(self, conn, cs: ChangeSet, unmapped: dict[str, str] | None = None):
        self.unmapped = unmapped or {}  # topic id -> why course_map linked nothing
        self.c = conn
        self.cs = cs
        self.graph = cs.graph
        self.errors: list[dict] = []
        self.warnings: list[str] = []
        self.created: list[str] = []
        self.undo: list[list] = []
        self.courses: set[str] = set()      # existing courses whose planner data changed
        self.new_courses: list[str] = []
        self.planner = False                # does the planner's graph need a reload?
        self.material: list[dict] = []
        self.requires_src: set[str] = set()
        self.i = 0

    # ---- helpers

    def err(self, msg: str) -> None:
        self.errors.append({"op": self.i, "message": msg})

    def one(self, sql: str, args: tuple = ()) -> dict | None:
        return self.c.execute(sql, args).fetchone()

    def all(self, sql: str, args: tuple = ()) -> list[dict]:
        return self.c.execute(sql, args).fetchall()

    def node(self, nid: str) -> dict | None:
        return self.one("SELECT id, kind, graph FROM kg_nodes WHERE id = %s", (nid,))

    def visible(self, graph: str) -> bool:
        return graph == self.graph or (graph == "common" and self.graph != "common")

    def programmes(self) -> set[str]:
        """The programmes this graph's courses are taught in (common: every programme), read from kg_courses."""
        rows = self.all("""SELECT DISTINCT unnest(c.programmes) AS p FROM kg_courses c JOIN kg_nodes n ON n.id = c.id
                           WHERE %s = 'common' OR n.graph = %s""", (self.graph, self.graph))
        return {r["p"] for r in rows}

    def check_name(self, name: str, what: str) -> str | None:
        name = (name or "").strip()
        if not name:
            self.err(f"{what} needs a name.")
            return None
        if len(name) > 160:
            self.err(f"{what} name is at most 160 characters.")
            return None
        if REAL_CODE.search(name):
            self.err(f"{what} name {name!r} holds a real-looking course code; use the alias (kg/SCHEMA.md).")
            return None
        return name

    def new_id(self, nid: str, pattern: re.Pattern, what: str) -> bool:
        if not pattern.match(nid or ""):
            hint = "two capitals, X, two digits (e.g. CSX42)" if pattern is COURSE_ID else "lowercase snake_case"
            self.err(f"{what} id {nid!r} must be {hint}.")
            return False
        if self.node(nid):
            self.err(f"{what} id {nid!r} is already in the graph; ids are never reused.")
            return False
        return True

    def add_node(self, nid: str, kind: str) -> None:
        self.c.execute("INSERT INTO kg_nodes (id, kind, graph, origin) VALUES (%s, %s, %s, %s)",
                       (nid, kind, self.graph, None if kind == "skill" else "internal"))
        self.created.append(nid)
        self.undo.append(["delete_node", nid])

    def add_edge(self, src: str, dst: str, typ: str, w: float | None = None) -> None:
        self.c.execute("INSERT INTO kg_edges (src, dst, type, w) VALUES (%s, %s, %s, %s)", (src, dst, typ, w))
        self.undo.append(["delete_edge", src, dst, typ])

    def course_of(self, nid: str) -> dict | None:
        """The course a skill or topic belongs to (the one that defines it, else the first part_of course)."""
        r = self.one("SELECT course_id FROM kg_skills WHERE id = %s", (nid,))
        cid = r["course_id"] if r else None
        if not cid:
            r = self.one("""WITH RECURSIVE up(id) AS (SELECT %s::text UNION SELECT e.dst FROM kg_edges e JOIN up ON e.src = up.id
                              AND e.type = 'part_of') SELECT c.id FROM up JOIN kg_courses c ON c.id = up.id ORDER BY c.id LIMIT 1""",
                         (nid,))
            cid = r["id"] if r else None
        return self.one("SELECT id, semester, course_type FROM kg_courses WHERE id = %s", (cid,)) if cid else None

    def reweigh(self, topic: str) -> None:
        """Skill -> topic part_of weights sum to 1 (kg/SCHEMA.md). A new skill gets 1/n; the others shrink in proportion."""
        rows = self.all("""SELECT e.src, e.w FROM kg_edges e JOIN kg_nodes n ON n.id = e.src AND n.kind = 'skill'
                           WHERE e.dst = %s AND e.type = 'part_of'""", (topic,))
        if not rows:
            return
        self.undo.append(["restore_weights", topic, {r["src"]: (float(r["w"]) if r["w"] is not None else None) for r in rows}])
        n = len(rows)
        known = [r for r in rows if r["w"] is not None]
        if len(known) == n - 1 and known:  # one new skill on a weighted topic
            total = sum(float(r["w"]) for r in known) or 1.0
            for r in known:
                self.c.execute("UPDATE kg_edges SET w = %s WHERE src = %s AND dst = %s AND type = 'part_of'",
                               (float(r["w"]) / total * (n - 1) / n, r["src"], topic))
            new = [r for r in rows if r["w"] is None]
            self.c.execute("UPDATE kg_edges SET w = %s WHERE src = %s AND dst = %s AND type = 'part_of'",
                           (1.0 / n, new[0]["src"], topic))
        else:  # a new topic, or weights missing: equal split
            self.c.execute("UPDATE kg_edges SET w = %s WHERE dst = %s AND type = 'part_of' AND src = ANY(%s)",
                           (1.0 / n, topic, [r["src"] for r in rows]))

    # ---- ops

    def add_course(self, op: AddCourse) -> None:
        if not self.new_id(op.id, COURSE_ID, "Course"):
            return
        name = self.check_name(op.name, "Course")
        if name is None:
            return
        if not 1 <= op.semester <= 8:
            return self.err("Semester must be 1 to 8.")
        if not 0 < op.credits <= 12:
            return self.err("Credits must be above 0 and at most 12.")
        allowed = self.programmes()
        progs = op.programmes or sorted(allowed)
        bad = [p for p in progs if p not in allowed]
        if bad:
            return self.err(f"Programmes {bad} are not in the {self.graph} graph (allowed: {sorted(allowed)}).")
        if not op.ltpc:
            return self.err("A course needs its L-T-P-C (like 3-0-2-4): the planner computes hours from it.")
        parts = op.ltpc.split("-")
        try:
            hours = [float(x) for x in parts]
        except ValueError:
            hours = []
        if len(hours) != 4:
            return self.err("L-T-P-C looks like 3-0-2-4.")
        has_lab = hours[2] > 0
        self.add_node(op.id, "course")
        self.c.execute("""INSERT INTO kg_courses (id, name, course_code, programmes, semester, course_type, credits, has_lab, ltpc)
                          VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                       (op.id, name, op.id, progs, op.semester, op.course_type, op.credits, has_lab, op.ltpc))
        self.new_courses.append(op.id)
        self.planner = True
        if not op.topics:
            self.warnings.append(f"{op.id} has no topics yet: the planner can place it, but there is nothing to learn in it.")
        if op.course_type != "Core":
            self.warnings.append(f"{op.id} is {op.course_type}: add it to an elective slot (kg_programme_slots) or the "
                                 "planner never picks it for a slot.")
        for t in op.topics:
            if isinstance(t, Ref):
                self._ref(op.id, "course", t.ref)
            else:
                self._topic(op.id, t.id, t.name, t.skills)

    def add_topic(self, op: AddTopic) -> None:
        c = self.one("SELECT c.id FROM kg_courses c JOIN kg_nodes n ON n.id = c.id WHERE c.id = %s", (op.course_id,))
        if not c:
            return self.err(f"No course {op.course_id!r}.")
        if self.node(op.course_id)["graph"] != self.graph:
            return self.err(f"Course {op.course_id} is in another graph; send this change set for that graph.")
        self._topic(op.course_id, op.id, op.name, op.skills)
        self.courses.add(op.course_id)

    def _topic(self, course: str, tid: str, name: str, skills: list[SkillIn | Ref]) -> None:
        if not self.new_id(tid, NODE_ID, "Topic"):
            return
        name = self.check_name(name, "Topic")
        if name is None:
            return
        self.add_node(tid, "topic")
        self.c.execute("INSERT INTO kg_topics (id, name, kind) VALUES (%s, %s, 'topic')", (tid, name))
        self.add_edge(tid, course, "part_of")
        self.planner = True
        if not skills:
            why = self.unmapped.get(tid)
            self.warnings.append(f"Topic {tid} has no skills: " + (
                f"unmapped, it fits no existing skill ({why}). Add one with add_skill to extend the taxonomy."
                if why is not None else "a student sees an empty module."))
        for s in skills:
            if isinstance(s, Ref):
                self._ref(tid, "topic", s.ref)
            else:
                self._skill(tid, course, s.id, s.name, s.aliases, s.requires)
        self.reweigh(tid)

    def add_ref(self, op: AddRef) -> None:
        parent = self.node(op.parent_id)
        if not parent or parent["kind"] not in ("course", "topic"):
            return self.err(f"No course or topic {op.parent_id!r}.")
        if parent["graph"] != self.graph:
            return self.err(f"{op.parent_id} is in the {parent['graph']} graph; send this change set for that graph.")
        course = ({"id": op.parent_id} if parent["kind"] == "course" else self.course_of(op.parent_id))
        self._ref(op.parent_id, parent["kind"], op.ref)
        if parent["kind"] == "topic":
            self.reweigh(op.parent_id)
        if course:
            self.courses.add(course["id"])

    def _ref(self, parent: str, parent_kind: str, ref: str) -> None:
        """Reuse an existing node: a skill under a topic, or a topic under a course. Never a topic under a topic."""
        want = "skill" if parent_kind == "topic" else "topic"
        n = self.node(ref)
        if not n or n["kind"] != want:
            return self.err(f"{parent} can't reuse {ref!r}: no {want} has that id.")
        if not self.visible(n["graph"]):
            return self.err(f"{ref} is in the {n['graph']} graph, which {self.graph} can't reach.")
        if self.one("SELECT 1 FROM kg_edges WHERE src = %s AND dst = %s AND type = 'part_of'", (ref, parent)):
            return self.err(f"{ref} is already under {parent}.")
        self.add_edge(ref, parent, "part_of")
        self.planner = True

    def add_skill(self, op: AddSkill) -> None:
        t = self.node(op.topic_id)
        if not t or t["kind"] != "topic":
            return self.err(f"No topic {op.topic_id!r}.")
        if t["graph"] != self.graph:
            return self.err(f"Topic {op.topic_id} is in the {t['graph']} graph; send this change set for that graph.")
        course = self.course_of(op.topic_id)
        if not course:
            return self.err(f"Topic {op.topic_id} sits under no course.")
        self._skill(op.topic_id, course["id"], op.id, op.name, op.aliases, op.requires)
        self.reweigh(op.topic_id)
        self.courses.add(course["id"])

    def _skill(self, topic: str, course: str, sid: str, name: str, aliases: list[str], requires: list[str]) -> None:
        if not self.new_id(sid, NODE_ID, "Skill"):
            return
        name = self.check_name(name, "Skill")
        if name is None:
            return
        aliases = [a.strip() for a in aliases if a.strip()]
        self.add_node(sid, "skill")
        self.c.execute("INSERT INTO kg_skills (id, name, aliases, kind, course_id, source) VALUES (%s, %s, %s, 'skill', %s, 'inferred')",
                       (sid, name, aliases, course))
        self.add_edge(sid, topic, "part_of")
        self.planner = True
        self.warnings.append(f"Skill {sid} has no questions: it can be taught but never proven until questions test it.")
        for r in requires:
            self._requires(sid, r)

    def rename(self, op: Rename) -> None:
        n = self.node(op.id)
        if not n:
            return self.err(f"No item {op.id!r}.")
        table = {"course": "kg_courses", "topic": "kg_topics", "skill": "kg_skills"}.get(n["kind"])
        if not table:
            return self.err(f"{op.id} is a {n['kind']}; only courses, topics and skills are renamed here.")
        if n["graph"] != self.graph:
            return self.err(f"{op.id} is in the {n['graph']} graph; send this change set for that graph.")
        name = self.check_name(op.name, n["kind"].capitalize())
        if name is None:
            return
        before = self.one(f"SELECT name FROM {table} WHERE id = %s", (op.id,))["name"]
        if before == name:
            return self.err(f"{op.id} is already called {name!r}.")
        self.c.execute(f"UPDATE {table} SET name = %s WHERE id = %s", (name, op.id))
        self.undo.append(["restore", table, op.id, {"name": before}])
        self.planner = True
        c = op.id if n["kind"] == "course" else (self.course_of(op.id) or {}).get("id")
        if c:
            self.courses.add(c)

    def set_course(self, op: SetCourse) -> None:
        row = self.one("SELECT id, credits, semester, course_type, programmes FROM kg_courses WHERE id = %s", (op.id,))
        if not row:
            return self.err(f"No course {op.id!r}.")
        if self.node(op.id)["graph"] != self.graph:
            return self.err(f"Course {op.id} is in another graph; send this change set for that graph.")
        new: dict[str, Any] = {}
        if op.credits is not None:
            if not 0 < op.credits <= 12:
                return self.err("Credits must be above 0 and at most 12.")
            new["credits"] = op.credits
        if op.semester is not None:
            if not 1 <= op.semester <= 8:
                return self.err("Semester must be 1 to 8.")
            new["semester"] = op.semester
        if op.course_type is not None:
            new["course_type"] = op.course_type
        if op.programmes is not None:
            bad = [p for p in op.programmes if p not in self.programmes()]
            if bad:
                return self.err(f"Programmes {bad} are not in the {self.graph} graph.")
            new["programmes"] = op.programmes
        if not new:
            return self.err("Nothing to change: send credits, semester, course_type or programmes.")
        before = {k: (float(row[k]) if k == "credits" else row[k]) for k in new}
        if before == new:
            return self.err(f"{op.id} already has those values.")
        sets = ", ".join(f"{k} = %s" for k in new)
        self.c.execute(f"UPDATE kg_courses SET {sets} WHERE id = %s", (*new.values(), op.id))
        self.undo.append(["restore", "kg_courses", op.id, before])
        self.courses.add(op.id)
        self.planner = True
        if "semester" in new:  # prerequisites must be taught in the same or an earlier semester: re-check this course
            for r in self.all("""SELECT e.src FROM kg_edges e JOIN kg_skills s ON s.id = e.src
                                 WHERE e.type = 'requires' AND s.course_id = %s""", (op.id,)):
                self.requires_src.add(r["src"])
            for r in self.all("""SELECT e.src FROM kg_edges e JOIN kg_skills s ON s.id = e.dst
                                 WHERE e.type = 'requires' AND s.course_id = %s""", (op.id,)):
                self.requires_src.add(r["src"])

    def requires(self, op: Requires) -> None:
        s = self.node(op.skill)
        if not s or s["kind"] != "skill":
            return self.err(f"No skill {op.skill!r}.")
        if s["graph"] != self.graph:
            return self.err(f"Skill {op.skill} is in the {s['graph']} graph; send this change set for that graph.")
        if op.op == "remove_requires":
            e = self.one("SELECT w FROM kg_edges WHERE src = %s AND dst = %s AND type = 'requires'", (op.skill, op.requires))
            if not e:
                return self.err(f"{op.skill} does not require {op.requires}.")
            self.c.execute("DELETE FROM kg_edges WHERE src = %s AND dst = %s AND type = 'requires'", (op.skill, op.requires))
            self.undo.append(["add_edge", op.skill, op.requires, "requires", e["w"]])
            self.planner = True
            c = self.course_of(op.skill)
            if c:
                self.courses.add(c["id"])
            return
        self._requires(op.skill, op.requires)
        c = self.course_of(op.skill)
        if c:
            self.courses.add(c["id"])

    def _requires(self, skill: str, target: str) -> None:
        t = self.node(target)
        if not t or t["kind"] not in ("skill", "topic"):
            return self.err(f"{skill} can't require {target!r}: no skill or topic has that id.")
        if not self.visible(t["graph"]):
            return self.err(f"{target} is in the {t['graph']} graph, which {self.graph} can't reach.")
        if skill == target:
            return self.err(f"{skill} can't require itself.")
        if self.one("SELECT 1 FROM kg_edges WHERE src = %s AND dst = %s AND type = 'requires'", (skill, target)):
            return self.err(f"{skill} already requires {target}.")
        self.add_edge(skill, target, "requires")
        self.requires_src.add(skill)
        self.planner = True

    def add_material(self, op: AddMaterial) -> None:
        c = self.one("SELECT id, course_code FROM kg_courses WHERE id = %s", (op.course_id,))
        if not c:
            return self.err(f"No course {op.course_id!r}.")
        if self.node(op.course_id)["graph"] != self.graph:
            return self.err(f"Course {op.course_id} is in another graph; send this change set for that graph.")
        title = self.check_name(op.title, "Material")
        if title is None:
            return
        if not op.text.strip():
            return self.err("Material needs text.")
        if len(op.text) > MAX_TEXT:
            return self.err(f"Material is at most {MAX_TEXT:,} characters; split it.")
        text = clean(op.text)
        sha = hashlib.sha256(text.encode()).hexdigest()
        old = self.one("""SELECT d.id, d.bucket, EXISTS (SELECT 1 FROM kg_notes k WHERE k.document_id = d.id) AS used
                          FROM documents d WHERE d.sha256 = %s""", (sha,))
        if old and (old["used"] or old["bucket"] != "admin_change"):
            return self.err(f"This material is already in the graph (same text): {title!r}.")
        if old:  # a graph reload (build.py --reset) emptied kg_* but kept documents: replay reuses the row
            doc = old["id"]
        else:
            doc = self.one("""INSERT INTO documents (sha256, title, doc_type, bucket, course_code, page_count)
                              VALUES (%s, %s, 'admin_material', 'admin_change', %s, NULL) RETURNING id""",
                           (sha, title, c["course_code"]))["id"]
        self.undo.append(["delete_document", str(doc)])
        skills = course_skills(self.c, op.course_id)
        for k, chunk in enumerate(split_chunks(text), 1):
            nid = f"n_{op.course_id}_{sha[:6]}_{hashlib.sha256(chunk.encode()).hexdigest()[:8]}"
            name = title if k == 1 else f"{title} ({k})"
            self.add_node(nid, "note")
            self.c.execute("INSERT INTO kg_notes (id, name, document_id, pages, note_text) VALUES (%s, %s, %s, '{}', %s)",
                           (nid, name, doc, chunk))
            tags = tag_chunk(self.c, chunk, skills)
            for t in tags:
                self.add_edge(nid, t["skill"], "covers", t["w"])
            self.material.append({"note_id": nid, "title": name, "words": len(chunk.split()),
                                  "skills": [{"id": t["skill"], "name": t["name"], "w": round(t["w"], 3)} for t in tags]})
            if not tags:
                self.warnings.append(f"{nid} matched no skill of {op.course_id}: it is searchable by its words, but no "
                                     "skill links to it (add a skill or an alias that names it).")

    # ---- the whole set

    def run(self) -> None:
        if self.graph not in GRAPHS:
            self.errors.append({"op": None, "message": f"Graph must be one of {', '.join(GRAPHS)} (goal graphs are edited offline)."})
            return
        if not self.cs.ops:
            self.errors.append({"op": None, "message": "The change set has no ops."})
            return
        self.c.execute("SELECT set_config('funda.api_edit', 'on', true)")  # admin_edit's triggers skip our own writes
        handlers = {"add_course": self.add_course, "add_topic": self.add_topic, "add_skill": self.add_skill,
                    "rename": self.rename, "set_course": self.set_course, "add_requires": self.requires,
                    "remove_requires": self.requires, "add_ref": self.add_ref, "add_material": self.add_material}
        for self.i, op in enumerate(self.cs.ops):
            n = len(self.errors)
            self.c.execute("SAVEPOINT op")
            try:
                handlers[op.op](op)
            except Exception as e:  # noqa: BLE001  a database rule we didn't pre-check: report it as this op's error
                self.c.execute("ROLLBACK TO SAVEPOINT op")
                self.err(f"The database refused it: {str(e).splitlines()[0]}")
            if len(self.errors) > n:
                return  # later ops may build on this one; stop at the first refusal
        self.i = None
        self.check_requires()

    def check_requires(self) -> None:
        """Every prerequisite touched here: taught in the same or an earlier semester, and no cycle."""
        for src in sorted(self.requires_src):
            sc = self.course_of(src)
            for r in self.all("SELECT dst FROM kg_edges WHERE src = %s AND type = 'requires'", (src,)):
                tc = self.course_of(r["dst"])
                if sc and tc and tc["semester"] > sc["semester"] and tc["semester"] < 99:
                    self.err(f"{src} (semester {sc['semester']}) can't require {r['dst']}, taught in semester "
                             f"{tc['semester']}: a prerequisite is taught in the same or an earlier semester.")
            loop = self.one(
                """WITH RECURSIVE step(a, b) AS (
                     SELECT src, dst FROM kg_edges WHERE type = 'requires'
                     UNION ALL  -- a required topic means all of its skills
                     SELECT e.dst, e.src FROM kg_edges e JOIN kg_nodes s ON s.id = e.src AND s.kind = 'skill'
                       JOIN kg_nodes t ON t.id = e.dst AND t.kind = 'topic' WHERE e.type = 'part_of'),
                   walk(id) AS (SELECT b FROM step WHERE a = %s UNION SELECT s.b FROM step s JOIN walk w ON s.a = w.id)
                   SELECT 1 AS hit FROM walk WHERE id = %s LIMIT 1""", (src, src))
            if loop:
                self.err(f"Requiring this makes a loop: {src} would end up needing itself.")


# ---------------------------------------------------------------- material: clean, chunk, tag

def clean(text: str) -> str:
    """Emails and roll numbers out (clean.py's rules for these two). Names are not reliably caught: admins don't paste them."""
    return ROLL.sub("[roll]", EMAIL.sub("[email]", text)).strip()


def split_chunks(text: str, limit: int = CHUNK_WORDS) -> list[str]:
    """Cut at Markdown headings, then pack paragraphs up to `limit` words; one long paragraph is cut by words."""
    sections, cur = [], []
    for line in text.splitlines():
        if re.match(r"^#{1,4}\s", line) and cur:
            sections.append("\n".join(cur).strip())
            cur = []
        cur.append(line)
    if cur:
        sections.append("\n".join(cur).strip())
    out = []
    for sec in filter(None, sections):
        buf: list[str] = []
        for para in re.split(r"\n\s*\n", sec):
            words = para.split()
            while len(words) > limit:  # a single very long paragraph
                if buf:
                    out.append("\n\n".join(buf))
                    buf = []
                out.append(" ".join(words[:limit]))
                words = words[limit:]
            para = " ".join(words) if len(para.split()) != len(words) else para
            if buf and sum(len(b.split()) for b in buf) + len(words) > limit:
                out.append("\n\n".join(buf))
                buf = []
            if words:
                buf.append(para)
        if buf:
            out.append("\n\n".join(buf))
    return out


def course_skills(conn, course_id: str) -> list[dict]:
    """The skills under a course (part_of, down two steps, refs included), with names and aliases."""
    return conn.execute(
        """SELECT DISTINCT k.id, k.name, k.aliases FROM kg_edges t
             JOIN kg_edges s ON s.dst = t.src AND s.type = 'part_of'
             JOIN kg_skills k ON k.id = s.src
           WHERE t.dst = %s AND t.type = 'part_of'""", (course_id,)).fetchall()


def tag_chunk(conn, chunk: str, skills: list[dict], top: int = 3) -> list[dict]:
    """Code-only tagging, the other way round from a search: for each of the course's skills, does the chunk name it?
    A phrase match on the name scores 3, on an alias 2; otherwise the share of the name's words in the chunk (at least
    two words and 75%). The top `top` skills get weights in proportion, summing to 1."""
    if not skills:
        return []
    rows = conn.execute(
        """WITH c AS (SELECT to_tsvector('english', %s) AS v),
                k AS (SELECT * FROM jsonb_to_recordset(%s) AS x(id text, name text, aliases text[]))
           SELECT k.id, k.name,
                  (c.v @@ phraseto_tsquery('english', k.name)) AS by_name,
                  EXISTS (SELECT 1 FROM unnest(k.aliases) a WHERE length(a) > 1 AND c.v @@ phraseto_tsquery('english', a)) AS by_alias,
                  (SELECT count(*) FROM unnest(tsvector_to_array(to_tsvector('english', k.name))) w
                     WHERE c.v @@ to_tsquery('english', quote_literal(w)))::float AS hit,
                  greatest(1, array_length(tsvector_to_array(to_tsvector('english', k.name)), 1))::float AS n
           FROM k, c""",
        (chunk, Jsonb([{"id": s["id"], "name": s["name"], "aliases": list(s["aliases"] or [])} for s in skills]))).fetchall()
    scored = []
    for r in rows:
        share = r["hit"] / r["n"]
        score = 3.0 if r["by_name"] else 2.0 if r["by_alias"] else (share if r["n"] >= 2 and share >= 0.75 else 0.0)
        if score > 0:
            scored.append((score, r["id"], r["name"]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    best = scored[:top]
    total = sum(s for s, _, _ in best)
    return [{"skill": sid, "name": name, "w": s / total} for s, sid, name in best]


# ---------------------------------------------------------------- impact: what a change does to search

_SEARCH = """SELECT item_id, md5(row_text) AS h FROM kg_search_rows WHERE graph = ANY(%s)"""


def _search_rows(conn, graph: str) -> dict[str, str]:
    graphs = [graph] + (["common"] if graph != "common" else [])
    return {r["item_id"]: r["h"] for r in conn.execute(_SEARCH, (graphs,)).fetchall()}


def _diff(before: dict[str, str], after: dict[str, str], show: int = 25) -> dict:
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(k for k in set(before) & set(after) if before[k] != after[k])
    return {"added": added[:show], "changed": changed[:show], "removed": removed[:show],
            "counts": {"added": len(added), "changed": len(changed), "removed": len(removed)},
            "vectors_to_embed": len(added) + len(changed)}


# ---------------------------------------------------------------- map new, empty topics onto existing skills

def _fill(cs: ChangeSet) -> tuple[ChangeSet, list[dict]]:
    """A copy of the change set with refs added to every new topic sent without skills (unless a later op fills it), and
    the mapping report. Runs before the transaction: a slow model call holds no locks."""
    if cs.graph not in GRAPHS:
        return cs, []
    cs = cs.model_copy(deep=True)
    filled_later = {getattr(o, "topic_id", None) or getattr(o, "parent_id", None) for o in cs.ops}
    report: list[dict] = []
    new_names = {o.id: o.name for o in cs.ops if isinstance(o, AddCourse)}  # not in the database yet
    for op in cs.ops:
        name_error = False
        if isinstance(op, AddCourse):
            course, name, topics = op.id, op.name, [t for t in op.topics if isinstance(t, TopicIn)]
        elif isinstance(op, AddTopic):
            course, topics = op.course_id, [op]
            name = new_names.get(course)
            if not name:
                try:
                    name = course_map.course_name(course)
                except Exception:  # noqa: BLE001  report an unavailable course-name lookup as unmapped
                    import logging

                    logging.getLogger(__name__).exception("course-name lookup for topic mapping failed")
                    name_error = True
        else:
            continue
        empty = [t for t in topics if not t.skills and t.id not in filled_later and t.name.strip()]
        if not empty:
            continue
        if not name:
            found = {t.id: {"skills": [], "how": "unmapped", "why": "course-name lookup failed"}
                     for t in empty} if name_error else {}
            if not found:
                continue
            for t in empty:
                report.append({"course": course, "topic": t.id, **found[t.id]})
            continue
        try:
            found = course_map.map_topics(cs.graph, name.strip()[:160], [(t.id, t.name.strip()[:160]) for t in empty])
        except Exception:  # noqa: BLE001  a mapper outage must not lose the course change or go unreported
            import logging

            logging.getLogger(__name__).exception("course topic mapping failed")
            found = {t.id: {"skills": [], "how": "unmapped", "why": "mapping failed; no match was made"}
                     for t in empty}
        for t in empty:
            m = found.get(t.id, {"skills": [], "how": "unmapped", "why": "the mapper returned no topic result"})
            t.skills = [Ref(ref=s) for s in m.get("skills", [])]
            report.append({"course": course, "topic": t.id, **m})
    return cs, report


# ---------------------------------------------------------------- preview, apply, revert, replay

def _world():
    from prototype.api.engine import world
    return world()


def _goal_fit(conn, graph: str, courses: list[str]) -> tuple[list[dict], list[str]]:
    """Which goals need the skills a new course teaches? ([{course, skills, goals: [{goal, skills, weight}]}], warnings).
    A course no goal needs is said so: students' goals will not steer them to it (brief 1.1: fits no goal)."""
    if not courses:
        return [], []
    has_needs = conn.execute("""SELECT EXISTS (SELECT 1 FROM kg_edges e JOIN kg_nodes g ON g.id = e.src AND g.kind = 'goal'
                                WHERE e.type = 'needs' AND g.graph = %s) AS x""", (graph,)).fetchone()["x"]
    out, warns = [], []
    for c in courses:
        skills = [r["id"] for r in conn.execute(
            """SELECT DISTINCT s.src AS id FROM kg_edges t JOIN kg_edges s ON s.dst = t.src AND s.type = 'part_of'
               JOIN kg_nodes k ON k.id = s.src AND k.kind = 'skill'
               WHERE t.dst = %s AND t.type = 'part_of' ORDER BY 1""", (c,)).fetchall()]
        goals = conn.execute(
            """SELECT e.src AS goal, count(*) AS n, round(sum(e.w)::numeric, 2) AS weight FROM kg_edges e
               WHERE e.type = 'needs' AND e.dst = ANY(%s) GROUP BY e.src ORDER BY n DESC, e.src""", (skills,)).fetchall()
        out.append({"course": c, "skills": len(skills),
                    "goals": [{"goal": g["goal"], "skills": g["n"], "weight": float(g["weight"])} for g in goals]})
        if goals:
            continue
        if not skills:
            why = "it has no skills linked, so no goal can need it"
        elif not has_needs:
            why = f"no goal in the {graph} graph lists the skills it needs yet, so a fit cannot be checked"
        else:
            why = f"none of its {len(skills)} skills is needed by any goal"
        warns.append(f"{c} fits no goal: {why}. Students' goals will not steer them to it.")
    return out, warns


def _run(cs: ChangeSet, commit: bool, mapping: list[dict] | None = None) -> dict:
    """Run a change set in one transaction. Preview rolls back; apply commits and logs. Raises Refused."""
    with db.connect(autocommit=False) as conn:
        before = _search_rows(conn, cs.graph) if cs.graph in GRAPHS else {}
        mapping = mapping or []
        r = _Run(conn, cs, {m["topic"]: m["why"] for m in mapping if not m["skills"]})
        r.run()
        if r.errors:
            conn.rollback()
            raise Refused(r.errors)
        for course in sorted({m["course"] for m in mapping}):
            if not any(m["skills"] for m in mapping if m["course"] == course):
                r.warnings.insert(0, f"{course}: none of its new topics sent without skills fits an existing skill; "
                                     "they are saved unmapped.")
        search = _diff(before, _search_rows(conn, cs.graph))
        goal_fit, goal_warnings = _goal_fit(conn, cs.graph, r.new_courses)
        r.warnings.extend(goal_warnings)
        out = {"graph": cs.graph, "title": cs.title, "created": r.created, "search": search, "warnings": r.warnings,
               "mapping": mapping, "goal_fit": goal_fit,
               "material": r.material, "planner": {"reload": r.planner, "new_courses": r.new_courses,
                                                   "courses_changed": sorted(r.courses)}}
        if not commit:
            conn.rollback()
            return out
        row = conn.execute(
            """INSERT INTO p1_course_changes (graph, title, author, ops, undo, created_ids, summary)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id, applied_at""",
            (cs.graph, cs.title, cs.author, Jsonb(cs.model_dump(mode="json")["ops"]), Jsonb(r.undo), r.created,
             Jsonb({k: out[k] for k in ("search", "warnings", "mapping", "goal_fit", "material", "planner")}))).fetchone()
        conn.commit()
        out.update({"id": row["id"], "applied_at": row["applied_at"].isoformat()})
        return out


def _students(courses: list[str]) -> list[str]:
    if not courses:
        return []
    w = _world()
    sids: set[str] = set()
    for c in courses:
        if c in w.buddy.kg.courses:
            sids.update(w.students_planning(c))
    return sorted(sids)


def preview(cs: ChangeSet) -> dict:
    cs, mapping = _fill(cs)
    out = _run(cs, commit=False, mapping=mapping)
    out["planner"]["students_to_replan"] = _students(out["planner"]["courses_changed"])
    return out


def apply(cs: ChangeSet, follow_up: bool = True) -> dict:
    cs, mapping = _fill(cs)  # the log keeps the refs, so a replay asks no model
    with _lock:
        sids = _students(_run(cs, commit=False)["planner"]["courses_changed"])  # who plans these courses, before
        out = _run(cs, commit=True, mapping=mapping)
        if follow_up:
            out["follow_up"] = _safe_after(cs.graph, out["planner"]["reload"], sids, f"the catalogue changed: {cs.title}")
        return out


def _safe_after(*args) -> dict:
    """The change is committed and logged by now: a failing follow-up is reported with it, never as a 500."""
    try:
        return after_change(*args)
    except Exception as e:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).exception("course change follow-up failed")
        return {"error": f"The change is saved, but a follow-up failed: {str(e).splitlines()[0]}. "
                         "Restart the server, or run the follow-ups again with POST /replay."}


def revert(change_id: int) -> dict:
    """Undo one applied change set. Only the newest applied set in its graph, so undo lists never cross."""
    with _lock, db.connect(autocommit=False) as conn:
        row = conn.execute("SELECT * FROM p1_course_changes WHERE id = %s", (change_id,)).fetchone()
        if not row:
            raise HTTPException(404, f"No change {change_id}.")
        if row["status"] != "applied":
            raise Refused([{"op": None, "message": f"Change {change_id} is already {row['status']}."}])
        newest = conn.execute("SELECT max(id) AS m FROM p1_course_changes WHERE graph = %s AND status = 'applied'",
                              (row["graph"],)).fetchone()["m"]
        if newest != change_id:
            raise Refused([{"op": None, "message": f"Revert {newest} first: only the newest change in a graph is undone."}])
        conn.execute("SELECT set_config('funda.api_edit', 'on', true)")
        courses = sorted(set(row["summary"].get("planner", {}).get("courses_changed", [])))
        for step in reversed(row["undo"]):
            kind = step[0]
            if kind == "delete_node":
                conn.execute("DELETE FROM kg_nodes WHERE id = %s", (step[1],))
            elif kind == "delete_edge":
                conn.execute("DELETE FROM kg_edges WHERE src = %s AND dst = %s AND type = %s", tuple(step[1:4]))
            elif kind == "add_edge":
                conn.execute("INSERT INTO kg_edges (src, dst, type, w) VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
                             tuple(step[1:5]))
            elif kind == "restore":
                _, table, rid, before = step
                sets = ", ".join(f"{k} = %s" for k in before)
                conn.execute(f"UPDATE {table} SET {sets} WHERE id = %s", (*before.values(), rid))
            elif kind == "restore_weights":
                for src, w in step[2].items():
                    conn.execute("UPDATE kg_edges SET w = %s WHERE src = %s AND dst = %s AND type = 'part_of'", (w, src, step[1]))
            elif kind == "delete_document":
                conn.execute("DELETE FROM documents WHERE id = %s", (step[1],))
        conn.execute("UPDATE p1_course_changes SET status = 'reverted', reverted_at = now() WHERE id = %s", (change_id,))
        conn.commit()
    sids = _students(courses)
    return {"id": change_id, "status": "reverted",
            "follow_up": _safe_after(row["graph"], True, sids, f"a catalogue change was undone: {row['title']}")}


def replay(graph: str | None = None, follow_up: bool = True) -> dict:
    """After `build.py --load --reset`: apply every applied change set again, oldest first. A set whose created ids are
    all present is skipped; a set that now fails its checks is reported and left alone (the graph changed under it)."""
    with _lock:
        with db.cursor() as cur:
            cur.execute("SELECT id, graph, title, author, ops, created_ids FROM p1_course_changes WHERE status = 'applied'"
                        + (" AND graph = %s" if graph else "") + " ORDER BY id", (graph,) if graph else ())
            rows = cur.fetchall()
        done, skipped, failed, graphs = [], [], [], set()
        for r in rows:
            with db.cursor() as cur:
                cur.execute("SELECT count(*) AS n FROM kg_nodes WHERE id = ANY(%s)", (r["created_ids"],))
                have = cur.fetchone()["n"]
            if r["created_ids"] and have == len(r["created_ids"]):
                skipped.append(r["id"])
                continue
            if not r["created_ids"] and not _needs_replay(r):
                skipped.append(r["id"])
                continue
            cs = ChangeSet(graph=r["graph"], title=r["title"], author=r["author"], ops=r["ops"])
            try:
                _run_replay(cs, r["id"])
                done.append(r["id"])
                graphs.add(r["graph"])
            except Refused as e:
                failed.append({"id": r["id"], "title": r["title"], "errors": e.errors})
        out = {"replayed": done, "already_present": skipped, "failed": failed}
        if follow_up and done:
            out["follow_up"] = [_safe_after(g, True, [], "the catalogue was reloaded and its changes replayed")
                                for g in sorted(graphs)]
        return out


def _needs_replay(r: dict) -> bool:
    """A set that created nothing (renames, set_course, requires): replay when a preview of it would still change rows."""
    cs = ChangeSet(graph=r["graph"], title=r["title"], author=r["author"], ops=r["ops"])
    try:
        _run(cs, commit=False)
        return True
    except Refused:
        return False  # "already called ...", "already requires ...": its effect is in the graph


def _run_replay(cs: ChangeSet, change_id: int) -> None:
    """Apply without a new log row: refresh the existing row's undo list, which the reload made stale."""
    with db.connect(autocommit=False) as conn:
        r = _Run(conn, cs)
        r.run()
        if r.errors:
            conn.rollback()
            raise Refused(r.errors)
        conn.execute("UPDATE p1_course_changes SET undo = %s, created_ids = %s WHERE id = %s",
                     (Jsonb(r.undo), r.created, change_id))
        conn.commit()


# ---------------------------------------------------------------- follow-ups: make the change take effect

def after_change(graph: str, planner: bool, sids: list[str], reason: str) -> dict:
    """Everything that reads the graph sees the change: caches, the notes index, vectors (a job), the planner."""
    from prototype.api import admin_edit, rag, retrieve

    t0 = time.monotonic()
    admin_edit._refresh_caches()
    retrieve._alias_map.cache_clear()
    retrieve._materials_cached.cache_clear()
    retrieve.skill_graph.cache_clear()
    with db.cursor() as cur:
        rag.sync_index(cur)  # word search over notes (p1_note_fts) includes new material now
    queued = jobs.enqueue("kg_reembed", graph)
    out: dict[str, Any] = {"caches": "cleared", "notes_index": "synced", "reembed_job": "queued" if queued else "already queued"}
    if planner:
        out["planner"] = reload_planner()
        if sids:
            w = _world()
            out["replans"] = w.admin_replan([s for s in sids if s in w.student_ids], reason)
    out["seconds"] = round(time.monotonic() - t0, 2)
    return out


def reload_planner() -> dict:
    """Build the planner's world again from Postgres (pg_graph reads kg_*). Students and plans live in the engine's
    store, so they carry over; only the catalogue in memory is new."""
    from prototype.api import engine

    t0 = time.monotonic()
    with engine._world_lock:
        engine._world = None
    w = engine.world()
    return {"reloaded": True, "courses": len(w.buddy.kg.courses), "seconds": round(time.monotonic() - t0, 2)}


@jobs.handler("kg_reembed")
def _job_reembed(key: str, payload: dict) -> None:
    """Embed the rows whose text changed (a stale text_sha) or that are new. kb.vectors already knows how; until now it
    only ran at start-up. No EMBEDDING_MODEL: nothing to do, word search already sees the change."""
    from prototype.api import retrieve

    out = retrieve.embed_on_start()
    if out.get("error"):
        raise RuntimeError("re-embedding failed; the job retries")


# ---------------------------------------------------------------- export (for the graph owner) and examples

def export(graph: str | None = None) -> dict:
    with db.cursor() as cur:
        cur.execute("SELECT id, graph, title, author, ops, applied_at FROM p1_course_changes WHERE status = 'applied'"
                    + (" AND graph = %s" if graph else "") + " ORDER BY id", (graph,) if graph else ())
        rows = cur.fetchall()
    return {"format": "funda-course-changes/v1", "note": "Fold these into kg/<folder>/courses/*.json, then build.py "
            "--load --reset --export-seed; replay() is the stop-gap until then.",
            "changes": [{"id": r["id"], "graph": r["graph"], "title": r["title"], "author": r["author"],
                         "applied_at": r["applied_at"].isoformat(), "ops": r["ops"]} for r in rows]}


EXAMPLES_DIR = Path(__file__).with_name("course_change_examples")


def examples() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(EXAMPLES_DIR.glob("*.json"))}


# ---------------------------------------------------------------- the API

def _refused(e: Refused):
    raise HTTPException(422, {"message": "Nothing was changed.", "errors": e.errors})


@router.post("/preview")
def preview_route(cs: ChangeSet) -> dict:
    """Dry run: every check and every write, then rolled back. Shows what apply would do."""
    try:
        return preview(cs)
    except Refused as e:
        _refused(e)


@router.post("/apply")
def apply_route(cs: ChangeSet) -> dict:
    """Apply a change set: one transaction, one log row, then caches, notes index, re-embed job, planner, re-plans."""
    try:
        return apply(cs)
    except Refused as e:
        _refused(e)


@router.get("")
def list_route(graph: str | None = None, limit: int = 50) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT id, graph, title, author, status, created_ids, summary, applied_at, reverted_at "
                    "FROM p1_course_changes" + (" WHERE graph = %s" if graph else "") + " ORDER BY id DESC LIMIT %s",
                    ((graph, limit) if graph else (limit,)))
        return [{**r, "applied_at": r["applied_at"].isoformat(),
                 "reverted_at": r["reverted_at"].isoformat() if r["reverted_at"] else None} for r in cur.fetchall()]


@router.post("/{change_id}/revert")
def revert_route(change_id: int) -> dict:
    try:
        return revert(change_id)
    except Refused as e:
        _refused(e)


@router.post("/replay")
def replay_route(graph: str | None = None) -> dict:
    return replay(graph)


@router.get("/export")
def export_route(graph: str | None = None) -> dict:
    return export(graph)


@router.get("/examples")
def examples_route() -> dict:
    return examples()


@router.get("/lab", response_class=HTMLResponse)
def lab_route() -> HTMLResponse:
    return HTMLResponse((Path(__file__).with_name("course_changes_lab.html")).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- command line (offline use, scripts)

def _cli(argv: list[str]) -> int:
    """python -m prototype.api.course_changes preview|apply FILE.json | replay [--graph G] | export [--graph G] [--out DIR]"""
    import argparse

    p = argparse.ArgumentParser(prog="python -m prototype.api.course_changes")
    p.add_argument("cmd", choices=("preview", "apply", "replay", "export"))
    p.add_argument("file", nargs="?")
    p.add_argument("--graph")
    p.add_argument("--out")
    a = p.parse_args(argv)
    db.migrate()
    try:
        if a.cmd in ("preview", "apply"):
            cs = ChangeSet.model_validate_json(Path(a.file).read_text(encoding="utf-8"))
            out = preview(cs) if a.cmd == "preview" else apply(cs, follow_up=False)
        elif a.cmd == "replay":
            out = replay(a.graph, follow_up=False)
        else:
            out = export(a.graph)
            if a.out:
                d = Path(a.out)
                d.mkdir(parents=True, exist_ok=True)
                for ch in out["changes"]:
                    slug = re.sub(r"[^a-z0-9]+", "-", ch["title"].lower()).strip("-")[:40]
                    (d / f"{ch['id']:04d}-{slug}.json").write_text(json.dumps(ch, indent=2), encoding="utf-8")
                out = {"written": len(out["changes"]), "to": str(d)}
    except Refused as e:
        print(json.dumps({"refused": e.errors}, indent=2))
        return 1
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(_cli(sys.argv[1:]))
