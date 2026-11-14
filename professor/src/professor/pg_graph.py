"""Graph lookups on the real database: stream 4's `kg_*` tables (kb/migrations/004_graph.sql), loaded from the seed.

Same answers as `graph.Graph` (which reads the JSON files), plus what only the database holds: question text,
answer keys, worked solutions, difficulty, past-paper details, note text and skill aliases. Read-only: the lab
never writes to these tables. Multi-hop walks are plain SQL on `kg_edges`, one hop per query (no AGE, D013).

The database holds one graph for both programmes (CSE and AIDS share most ids), so it is one "programme": `all`.
"""
from __future__ import annotations

import threading
import time

from .graph import KINDS, LIST_LIMIT

PROGRAMME = 'all'
TEXT_LIMIT = 4000  # longest question or note text a lookup returns

# One row per node with a readable label; a question's label is the start of its text.
LABEL_SQL = """
SELECT n.id, CASE WHEN n.kind = 'stem' THEN 'question' ELSE n.kind END AS kind,
       COALESCE(c.name, t.name, s.name, g.name, nt.name,
                NULLIF(left(regexp_replace(q.question_text, '\\s+', ' ', 'g'), 120), ''), n.id) AS label,
       q.source AS source_kind, q.format, q.difficulty
FROM kg_nodes n
LEFT JOIN kg_courses c ON c.id = n.id
LEFT JOIN kg_topics t ON t.id = n.id
LEFT JOIN kg_skills s ON s.id = n.id
LEFT JOIN kg_goals g ON g.id = n.id
LEFT JOIN kg_notes nt ON nt.id = n.id
LEFT JOIN kg_questions q ON q.id = n.id
WHERE n.id = ANY(%s)
"""


