"""Read a pinned release into an isolated graph and learner store."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
from collections import Counter, defaultdict
from contextlib import closing, contextmanager, ExitStack
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

from evals.learning_loop.receipt import canonical_bytes
from experiments.prototype_1_3 import kt_variants, settings
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.rules import REAL_RULES
from experiments.prototype_1_3.schemas import Calibration
from kg import release as releases
from prototype.api import db, engine, flags, gate_mock, kg_read, onboarding, pg_graph, programmes, retrieve

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RELEASE = ROOT / "kg/releases/bank_v37.json"
DEFAULT_SEED = ROOT / "seed_data/kg"
GRAPH_ORDER = ("common", "cs", "me", "econ", "founder", "design")
GRAPH_COLUMNS = {
    "documents": "sha256 course_code",
    "kg_nodes": "id kind graph",
    "kg_courses": "id name course_code programmes semester course_type credits ltpc summer",
    "kg_programme_slots": "programme slot course_id",
    "kg_topics": "id name kind",
    "kg_skills": "id name course_id source",
    "kg_goals": "id name",
    "kg_question_sources": "question_id sha256 marks",
    "kg_notes": "id name sha256",
    "kg_resources": "id name url licence role solution_sha256",
    "kg_edges": "src dst type w",
}
ARRAY_ARG = re.compile(r"=\s*ANY\(%s\)")
OFFLINE_LOCK = threading.RLock()


def path_label(path: Path) -> str:
    path = path.resolve()
    return (path.relative_to(ROOT) if path.is_relative_to(ROOT) else path).as_posix()


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_rows(path: Path) -> list[dict]:
    # A file is always expected, even when a particular graph has zero rows.
    rows = json.loads(path.read_bytes())
    if not isinstance(rows, list):
        raise ValueError(f"invalid seed table {path_label(path)}")
    return rows


@dataclass(frozen=True)
class Release:
    path: Path
    seed: Path
    version: str
    sha256: str
    bank_sha: str
    graph_sha256: str
    questions: dict
    keys: dict
    material_signatures: dict[str, str]
    test_edges: dict[str, frozenset[tuple[str, float | None]]]

    @property
    def metadata(self) -> dict:
        return {"path": path_label(self.path), "sha256": self.sha256, "version": self.version,
                "bank_sha": self.bank_sha, "seed_path": path_label(self.seed), "graph_sha256": self.graph_sha256,
                "questions": len(self.questions)}


def graph_hash(seed: Path) -> str:
    digest = hashlib.sha256()
    for graph in GRAPH_ORDER:
        for table in GRAPH_COLUMNS:
            path = seed / graph / f"{table}.json"
            digest.update(f"{graph}/{table}\n".encode())
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def load_release(path: Path, seed: Path = DEFAULT_SEED) -> Release:
    payload = path.read_bytes()
    manifest = json.loads(payload)
    version = manifest["version"]
    if not isinstance(version, str) or not re.fullmatch(r"bank v[1-9][0-9]*", version):
        raise ValueError("expected a versioned bank release")
    bank_sha = releases.bank_sha(sorted(GRAPH_ORDER), seed)
    if manifest["bank_sha"] != bank_sha:
        raise ValueError("bank SHA mismatch between the release and packaged seed")

    questions, keys, material_signatures = {}, {}, {}
    counts = Counter()
    for graph in GRAPH_ORDER:
        stems = {r["id"]: r["question_text"] for r in read_rows(seed / graph / "kg_questions.json")
                 if r["kind"] == "stem"}
        answers = {r["question_id"]: r for r in read_rows(seed / graph / "kg_answers.json")}
        for q, fails, _, _, tier in releases.judge(graph, seed):
            qid = q["id"]
            if qid in questions:
                raise ValueError("duplicate question ID in the selected bank")
            questions[qid] = (q["kind"], q["source"], q["format"], tier, "needs_figure" in fails)
            counts[graph, q["source"], q["format"] or "none", tier] += 1
            answer = answers.get(qid)
            material_signatures[qid] = sha256(canonical_bytes({
                "text": q["question_text"], "stem": stems.get(q.get("stem_id")),
                "options": (answer or {}).get("options"), "key": (answer or {}).get("answer"),
                "source": q["source"], "format": q["format"], "difficulty": q["difficulty"],
                "trust": tier, "eligibility_flags": sorted(fails),
            }))
            if answer and answer["answer"] is not None and "needs_figure" not in fails:
                keys[qid] = {
                    "format": q["format"], "answer": answer["answer"], "options": answer["options"],
                    "difficulty": q["difficulty"],
                }
    expected = {(graph, row["source"], row["format"], row["tier"]): row["items"]
                for graph, rows in manifest["counts"].items() for row in rows}
    if not questions or not keys:
        raise ValueError("release bank is empty or has no answer keys")
    if counts != expected:
        raise ValueError("seed question counts or release trust tiers disagree with the manifest")
    test_edges = defaultdict(set)
    for graph in GRAPH_ORDER:
        for edge in read_rows(seed / graph / "kg_edges.json"):
            if edge["type"] == "tests" and edge["src"] in questions:
                test_edges[edge["src"]].add((edge["dst"], edge.get("w")))
    return Release(path, seed, version, sha256(payload), bank_sha, graph_hash(seed), questions, keys,
                   material_signatures, {qid: frozenset(edges) for qid, edges in test_edges.items()})


class Cursor:
    """SQLite adapter for the PostgreSQL predicates used in the replay read path."""

    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def __enter__(self):
        self.cursor = self.connection.cursor()
        return self

    def __exit__(self, *_):
        self.cursor.close()

    def execute(self, sql: str, args=()):
        sql = sql.replace("%s = ANY(programmes)", "? IN (SELECT value FROM json_each(programmes))")
        sql = sql.replace("ORDER BY semester, id", "ORDER BY semester NULLS LAST, id")
        # PostgreSQL JSONB ->> returns text, including for a numeric hint rung.
        sql = sql.replace("MAX(data->>'rung')", "MAX(CAST(data->>'rung' AS TEXT))")
        sql = ARRAY_ARG.sub("IN (SELECT value FROM json_each(?))", sql)
        args = tuple(json.dumps(arg) if isinstance(arg, (list, tuple)) else arg for arg in args)
        self.cursor.execute(sql.replace("%s", "?"), args)
        return self

    def fetchall(self):
        rows = [dict(row) for row in self.cursor.fetchall()]
        for row in rows:
            if row.get("programmes") is not None:
                row["programmes"] = json.loads(row["programmes"])
        return rows

    def fetchone(self):
        row = self.cursor.fetchone()
        return dict(row) if row is not None else None


class GraphRows:
    def __init__(self, connection: sqlite3.Connection, release: Release, excluded: frozenset[str]):
        self.connection = connection
        connection.row_factory = sqlite3.Row
        self._load_graph(release, excluded)

    def cursor(self):
        return Cursor(self.connection)

    def _load_graph(self, release: Release, excluded: frozenset[str]) -> None:
        conn = self.connection
        for table, cols in GRAPH_COLUMNS.items():
            cols = cols.split()
            definitions = ", ".join(f"{column} INTEGER" if column in {"semester", "summer"} else column
                                    for column in cols)
            if table == "kg_edges":
                definitions += ", id INTEGER PRIMARY KEY"
            if "sha256" in cols:
                definitions += ", document_id" if table != "documents" else ", id"
            conn.execute(f"CREATE TABLE {table} ({definitions})")
            for graph in GRAPH_ORDER:
                rows = read_rows(release.seed / graph / f"{table}.json")
                values = (
                    [json.dumps(row.get(c)) if c == "programmes" else row.get(c) for c in cols]
                    + ([row.get("sha256")] if "sha256" in cols else [])
                    for row in rows
                    if row.get("id") not in excluded and row.get("src") not in excluded
                    and row.get("question_id") not in excluded
                )
                marks = ", ".join("?" for _ in range(len(cols) + ("sha256" in cols)))
                columns = cols + (["id" if table == "documents" else "document_id"] if "sha256" in cols else [])
                conn.executemany(f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({marks})", values)
        # Documents with the same checksum are inserted only once by kg.load_pg.
        conn.execute("DELETE FROM documents WHERE rowid NOT IN (SELECT min(rowid) FROM documents GROUP BY sha256)")
        conn.executescript("""
            CREATE TABLE bank_releases (version INTEGER);
            INSERT INTO bank_releases VALUES (1);
            CREATE TABLE kg_questions (
                id PRIMARY KEY, kind, source, format, trust, needs_figure INTEGER, bank_version INTEGER DEFAULT 1);
            CREATE TABLE p1_shown (student_id, question_id, day);
            CREATE TABLE p1_events (student_id, kind, data);
            CREATE TABLE p1_clock (student_id);
            CREATE INDEX release_nodes_id ON kg_nodes(id);
            CREATE INDEX release_skills_id ON kg_skills(id);
            CREATE INDEX release_edges_src ON kg_edges(src, type);
            CREATE INDEX release_edges_dst ON kg_edges(dst, type);
            CREATE INDEX release_documents_id ON documents(id);
            CREATE INDEX release_sources_id ON kg_question_sources(question_id);
            CREATE INDEX release_notes_id ON kg_notes(id);
            CREATE VIEW kg_skill_canonical AS
            SELECT s.id AS skill, coalesce(e.dst, s.id) AS canonical
            FROM kg_skills s LEFT JOIN kg_edges e ON e.src = s.id AND e.type = 'same_as';
            CREATE VIEW kg_skill_material AS
            SELECT a.skill, e.src AS item, e.type, e.w
            FROM kg_skill_canonical a JOIN kg_skill_canonical b ON b.canonical = a.canonical
            JOIN kg_edges e ON e.dst = b.skill AND e.type IN ('covers', 'tests');
        """)
        conn.executemany(
            "INSERT INTO kg_questions(id, kind, source, format, trust, needs_figure) VALUES (?, ?, ?, ?, ?, ?)",
            ((qid, *row) for qid, row in release.questions.items() if qid not in excluded),
        )

    def material_counts(self, graphs: tuple[str, ...], skill: str, notes: int, resources: int) -> dict:
        with self.cursor() as cur:
            cur.execute(
                "SELECT m.item, nn.kind FROM kg_skill_material m JOIN kg_nodes nn ON nn.id = m.item "
                "JOIN kg_nodes ns ON ns.id = m.skill AND ns.kind = 'skill' "
                "WHERE m.skill = %s AND m.type = 'covers' AND nn.kind IN ('note', 'resource') "
                "AND nn.graph = ANY(%s) AND ns.graph = ANY(%s) GROUP BY m.item, nn.kind, nn.graph "
                "ORDER BY max(m.w) DESC NULLS LAST, m.item",
                (skill, graphs, graphs),
            )
            rows = cur.fetchall()
        return {"notes": [r for r in rows if r["kind"] == "note"][:notes],
                "resources": [r for r in rows if r["kind"] == "resource"][:resources]}


class ReplayStore(engine.P1Store):
    def __init__(self, kg):
        self._gen, self._raw_cache, self._plan_cache = {}, {}, {}
        Store.__init__(self, kg, Calibration())

    def _create(self) -> None:
        self.forget_cached()
        Store._create(self)


class ReplayWorld(engine.World):
    def __init__(self, rows: GraphRows):
        self.lock = threading.RLock()
        self.preset = "d019"
        self._clocks: dict[str, float] = {}
        self._event_id = 0
        self.kg, self.c2l = pg_graph.make_world(conn=rows)
        engine.index_resources(self.kg)
        self.store = ReplayStore(self.kg)
        self.buddy = Buddy(self.store, rules=dict(REAL_RULES), llm=None)

    def clock(self, sid: str) -> float:
        return self._clocks.get(sid, 0.0)

    def set_clock(self, sid: str, days: float) -> None:
        self._clocks[sid] = days

    def admin_replan(self, sids, reason):
        # World.admin_set_profile reuses this seam. Only its Postgres activity log is omitted.
        from experiments.prototype_1_3 import triggers

        return {sid: self._replan(sid, triggers.T7, reason) for sid in sids}

    def _replan(self, sid, trigger, reason):
        self._at(sid)
        result = self.buddy._replan_macro(sid, trigger, reason)
        return {"status": "replanned" if result.get("changed") else "unchanged", "version": result["version"]}


@contextmanager
def offline_world(release: Release, *, excluded: frozenset[str] = frozenset()):
    if not release.questions.keys() - excluded:
        raise ValueError("comparison emptied the release bank")
    with OFFLINE_LOCK, ExitStack() as stack:
        connection = stack.enter_context(closing(sqlite3.connect(":memory:")))
        rows = GraphRows(connection, release, excluded)
        stack.enter_context(patch.dict(settings.ACTIVE, settings.PRESETS["d019"], clear=True))
        stack.enter_context(kt_variants.installed(kt_variants.VARIANTS[engine.BELIEF_VARIANT]))
        programmes.install()
        stack.enter_context(patch.object(db, "cursor", rows.cursor))
        stack.enter_context(patch.object(flags, "held_questions", return_value=set()))
        stack.enter_context(patch.object(kg_read, "_ROWS",
                                        {qid: row for qid, row in release.keys.items() if qid not in excluded}))
        stack.enter_context(patch.object(gate_mock, "available", return_value=False))
        from prototype.api import qgen_bank
        stack.enter_context(patch.object(qgen_bank, "fetch", return_value=[]))
        stack.enter_context(patch.object(retrieve, "skill_materials", side_effect=lambda graph, skill, notes, resources:
                                        rows.material_counts(retrieve.visible(graph), skill, notes, resources)))
        caches = (kg_read.course_names, retrieve.goal_graph, onboarding._items_by_micro)
        for fn in caches:
            fn.cache_clear()
            stack.callback(fn.cache_clear)
        world = ReplayWorld(rows)
        stack.callback(world.store.db.close)
        stack.enter_context(patch.object(onboarding, "world", return_value=world))
        yield world