class PgGraph:
    def __init__(self, database_url: str, connect=None, reload_cmd: str = '', reload_cwd=None):
        self.database_url = database_url
        self.reload_cmd = reload_cmd  # e.g. stream 4's seed load; run by reset, never by a lookup
        self.reload_cwd = reload_cwd
        self._connect = connect
        self._lock = threading.Lock()
        self._conn = None
        self.loaded_at: str | None = None
        self.load_ms: int | None = None
        self.error: str | None = None
        self._counts: dict[str, int] = {}
        self._edges = 0
        self._course_of: dict[str, str] = {}  # node -> first course it rolls up into; built once per load

    # ---- connection ----------------------------------------------------------------------------------------------

    def _db(self):
        if self._conn is None or self._conn.closed:
            if self._connect is not None:
                self._conn = self._connect()
            else:
                import psycopg  # only needed when the lab reads Postgres

                self._conn = psycopg.connect(self.database_url, autocommit=True, connect_timeout=5)
        return self._conn

    def _rows(self, sql: str, params=()) -> list[tuple]:
        with self._lock:
            try:
                return self._db().execute(sql, params).fetchall()
            except Exception:
                # A dropped connection is reopened on the next call.
                if self._conn is not None:
                    try:
                        self._conn.close()
                    except Exception:
                        pass
                self._conn = None
                raise

    # ---- loading -------------------------------------------------------------------------------------------------

    def load(self) -> dict:
        """Counts what is in the database. Never raises: a failure is reported in `error`."""
        started = time.perf_counter()
        try:
            kinds = dict(self._rows("SELECT CASE WHEN kind = 'stem' THEN 'question' ELSE kind END, count(*) "
                                    "FROM kg_nodes GROUP BY 1"))
            self._counts = {k: int(kinds.get(k, 0)) for k in KINDS}
            self._edges = int(self._rows('SELECT count(*) FROM kg_edges')[0][0])
            # kg_node_courses walks the whole tree per query, so read it once (the lab never writes).
            self._course_of = dict(self._rows('SELECT node_id, min(course_id) FROM kg_node_courses GROUP BY 1'))
            self.error = None if self._edges else 'The kg tables are empty. Load the seed first.'
        except Exception as exc:  # noqa: BLE001 - shown to the team on the page
            self._counts, self._edges, self._course_of = {}, 0, {}
            self.error = f'Could not read the graph database: {type(exc).__name__}: {str(exc).strip()[:300]}'
        self.loaded_at = time.strftime('%Y-%m-%dT%H:%M:%S')
        self.load_ms = round((time.perf_counter() - started) * 1000)
        return self.info()

    def reload_from_seed(self) -> dict:
        """What "reset everything" does to the graph: run the configured seed load (stream 4's
        `kg/build.py --load-seed --reset`), then count again. Without a command the database is left as it is."""
        note = 'No reload command set (PROFESSOR_KG_RELOAD_CMD): the graph was left as loaded.'
        if self.reload_cmd:
            import shlex
            import subprocess

            with self._lock:  # no lookups while the tables are being replaced
                if self._conn is not None:
                    self._conn.close()
                    self._conn = None
                done = subprocess.run(shlex.split(self.reload_cmd, posix=True), cwd=self.reload_cwd,
                                      capture_output=True, text=True, timeout=600)
            tail = (done.stdout or done.stderr).strip().splitlines()[-1:] or ['']
            note = f'Seed reloaded: {tail[0][:300]}' if done.returncode == 0 else f'Seed reload failed: {tail[0][:300]}'
        info = self.load()
        info['reload_note'] = note
        return info

    def info(self) -> dict:
        progs = []
        if self._edges:
            progs.append({'id': PROGRAMME, 'name': 'Postgres (CSE + AIDS)', 'counts': self._counts,
                          'edges': self._edges})
        return {'loaded': bool(self._edges), 'error': self.error, 'loaded_at': self.loaded_at,
                'load_ms': self.load_ms, 'programmes': progs, 'source': 'postgres'}

    def _check(self, programme: str) -> None:
        if programme != PROGRAMME:
            raise KeyError(f'Unknown programme: {programme}')

    # ---- lookups -------------------------------------------------------------------------------------------------

    def search(self, programme: str, q: str, kind: str | None = None, limit: int = 20) -> list[dict]:
        """Every word of q in the name, id or (for skills) an alias. Goals, courses, topics and skills."""
        self._check(programme)
        words = [w for w in q.lower().split() if w]
        kinds = [kind] if kind else ['goal', 'course', 'topic', 'skill']
        conds = ' AND '.join(['hay LIKE %s'] * len(words)) or 'true'
        sql = f"""
            WITH items AS (
                SELECT id, 'goal' AS kind, name AS label FROM kg_goals
                UNION ALL SELECT id, 'course', name FROM kg_courses
                UNION ALL SELECT id, 'topic', name FROM kg_topics
                UNION ALL SELECT id, 'skill', name FROM kg_skills
            ), hay AS (
                SELECT i.*, lower(i.id || ' ' || i.label || ' ' || COALESCE(array_to_string(s.aliases, ' '), '')) AS hay
                FROM items i LEFT JOIN kg_skills s ON s.id = i.id
                WHERE i.kind = ANY(%s)
            )
            SELECT id, kind, label FROM hay WHERE {conds}
            ORDER BY array_position(ARRAY['goal','course','topic','skill'], kind), length(label), id
            LIMIT %s"""
        rows = self._rows(sql, (kinds, *[f'%{w}%' for w in words], limit))
        courses = self._courses_of([r[0] for r in rows])
        return [_brief(r[0], r[1], r[2], courses.get(r[0])) for r in rows]

    def lookup(self, programme: str, node_id: str) -> dict:
        self._check(programme)
        started = time.perf_counter()
        found = self._rows('SELECT kind FROM kg_nodes WHERE id = %s', (node_id,))
        if not found:
            raise KeyError(f'Not in the graph: {node_id}')
        kind = 'question' if found[0][0] == 'stem' else found[0][0]
        node = self._briefs([node_id])[node_id]
        result: dict = {'node': node, 'path': self._path_up(node_id), 'lists': {}, 'detail': self._detail(node_id, kind)}
        lists = result['lists']

        if kind in ('course', 'topic'):
            lists['children'] = self._edges_of(node_id, 'part_of', 'into')
            leaves = self._leaves([node_id])
            lists['skills under it'] = _limited(sorted(self._briefs(leaves).values(), key=lambda n: n['label']))
        if kind == 'skill':
            lists['needs first'] = self._edges_of(node_id, 'requires', 'out')
            chain = self._prereq_chain(node_id)
            briefs = self._briefs([i for i, _ in chain])
            lists['all earlier skills'] = _limited([dict(briefs[i], depth=d) for i, d in chain if i in briefs])
            lists['needed by'] = self._edges_of(node_id, 'requires', 'into')
            lists['goals that need it'] = self._edges_of(node_id, 'needs', 'into')
            lists['notes'] = self._edges_of(node_id, 'covers', 'into')
            lists['questions'] = self._edges_of(node_id, 'tests', 'into')
        if kind == 'goal':
            lists['skills it needs'] = self._edges_of(node_id, 'needs', 'out')
            per_course: dict[str, int] = {}
            for i in lists['skills it needs']['ids']:
                c = self._course_of.get(i, '?')
                per_course[c] = per_course.get(c, 0) + 1
            result['by_course'] = [{'course_id': c, 'skills': n}
                                   for c, n in sorted(per_course.items(), key=lambda r: (-r[1], r[0]))]
            result['by_weight'] = [{'w': float(w), 'skills': int(n)} for w, n in self._rows(
                "SELECT w, count(*) FROM kg_edges WHERE src = %s AND type = 'needs' GROUP BY 1 ORDER BY 1 DESC",
                (node_id,))]
        if kind == 'question':
            lists['tests skills'] = self._edges_of(node_id, 'tests', 'out')
            lists['written from note'] = self._edges_of(node_id, 'derived_from', 'out')
        if kind == 'note':
            lists['covers skills'] = self._edges_of(node_id, 'covers', 'out')
            lists['questions written from it'] = self._edges_of(node_id, 'derived_from', 'into')
        result['lookup_ms'] = round((time.perf_counter() - started) * 1000, 2)
        return result

    # ---- helpers -------------------------------------------------------------------------------------------------

    def _courses_of(self, ids: list[str]) -> dict[str, str]:
        """One course per node (the first by id) for display; a node can roll up into several."""
        return {i: self._course_of[i] for i in ids if i in self._course_of}

    def _briefs(self, ids) -> dict[str, dict]:
        ids = list(ids)
        if not ids:
            return {}
        rows = self._rows(LABEL_SQL, (ids,))
        courses = self._courses_of(ids)
        out = {}
        for nid, kind, label, source_kind, fmt, difficulty in rows:
            b = _brief(nid, kind, label, nid if kind == 'course' else courses.get(nid))
            if source_kind:
                b['source_kind'] = source_kind
            if fmt:
                b['format'] = fmt
            if difficulty is not None:
                b['difficulty'] = difficulty
            out[nid] = b
        return out

    def _edges_of(self, node_id: str, etype: str, direction: str) -> dict:
        near, far = ('src', 'dst') if direction == 'out' else ('dst', 'src')
        rows = self._rows(f'SELECT {far}, w FROM kg_edges WHERE {near} = %s AND type = %s', (node_id, etype))
        briefs = self._briefs([r[0] for r in rows])
        items = []
        for other, w in rows:
            if other not in briefs:
                continue
            item = dict(briefs[other])
            if w is not None:
                item['w'] = round(float(w), 3)
            items.append(item)
        items.sort(key=lambda i: (-(i.get('w') or 0), i['label']))
        return _limited(items)

    def _path_up(self, node_id: str) -> list[dict]:
        rows = self._rows("""
            WITH RECURSIVE up (id, depth) AS (
                SELECT %s::text, 0
                UNION ALL
                SELECT (SELECT min(e.dst) FROM kg_edges e WHERE e.src = up.id AND e.type = 'part_of'), up.depth + 1
                FROM up WHERE up.id IS NOT NULL AND up.depth < 20
            )
            SELECT id, depth FROM up WHERE id IS NOT NULL AND depth > 0 ORDER BY depth DESC""", (node_id,))
        briefs = self._briefs([r[0] for r in rows])
        return [briefs[r[0]] for r in rows if r[0] in briefs]

    def _leaves(self, roots: list[str]) -> list[str]:
        rows = self._rows("""
            WITH RECURSIVE down (id) AS (
                SELECT unnest(%s::text[])
                UNION
                SELECT e.src FROM down JOIN kg_edges e ON e.dst = down.id AND e.type = 'part_of'
            )
            SELECT d.id FROM down d JOIN kg_nodes n ON n.id = d.id AND n.kind = 'skill'""", (roots,))
        return [r[0] for r in rows]

    def _prereq_chain(self, node_id: str) -> list[tuple[str, int]]:
        """Skills reached by walking requires down, nearest first. A topic prerequisite counts as its leaves."""
        order: list[tuple[str, int]] = []
        seen = {node_id}
        frontier = [node_id]
        depth = 0
        while frontier and depth < 30:
            depth += 1
            rows = self._rows("""
                SELECT e.dst, n.kind FROM kg_edges e JOIN kg_nodes n ON n.id = e.dst
                WHERE e.src = ANY(%s) AND e.type = 'requires'""", (frontier,))
            skills = [d for d, k in rows if k == 'skill']
            topics = [d for d, k in rows if k in ('topic', 'course')]
            if topics:
                skills += self._leaves(topics)
            nxt = []
            for s in sorted(set(skills)):
                if s not in seen:
                    seen.add(s)
                    order.append((s, depth))
                    nxt.append(s)
            frontier = nxt
        return order

    def _detail(self, node_id: str, kind: str) -> dict:
        """What only the database holds, per kind."""
        if kind == 'question':
            rows = self._rows("""
                SELECT q.question_text, q.difficulty, q.source, q.format, st.question_text,
                       a.options, a.answer, a.solution, (to_jsonb(a) ->> 'unsolvable')::boolean,
                       s.exam, s.year, s.number, s.marks, s.paper_marks
                FROM kg_questions q
                LEFT JOIN kg_questions st ON st.id = q.stem_id
                LEFT JOIN kg_answers a ON a.question_id = q.id
                LEFT JOIN kg_question_sources s ON s.question_id = q.id
                WHERE q.id = %s""", (node_id,))
            if not rows:
                return {}
            (text, diff, source, fmt, stem, options, answer, solution, unsolvable,
             exam, year, number, marks, paper_marks) = rows[0]
            return _clean({'text': _cut(text), 'stem': _cut(stem), 'difficulty': diff, 'source': source,
                           'format': fmt, 'options': options, 'answer': _cut(answer), 'solution': _cut(solution),
                           'unsolvable': unsolvable, 'exam': exam, 'year': year, 'number': number,
                           'marks': _num(marks), 'paper_marks': _num(paper_marks)})
        if kind == 'note':
            rows = self._rows('SELECT note_text, pages FROM kg_notes WHERE id = %s', (node_id,))
            return _clean({'text': _cut(rows[0][0]), 'pages': rows[0][1]}) if rows else {}
        if kind == 'skill':
            rows = self._rows('SELECT aliases FROM kg_skills WHERE id = %s', (node_id,))
            return _clean({'aliases': rows[0][0]}) if rows else {}
        if kind == 'course':
            rows = self._rows('SELECT course_code, programmes, semester, course_type, credits, has_lab '
                              'FROM kg_courses WHERE id = %s', (node_id,))
            if rows:
                code, progs, sem, ctype, credits, lab = rows[0]
                return _clean({'course_code': code, 'programmes': progs, 'semester': sem, 'course_type': ctype,
                               'credits': _num(credits), 'has_lab': lab})
        return {}


def _brief(nid: str, kind: str, label: str, course_id: str | None) -> dict:
    out = {'id': nid, 'kind': kind, 'label': label}
    if course_id:
        out['course_id'] = course_id
    return out


def _limited(items: list[dict]) -> dict:
    return {'count': len(items), 'items': items[:LIST_LIMIT], 'ids': [i['id'] for i in items]}


def _cut(text: str | None) -> str | None:
    if not text:
        return None
    return text if len(text) <= TEXT_LIMIT else text[:TEXT_LIMIT] + ' …'


def _num(v):
    return None if v is None else float(v)


def _clean(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, '', [], {})}

